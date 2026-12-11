# _*_ coding : UTF-8 _*_                                                  # Python 源文件编码声明，声明本文件使用 UTF-8 编码
# @Comment : auth and permission helpers                                  # 文件用途说明：认证与权限辅助工具

import json                                                               # 标准库：JSON 解析/序列化，用于 Redis 用户信息缓存反序列化
from datetime import datetime, timedelta                                  # 标准库：时间与时间差，用于 JWT 令牌过期时间计算
from functools import wraps                                               # 标准库：装饰器工具，用于保留被装饰函数的元信息
from typing import Optional, Union                                        # 标准库：类型提示，用于函数参数类型标注

from fastapi import Depends, Form, HTTPException, Request                # FastAPI 核心：依赖注入、表单参数、HTTP 异常、请求对象
from fastapi.encoders import jsonable_encoder                             # FastAPI 序列化器：将 Pydantic/ORM 对象转为可 JSON 化的结构
from fastapi.security import OAuth2PasswordBearer                        # FastAPI 安全模块：OAuth2 密码模式令牌提取器
from jose import ExpiredSignatureError, jwt                               # JWT 库：过期签名异常类，以及 JWT 编解码主入口
from jose.exceptions import JWEError, JWEInvalidAuth                      # JWT 库其他异常：JWE 错误 / JWE 认证失败

from exceptions.exception import AuthException, PermissionException        # 项目自定义异常：认证异常 / 权限异常
from modules import SystemPermission, SystemTenantUser, SystemUser, SystemUserRole  # 数据库 ORM 模型：权限、租户-用户关系、用户、用户-角色
from utils.config import config                                           # 项目配置读取器：获取 JWT 密钥、过期时间、全局开关等
from utils.get_redis import RedisKeyConfig                                # Redis 键常量配置：统一管理 USER_INFO、ACCESS_TOKEN 等键名前缀
from utils.permission import PermissionService, UserType                  # 权限服务 + 用户类型枚举：动态 API 权限判断、超管/普通用户区分
from utils.response import HttpStatusConstant                             # HTTP 状态码常量：统一 BAD_REQUEST 等状态码，避免魔法数字

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")              # 创建全局 OAuth2 令牌提取器，声明登录地址用于 OpenAPI 文档提示


class CustomOAuth2PasswordRequestForm:                                     # 自定义 OAuth2 密码表单类，扩展 FastAPI 官方表单增加验证码等字段
    """Custom OAuth2 password form."""                                    # 类文档字符串：自定义 OAuth2 密码表单

    def __init__(                                                          # 构造函数：接收并校验登录表单的全部字段
        self,                                                             # 实例自身引用
        grant_type: str = Form(                                           # OAuth2 授权类型，默认为 password
            default="password",                                           # 默认值：固定为 password
            pattern="password",                                           # 正则约束：只允许 password 模式
            description="Grant type",                                     # OpenAPI 文档描述
        ),
        username: str = Form(                                             # 登录用户名（必填，... 表示必填）
            ...,                                                          # 必填标记
            min_length=3,                                                 # 最小长度 3
            max_length=50,                                                # 最大长度 50
            description="Username",                                       # OpenAPI 描述
        ),
        password: str = Form(                                             # 登录密码（必填）
            ...,                                                          # 必填标记
            min_length=6,                                                 # 最小长度 6
            description="Password",                                       # OpenAPI 描述
        ),
        scope: str = Form(default="", description="OAuth scope"),         # OAuth scope 字段（可选，通常留空）
        client_id: Optional[str] = Form(default=None, description="Client id"),        # OAuth 客户端 ID（可选）
        client_secret: Optional[str] = Form(                              # OAuth 客户端密钥（可选）
            default=None,
            description="Client secret",
        ),
        login_days: Optional[int] = Form(                                 # 登录有效期天数（1~30 天，决定 JWT 过期时间）
            default=1,                                                    # 默认 1 天
            ge=1,                                                         # 最小值 1
            le=30,                                                        # 最大值 30
            description="Login valid days",                               # OpenAPI 描述
        ),
        code: Optional[str] = Form(                                       # 图形验证码答案（可选）
            default=None,
            min_length=1,                                                 # 验证码最小长度
            max_length=10,                                                # 验证码最大长度
            description="Captcha code",                                   # OpenAPI 描述
        ),
        uuid: Optional[str] = Form(                                       # 验证码唯一标识（用于 Redis 查找验证码答案）
            default=None,
            min_length=16,                                                # UUID 最小长度（通常 32 或含连字符 36）
            max_length=36,                                                # UUID 最大长度
            description="Captcha uuid",                                   # OpenAPI 描述
        ),
    ):                                                                    # Form 参数定义全部结束
        if grant_type != "password":                                      # 校验授权类型：仅支持 password 模式
            raise HTTPException(                                          # 授权类型不合法，返回 400 Bad Request
                status_code=HttpStatusConstant.BAD_REQUEST,               # 使用常量 BAD_REQUEST 作为状态码
                detail="Only password grant type is supported",           # 错误详情：只支持 password 授权类型
            )

        self.grant_type = grant_type                                      # 保存授权类型到实例属性
        self.username = username                                          # 保存用户名
        self.password = password                                          # 保存密码
        self.scope = scope                                                # 保存 OAuth scope
        self.client_id = client_id                                        # 保存客户端 ID
        self.client_secret = client_secret                                # 保存客户端密钥
        self.login_days = login_days                                      # 保存登录有效期天数
        self.code = code                                                  # 保存验证码答案
        self.uuid = uuid                                                  # 保存验证码 UUID


