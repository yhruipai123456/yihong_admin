# 商品部工作台接口文档（workspace_product_dp）

> 模块路径：`server/modules/workspace_product_dp/`
> 后端标签：`商品部工作台`
> 统一前缀：`/workspace-product-dp`
> 生成日期：2026-12-07（基于源码 + 运行时 OpenAPI 校验，共 20 个路径 / 29 个方法）

---

## 1. 通用约定

### 1.1 访问地址

| 场景 | 基础地址 |
|------|----------|
| 前端调用（经 nginx 代理） | `http://localhost:8080/api/workspace-product-dp/...` |
| 后端直连 | `http://localhost:9090/workspace-product-dp/...` |
| OpenAPI 定义 | `http://localhost:8080/api/openapi.json` |

> 后端代码里路由**没有** `/api` 前缀，前端请求由 nginx `rewrite ^/api/(.*)$ /$1 break;` 去掉 `/api` 后转发。

### 1.2 认证方式

所有接口均需登录，Router 级依赖 `AuthController.get_current_user`，请求头携带：

```
Authorization: Bearer <accessToken>
```

登录接口：`POST /api/auth/login`（form 表单，`username` + `password`），返回的 `data.accessToken` 即为 token。

### 1.3 权限标识

每个接口通过 `@Auth(permission_list=[...])` 做按钮级权限校验：

| 权限标识 | 含义 | 适用接口 |
|----------|------|----------|
| `product-dp:btn:list` | 列表/概览查看 | overview、各 list |
| `product-dp:btn:info` | 查看详情 | 各 info |
| `product-dp:btn:add` | 新增 | 各 add、商品 batch |
| `product-dp:btn:update` | 修改 | 各 update |
| `product-dp:btn:delete` | 删除 | 各 delete、deleteList |

> 这些权限已初始化并分配给 `admin` 角色（见 `WorkspaceProductDpPermissionService.ensure_permissions()`，幂等）。

### 1.4 统一响应结构

所有接口 HTTP 状态码均为 `200`，业务结果通过响应体的 `code` 区分：

```json
{
  "code": 200,          // 200=成功；400=业务失败(failure)；500=接口异常(error)
  "msg": "操作成功",
  "success": true,
  "time": "2026-12-07T16:00:00.000000",
  "data": { ... }       // 有数据时才出现
}
```

### 1.5 数据操作说明

- 三张业务表**没有软删除字段**，所有删除均为**物理删除**。
- 新增接口 `add` / `batch` 采用 **UPSERT**：按唯一键存在则更新、不存在则新增。唯一键：

| 表 | 唯一键 |
|----|--------|
| 商品 `shangpin` | `shangpin_bianma` |
| 店铺 `dianpu` | `dianpu_mingcheng` |
| 目标 `mubiao` | `shangpin_bianma` + `yuefen` + `qudao` |

- UPSERT 返回 `{"created": 新增数, "updated": 更新数}`（仅 `batch` 接口回传该数据）。
- 列表默认按 `-id`（倒序）排序，分页字段名为 `page` / `pageSize`。

---

## 2. 数据结构

### 2.1 ShangpinParams（商品参数）

| 字段 | 类型 | 必填 | 最大长度 | 说明 |
|------|------|------|----------|------|
| shangpin_bianma | string | 否 | 100 | 商品编码（唯一键） |
| kuanshi_bianma | string | 否 | 100 | 款式编码 |
| yanse | string | 否 | 50 | 颜色 |
| xiaoshou_shuxing | string | 否 | 100 | 销售属性 |
| duiying_kuanhao | string | 否 | 100 | 对应款号 |
| duiying_banhao | string | 否 | 100 | 对应板号 |
| pinlei_fengge | string | 否 | 100 | 品类风格 |
| daxiao_hao | string | 否 | 50 | 大小号 |
| biaoji | string | 否 | 50 | 标记 |

> `ShangpinInfo` 在上述字段基础上增加 `id: int`（主键）。

### 2.2 DianpuParams（店铺参数）

| 字段 | 类型 | 必填 | 最大长度 | 说明 |
|------|------|------|----------|------|
| dianpu_mingcheng | string | 否 | 100 | 店铺名称（唯一键） |
| qudao | string | 否 | 50 | 渠道 |
| bc_duan | string | 否 | 20 | B/C端 |
| xianshang_xianxia_leixing | string | 否 | 20 | 线上线下类型 |

> `DianpuInfo` 在上述字段基础上增加 `id: int`。

### 2.3 MubiaoParams（目标参数）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| shangpin_bianma | string | 否 | 商品编码（唯一键之一，最大 100） |
| yuefen | integer | 否 | 月份（唯一键之一） |
| qudao | string | 否 | 渠道（唯一键之一，最大 50） |
| mubiao | integer | 否 | 目标值 |
| is_zhutui | integer | 否 | 是否主推（1=是） |

> `MubiaoInfo` 在上述字段基础上增加 `id: int`。

### 2.4 DeleteListParams（批量删除参数）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| ids | array | 否 | 要删除的 ID 列表，默认 `[]` |

---

## 3. 接口清单

| # | 方法 | 路径 | 说明 | 权限 |
|---|------|------|------|------|
| 1 | GET | `/overview` | 统计概览 | list |
| 2 | GET | `/shangpin/list` | 商品列表 | list |
| 3 | GET | `/shangpin/info/{id}` | 商品详情 | info |
| 4 | POST | `/shangpin/add` | 新增商品 | add |
| 5 | POST | `/shangpin/batch` | 批量新增/更新商品 | add |
| 6 | PUT / POST | `/shangpin/update/{id}` | 修改商品 | update |
| 7 | DELETE / POST | `/shangpin/delete/{id}` | 删除商品 | delete |
| 8 | DELETE / POST | `/shangpin/deleteList` | 批量删除商品 | delete |
| 9 | GET | `/dianpu/list` | 店铺列表 | list |
| 10 | GET | `/dianpu/info/{id}` | 店铺详情 | info |
| 11 | POST | `/dianpu/add` | 新增店铺 | add |
| 12 | PUT / POST | `/dianpu/update/{id}` | 修改店铺 | update |
| 13 | DELETE / POST | `/dianpu/delete/{id}` | 删除店铺 | delete |
| 14 | DELETE / POST | `/dianpu/deleteList` | 批量删除店铺 | delete |
| 15 | GET | `/mubiao/list` | 目标列表 | list |
| 16 | GET | `/mubiao/info/{id}` | 目标详情 | info |
| 17 | POST | `/mubiao/add` | 新增目标 | add |
| 18 | PUT / POST | `/mubiao/update/{id}` | 修改目标 | update |
| 19 | DELETE / POST | `/mubiao/delete/{id}` | 删除目标 | delete |
| 20 | DELETE / POST | `/mubiao/deleteList` | 批量删除目标 | delete |

> 修改/删除接口同时注册了 `PUT`/`POST`（修改）和 `DELETE`/`POST`（删除），前端两套方法均可用。

---

## 4. 接口详情

### 4.1 统计概览

#### GET `/workspace-product-dp/overview`

获取商品部工作台统计概览。权限：`product-dp:btn:list`。无请求参数。

响应 `data` 字段：

| 字段 | 类型 | 说明 |
|------|------|------|
| shangpinTotal | int | 商品总数 |
| dianpuTotal | int | 店铺总数 |
| mubiaoTotal | int | 目标记录总数 |
| zhutuiTotal | int | 主推商品数（按商品编码去重） |
| qudaoDistribution | array[{name,value}] | 店铺渠道分布（取前 10） |
| mubiaoByYuefen | array[{name,value}] | 各月份目标合计（取前 12） |
| mubiaoByQudao | array[{name,value}] | 各渠道目标合计 |

```json
{
  "code": 200, "msg": "操作成功", "success": true,
  "data": {
    "shangpinTotal": 120, "dianpuTotal": 35, "mubiaoTotal": 200,
    "zhutuiTotal": 18,
    "qudaoDistribution": [{"name": "天猫", "value": 12}, {"name": "未知渠道", "value": 5}],
    "mubiaoByYuefen": [{"name": "1", "value": 1500}, {"name": "2", "value": 1800}],
    "mubiaoByQudao": [{"name": "抖音", "value": 3200}]
  }
}
```

---

### 4.2 商品信息

#### GET `/workspace-product-dp/shangpin/list`

Query 参数：

| 参数 | 类型 | 默认 | 说明 |
|------|------|------|------|
| page | int | 1 | 页码 |
| pageSize | int | 10 | 每页数量 |
| shangpin_bianma | string | null | 商品编码（模糊 contains） |
| kuanshi_bianma | string | null | 款式编码（模糊 contains） |
| yanse | string | null | 颜色（模糊 contains） |
| pinlei_fengge | string | null | 品类风格（模糊 contains） |

响应 `data`：`{"total": 总条数, "result": [ShangpinInfo...], "page": 页码, "pageSize": 每页数量}`

#### GET `/workspace-product-dp/shangpin/info/{id}`

路径参数 `id`（int，商品 ID）。响应 `data` 为 ShangpinInfo；不存在时 `code=500, msg="商品不存在"`。

#### POST `/workspace-product-dp/shangpin/add`

Body：`ShangpinParams`（JSON）。按 `shangpin_bianma` UPSERT。成功返回 `msg="新增成功"`。

#### POST `/workspace-product-dp/shangpin/batch`

Body：`Array<ShangpinParams>`（JSON 数组）。成功返回 `data={"created": n, "updated": m}, msg="批量处理完成"`。

#### PUT / POST `/workspace-product-dp/shangpin/update/{id}`

路径参数 `id`，Body：`ShangpinParams`。
- 商品编码重复时返回 `code=400, msg="商品编码已存在"`
- ID 不存在时返回 `code=500, msg="商品不存在"`
- 成功返回 `msg="修改成功"`