class Auth:                                                                # 接口权限装饰器类：通过 __call__ 实现对目标函数的包装
    """Permission decorator."""                                           # 类文档字符串：权限装饰器

    def __init__(self, permission_list: list):                            # 构造函数：接收该接口要求的权限标记列表
        self.permission_list = permission_list                            # 保存权限列表，后续用于逐一比对

    def __call__(self, func):                                             # 装饰器入口：接收被装饰的函数
        @wraps(func)                                                      # 用 wraps 保留原函数的 __name__、__doc__ 等元信息
        async def wrapper(request: Request, *args, **kwargs):             # 包装后的异步函数：签名保留原函数签名 + request 参数
            if not config.app().permission_verify_enabled:                 # 全局开关：若关闭权限校验，直接放行（开发环境可关闭）
                return await func(request, *args, **kwargs)                # 直接调用原函数并返回结果

            token = request.headers.get("Authorization")                   # 从请求头提取 Authorization 字段（Bearer Token）
            current_user = await AuthController.get_current_user(request, token)  # 调用 AuthController 校验登录态并获取用户信息

            user_type = current_user.get("user_type", UserType.NORMAL_USER)  # 获取用户类型，缺省按普通用户处理
            if user_type == UserType.SUPER_ADMIN:                         # 若为超级管理员，跳过权限比对直接放行
                return await func(request, *args, **kwargs)                # 超管直接调用原函数

            permission_marks = set(current_user.get("permission_marks", []))  # 把用户拥有的权限标识列表转为集合，便于快速判断
            permission_codes = set(current_user.get("permission_codes", []))  # 把用户拥有的权限编码列表转为集合
            for required_perm in self.permission_list:                     # 遍历该接口要求的每一个权限
                if required_perm in permission_marks or required_perm in permission_codes:  # 命中用户的权限标识或权限编码
                    return await func(request, *args, **kwargs)            # 命中即放行

            if await PermissionService.can_access_api(                     # 前两步都未命中，走动态 API 权限服务兜底判断
                str(current_user.get("id")),                              # 传入当前用户 ID
                request.url.path,                                          # 传入当前请求的 URL 路径
                request.method,                                            # 传入 HTTP 方法（GET/POST/...）
            ):                                                            # 若动态服务返回 True
                return await func(request, *args, **kwargs)                # 动态校验通过，放行

            raise PermissionException(message="Permission denied")         # 所有判定均未通过，抛出自定义权限异常

        return wrapper                                                    # 返回包装函数，完成装饰