#### DELETE / POST `/workspace-product-dp/shangpin/delete/{id}`

路径参数 `id`。不存在时 `msg="商品不存在"`，成功 `msg="删除成功"`。

#### DELETE / POST `/workspace-product-dp/shangpin/deleteList`

Body：`{"ids": [1, 2, 3]}`。成功返回 `msg="删除成功"`（不返回实际删除数）。

---

### 4.3 店铺信息

#### GET `/workspace-product-dp/dianpu/list`

Query 参数：

| 参数 | 类型 | 默认 | 说明 |
|------|------|------|------|
| page | int | 1 | 页码 |
| pageSize | int | 10 | 每页数量 |
| dianpu_mingcheng | string | null | 店铺名称（模糊 contains） |
| qudao | string | null | 渠道（精确匹配） |
| bc_duan | string | null | B/C端（精确匹配） |
| xianshang_xianxia_leixing | string | null | 线上线下类型（精确匹配） |

响应 `data`：`{"total", "result": [DianpuInfo...], "page", "pageSize"}`

#### GET `/workspace-product-dp/dianpu/info/{id}`

路径参数 `id`。响应 `data` 为 DianpuInfo；不存在时 `msg="店铺不存在"`。

#### POST `/workspace-product-dp/dianpu/add`

Body：`DianpuParams`。按 `dianpu_mingcheng` UPSERT。成功 `msg="新增成功"`。

#### PUT / POST `/workspace-product-dp/dianpu/update/{id}`

路径参数 `id`，Body：`DianpuParams`。不存在时 `msg="店铺不存在"`。

#### DELETE / POST `/workspace-product-dp/dianpu/delete/{id}`

路径参数 `id`。物理删除。

#### DELETE / POST `/workspace-product-dp/dianpu/deleteList`

Body：`{"ids": [...]}`。

---

### 4.4 目标管理

#### GET `/workspace-product-dp/mubiao/list`

Query 参数：

| 参数 | 类型 | 默认 | 说明 |
|------|------|------|------|
| page | int | 1 | 页码 |
| pageSize | int | 10 | 每页数量 |
| shangpin_bianma | string | null | 商品编码（模糊 contains） |
| yuefen | int | null | 月份（精确匹配） |
| qudao | string | null | 渠道（精确匹配） |
| is_zhutui | int | null | 是否主推（精确匹配） |

响应 `data`：`{"total", "result": [MubiaoInfo...], "page", "pageSize"}`

#### GET `/workspace-product-dp/mubiao/info/{id}`

路径参数 `id`。响应 `data` 为 MubiaoInfo；不存在时 `msg="目标不存在"`。

#### POST `/workspace-product-dp/mubiao/add`

Body：`MubiaoParams`。按 `shangpin_bianma + yuefen + qudao` UPSERT。成功 `msg="新增成功"`。

#### PUT / POST `/workspace-product-dp/mubiao/update/{id}`

路径参数 `id`，Body：`MubiaoParams`。不存在时 `msg="目标不存在"`。

#### DELETE / POST `/workspace-product-dp/mubiao/delete/{id}`

路径参数 `id`。物理删除。

#### DELETE / POST `/workspace-product-dp/mubiao/deleteList`

Body：`{"ids": [...]}`。

---

## 5. 调用示例

```bash
# 1. 登录拿 token
TOKEN=$(curl -s -X POST http://localhost:8080/api/auth/login \
  -d "username=admin&password=${ADMIN_PASSWORD}" | python -c "import sys,json;print(json.load(sys.stdin)['data']['accessToken'])")

# 2. 统计概览
curl -s -H "Authorization: Bearer $TOKEN" \
  http://localhost:8080/api/workspace-product-dp/overview

# 3. 商品列表（分页 + 筛选）
curl -s -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8080/api/workspace-product-dp/shangpin/list?page=1&pageSize=10&yanse=红"

# 4. 新增商品
curl -s -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"shangpin_bianma":"SP001","kuanshi_bianma":"KS001","yanse":"红"}' \
  http://localhost:8080/api/workspace-product-dp/shangpin/add

# 5. 修改商品（PUT 或 POST 均可）
curl -s -X PUT -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"shangpin_bianma":"SP001","biaoji":"热销"}' \
  http://localhost:8080/api/workspace-product-dp/shangpin/update/1

# 6. 批量删除
curl -s -X DELETE -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"ids":[1,2,3]}' \
  http://localhost:8080/api/workspace-product-dp/shangpin/deleteList
```

---

## 6. 相关源码

| 文件 | 职责 |
|------|------|
| `router.py` | 路由与接口定义（本文档主体） |
| `schema.py` | 请求/响应 Pydantic 模型 |
| `model.py` | Tortoise ORM 数据模型（映射 3 张 MySQL 表） |
| `repository.py` | 数据访问层（CRUD + UPSERT） |
| `service.py` | 业务规则 + 统计聚合 + 权限初始化 |
| `server/modules/routers.py` | 路由注册（tags：商品部工作台） |