class AuthController:                                                     # 认证控制器类：JWT 令牌创建、用户身份校验、用户信息组装、登出
    """User auth controller."""                                           # 类文档字符串：用户认证控制器

    @classmethod                                                          # 类方法装饰器，允许通过类名直接调用
    async def create_token(                                               # 异步方法：根据用户数据和过期时间签发 JWT
        cls, data: dict, expires_delta: Union[timedelta, None] = None    # data 为载荷 dict（包含 id、session_id 等），expires_delta 可选
    ) -> str:                                                              # 返回值：签好的 JWT 字符串
        to_copy = data.copy()                                              # 浅拷贝一份载荷，避免修改调用方原始数据
        if expires_delta:                                                  # 若调用方显式传入了过期时间差
            expire = datetime.now() + expires_delta                        # 用当前时间 + 传入的 timedelta 计算过期点
        else:                                                              # 否则走配置默认值
            expire = datetime.now() + timedelta(minutes=config.jwt().expire_minutes)  # 使用 JWT 配置里的默认过期分钟数
        to_copy.update({"exp": expire})                                    # 把过期时间写入载荷的 exp 字段（JWT 标准声明）
        return jwt.encode(                                                 # 使用 jose 库的 encode 生成 JWT 字符串
            claims=to_copy,                                                # 载荷（包含 id、session_id、exp 等）
            key=config.jwt().secret_key,                                   # 从配置读取 JWT 签名密钥
            algorithm=config.jwt().algorithm,                              # 从配置读取签名算法（如 HS256）
        )

    @classmethod                                                          # 类方法装饰器
    async def get_current_user(                                            # 异步方法：从请求中校验令牌并返回当前登录用户信息
        cls,                                                              # 类引用
        request: Request,                                                 # FastAPI Request 对象（用于访问 app.state.redis 等）
        token: str = Depends(oauth2_scheme),                              # 通过 Depends 从 Authorization 头提取令牌字符串
    ):
        try:                                                              # try 块包裹令牌解析逻辑，捕获 JWT 相关异常
            if not token:                                                  # 若 token 为空（未携带）
                raise AuthException(data="", message="Missing token")      # 抛认证异常：缺少令牌
            if token.startswith("Bearer"):                                # 兼容标准 Bearer 前缀
                token = token.split(" ")[1]                                # 去掉 "Bearer " 前缀，拿到纯令牌字符串
            payload = jwt.decode(                                          # 用 jose 库解析并校验 JWT
                token=token,                                               # 令牌字符串
                key=config.jwt().secret_key,                               # 签名密钥（与签发时一致）
                algorithms=[config.jwt().algorithm],                       # 允许的算法列表
            )
            user_id: str = payload.get("id", "")                           # 从载荷取出用户 id
            session_id: str = payload.get("session_id", "")                # 从载荷取出会话 id（用于 Redis 会话校验）
            if not user_id:                                                # 载荷中无 user_id，令牌不合法
                raise AuthException(data="", message="Invalid token")      # 抛认证异常：无效令牌
            if not await SystemUser.get_or_none(id=user_id):               # 查数据库确认用户确实存在且未删除
                raise AuthException(data="", message="User does not exist")  # 用户不存在，抛认证异常
        except (JWEInvalidAuth, ExpiredSignatureError, JWEError):          # 捕获三类 JWT 异常：签名无效 / 过期 / JWE 加密错误
            raise AuthException(data="", message="Token expired, please login again")  # 统一提示令牌过期请重新登录

        user_info = await request.app.state.redis.get(                    # 尝试从 Redis 读取用户信息缓存（key: USER_INFO:{user_id}）
            f"{RedisKeyConfig.USER_INFO.key}:{user_id}"                   # 按 RedisKeyConfig 常量拼接完整键名
        )
        if user_info:                                                     # 缓存命中
            try:                                                          # 尝试反序列化 JSON
                user_info = json.loads(user_info)                         # 把 Redis 里的 JSON 字符串转回 Python dict
            except (json.JSONDecodeError, ValueError):                    # 缓存数据损坏（非合法 JSON）
                await request.app.state.redis.delete(                     # 删除损坏的缓存
                    f"{RedisKeyConfig.USER_INFO.key}:{user_id}"           # 使用完整键名删除
                )
                user_info = None                                           # 置空，后续走重建缓存逻辑

        if not user_info:                                                 # 缓存未命中或已清空
            user_info = await cls.get_user_info(user_id=user_id)           # 调用本类的 get_user_info 从数据库完整组装用户信息
            await request.app.state.redis.set(                            # 把新组装的用户信息写入 Redis 缓存
                f"{RedisKeyConfig.USER_INFO.key}:{user_id}",               # 缓存键
                json.dumps(jsonable_encoder(user_info), ensure_ascii=False, default=str),  # 序列化为 JSON，支持中文，时间等对象用 str 兜底
                ex=timedelta(minutes=30),                                 # 缓存过期时间 30 分钟
            )

        if not user_info:                                                 # 组装后仍为空（理论上说明用户已不存在）
            raise AuthException(data="", message="Invalid token")         # 抛认证异常：无效令牌

        redis_token = await request.app.state.redis.get(                  # 从 Redis 读取会话令牌（key: ACCESS_TOKEN:{session_id}）
            f"{RedisKeyConfig.ACCESS_TOKEN.key}:{session_id}"             # 该键在登录时写入，登出时删除，实现服务端可控失效
        )
        if not redis_token:                                                # 会话令牌不存在（已登出或被顶掉）
            raise AuthException(data="", message="Token expired, please login again")  # 提示令牌已失效
        return user_info                                                  # 全部校验通过，返回用户信息字典

    @classmethod                                                          # 类方法装饰器
    async def get_user_info(cls, user_id: str, tenant_id: str = None) -> dict:  # 从用户 + 租户关系 + 角色 + 权限组装完整用户信息字典
        """Get user info from user + tenant-user relationships."""        # 方法文档字符串

        user = await SystemUser.get_or_none(id=user_id, is_del=False)      # 查数据库：按 id 且未删除获取用户对象
        if not user:                                                      # 用户不存在或已删除
            return None                                                   # 返回 None，调用方会据此判定认证失败

        user_info = {                                                     # 基础用户信息字典（不含租户/角色/权限）
            "id": user.id,                                                # 用户主键
            "username": user.username,                                    # 用户名
            "nickname": user.nickname,                                    # 昵称
            "avatar": user.avatar,                                        # 头像
            "gender": user.gender,                                        # 性别
            "phone": user.phone,                                          # 手机号
            "email": user.email,                                          # 邮箱
            "status": user.status,                                        # 状态（启用/禁用）
            "created_at": user.created_at,                                # 创建时间
            "updated_at": user.updated_at,                                # 更新时间
        }

        tenant_user_query = SystemTenantUser.filter(user_id=user_id, is_del=False)  # 构造租户-用户关系查询（当前用户、未删除）
        if tenant_id:                                                     # 若调用方指定了租户 id
            tenant_user_query = tenant_user_query.filter(tenant_id=tenant_id)  # 追加租户 id 过滤条件
        tenant_user = await tenant_user_query.first()                      # 查询第一条符合条件的租户-用户关系
        superadmin_relation = await SystemTenantUser.filter(               # 查用户是否在任意租户下是超级管理员关系
            user_id=user_id,                                               # 当前用户 id
            user_type=UserType.SUPER_ADMIN,                               # 用户类型为超管
            status=1,                                                      # 状态正常（启用）
            is_del=False,                                                  # 未删除
        ).first()                                                          # 取第一条匹配的超管关系

        selected_tenant_without_relation = bool(tenant_id and not tenant_user and superadmin_relation)  # 布尔：用户是超管、指定了租户、但该用户在该租户下无关系
        if not tenant_user:                                                # 若未在指定租户下找到关系
            tenant_user = await SystemTenantUser.filter(user_id=user_id, is_del=False).first()  # 退而求其次，取该用户任意一个租户关系

        tenant_id_res = str(tenant_user.tenant_id) if tenant_user and tenant_user.tenant_id else None  # 解析出最终生效的租户 id（字符串化）
        if selected_tenant_without_relation:                               # 若命中"超管无关系选中租户"特殊分支
            tenant_id_res = str(tenant_id)                                 # 直接使用调用方传入的 tenant_id

        department_id = (                                                  # 解析租户关系下的部门 id
            str(tenant_user.department_id) if tenant_user and tenant_user.department_id else None
        )
        if selected_tenant_without_relation:                               # 超管无关系选中租户时
            department_id = None                                           # 部门 id 置空（超管无具体部门归属）

        department_name = None                                             # 部门名称初始化为 None
        user_type = tenant_user.user_type if tenant_user else UserType.NORMAL_USER  # 从租户关系取用户类型，缺省普通用户
        if selected_tenant_without_relation:                               # 超管无关系选中租户时
            user_type = UserType.SUPER_ADMIN                               # 强制用户类型为超级管理员

        if department_id:                                                  # 若有部门 id
            from modules import SystemDepartment                           # 延迟导入部门模型，避免模块循环引用

            department = await SystemDepartment.get_or_none(               # 按部门 id 且未删除查询部门对象
                id=tenant_user.department_id,
                is_del=False,
            )
            if department:                                                 # 部门存在
                department_name = department.name                          # 取部门名称

        is_superadmin = user_type == UserType.SUPER_ADMIN                  # 最终判定：是否超级管理员

        role_filter = {                                                    # 构造角色查询的过滤条件字典
            "user_id": user_id,                                            # 当前用户
            "is_del": False,                                               # 关系未删除
            "role__is_del": False,                                         # 角色未删除（跨表过滤 role 表）
            "role__status": 1,                                             # 角色启用（跨表过滤 role 表）
        }
        if tenant_id_res:                                                  # 若存在生效租户 id
            role_filter["tenant_id"] = tenant_id_res                       # 追加租户过滤：只查当前租户下的角色
        roles = await SystemUserRole.filter(**role_filter).values_list("role__code", flat=True)  # 查出角色 code 列表（flat=True 返回扁平列表而非元组）
        roles = [str(role) for role in roles if role]                      # 把可能的非空值转为字符串列表
        if not roles and user_type == UserType.SUPER_ADMIN:                # 若当前租户下无角色但用户是超管
            fallback_role_filter = {                                       # 构造不带 tenant_id 的兜底过滤
                "user_id": user_id,                                        # 当前用户
                "is_del": False,                                           # 关系未删除
                "role__is_del": False,                                     # 角色未删除
                "role__status": 1,                                         # 角色启用
            }
            roles = await SystemUserRole.filter(**fallback_role_filter).values_list(  # 兜底查询：跨所有租户查角色
                "role__code", flat=True
            )
        roles = list(dict.fromkeys(str(role) for role in roles if role))   # 去重 + 字符串化：用 dict.fromkeys 保序去重

        permissions = (                                                    # 根据角色反查权限
            await SystemPermission.filter(                                 # ORM 链式过滤：权限表
                role_permissions__role__code__in=roles,                    # 角色权限关系 → 角色 code 在 roles 列表中（三表联查）
                role_permissions__role__is_del=False,                      # 角色未删除
                role_permissions__role__status=1,                          # 角色启用
                role_permissions__is_del=False,                             # 角色-权限关系未删除
                is_del=False,                                              # 权限自身未删除
            )
            .distinct()                                                    # 去重：一个权限可能被多个角色关联
            .all()                                                         # 一次性拉取所有匹配的权限对象
        )
        menu_ids = [str(permission.id) for permission in permissions if permission.menu_type == 0]   # menu_type=0：菜单类型权限 id
        button_ids = [str(permission.id) for permission in permissions if permission.menu_type == 1]  # menu_type=1：按钮类型权限 id
        api_ids = [str(permission.id) for permission in permissions if permission.menu_type == 2]     # menu_type=2：API/接口类型权限 id

        data_scope = await PermissionService.get_data_scope(str(user_id))  # 调用权限服务获取用户的数据权限范围
        sub_departments = list(data_scope["department_ids"])               # 取可访问的部门 id 列表

        permission_marks: list[str] = []                                   # 初始化权限标识列表（用于 Auth 装饰器比对）
        permission_codes: list[str] = []                                   # 初始化权限编码列表（用于 Auth 装饰器比对）
        if button_ids:                                                     # 若存在按钮权限
            button_permissions = await SystemPermission.filter(            # 按按钮权限 id 列表查询其详细信息
                id__in=button_ids,                                         # id 在按钮权限列表中
                is_del=False,                                              # 未删除
            ).values(                                                      # 指定返回字段（只取需要的三列）
                id="id",                                                   # 权限 id
                authMark="code",                                           # 这里字段映射有疑点：authMark 映射到 code 列，实际使用时取 authMark
                code="code",                                               # 权限编码
            )
            permission_marks = [                                           # 从按钮权限里提取 authMark（权限标识）
                item["authMark"] for item in button_permissions if item["authMark"]
            ]
            permission_codes = [item["code"] for item in button_permissions if item["code"]]  # 从按钮权限里提取 code（权限编码）

        permission_codes.extend(                                           # 把菜单权限和 API 权限的 code 追加进 permission_codes
            [
                code                                                       # 列表推导：遍历过滤条件后的结果
                for code in await SystemPermission.filter(                 # 按 menu_ids + api_ids 反查权限
                    id__in=menu_ids + api_ids,                             # id 在菜单 + API 权限 id 合并列表中
                    is_del=False,                                          # 未删除
                ).values_list("code", flat=True)                           # 只取 code 列
                if code                                                    # 过滤空值
            ]
        )

        if is_superadmin:                                                  # 若用户是超级管理员
            tenant_marks = [                                               # 硬编码一组租户管理权限标识
                "tenant:btn:list",                                         # 租户列表查看
                "tenant:btn:add",                                          # 租户新增
                "tenant:btn:update",                                       # 租户更新
                "tenant:btn:delete",                                       # 租户删除
                "tenant:btn:info",                                         # 租户详情
                "tenant:btn:export",                                       # 租户导出
                "tenant:btn:import",                                       # 租户导入
            ]
            permission_marks.extend(tenant_marks)                          # 追加到权限标识
            permission_codes.extend(tenant_marks)                         # 追加到权限编码

        return {                                                           # 组装并返回完整用户信息字典
            **user_info,                                                   # 展开基础用户信息
            "is_superadmin": is_superadmin,                                # 是否超管
            "sub_departments": sub_departments,                            # 可访问的部门列表（数据权限）
            "permission_ids": button_ids,                                  # 按钮权限 id 列表
            "permission_marks": permission_marks,                          # 权限标识列表（Auth 装饰器比对用）
            "permission_codes": list(dict.fromkeys(permission_codes)),      # 权限编码列表（去重保序）
            "data_scope": data_scope["scope"],                              # 数据权限范围（字符串描述）
            "tenant_id": tenant_id_res,                                    # 生效的租户 id
            "department_id": department_id,                                # 部门 id
            "department_name": department_name,                            # 部门名称
            "user_type": user_type,                                        # 用户类型（超管/普通/...）
            "roles": roles,                                                # 角色 code 列表
            "menus": menu_ids,                                             # 菜单权限 id 列表
            "buttons": button_ids,                                          # 按钮权限 id 列表
            "apis": api_ids,                                               # API 权限 id 列表
        }

    @classmethod                                                          # 类方法装饰器
    async def logout(cls, request: Request = Request, token: str = None) -> bool:  # 登出方法：校验令牌并删除 Redis 会话；返回是否成功
        try:                                                              # try 块：解析 JWT 拿到 session_id
            if not token:                                                 # 若未传入 token
                raise AuthException(data="", message="Missing token")     # 抛认证异常
            if token.startswith("Bearer"):                                # 兼容 Bearer 前缀
                token = token.split(" ")[1]                               # 去掉 "Bearer "，拿到纯令牌
            payload = jwt.decode(                                         # 用 jose 库解析 JWT
                token=token,
                key=config.jwt().secret_key,                              # 签名密钥
                algorithms=[config.jwt().algorithm],                      # 允许的算法
            )
            session_id: str = payload.get("session_id", "")               # 从载荷中取 session_id（Redis 会话键的一部分）
        except (JWEInvalidAuth, ExpiredSignatureError, JWEError):         # 捕获 JWT 相关异常
            raise AuthException(data="", message="Token expired, please login again")  # 统一提示令牌过期

        redis_token = await request.app.state.redis.get(                  # 从 Redis 读取会话令牌
            f"{RedisKeyConfig.ACCESS_TOKEN.key}:{session_id}"             # 按常量拼接 Redis 会话键
        )
        if redis_token == token:                                           # Redis 中存的令牌和当前传入的完全一致（防伪造）
            await request.app.state.redis.delete(                          # 删除该 Redis 会话键，使令牌立即失效
                f"{RedisKeyConfig.ACCESS_TOKEN.key}:{session_id}"
            )
            return True                                                    # 登出成功
        return False                                                       # 令牌不匹配（可能已过期或被顶掉），返回失败
