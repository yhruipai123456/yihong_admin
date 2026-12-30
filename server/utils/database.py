# _*_ coding : UTF-8 _*_
"""数据库连接管理（支持多数据源）。

设计要点：
1. system 节点承载框架自身的用户/权限等表，属于核心节点，连接失败必须让应用启动失败；
2. product_dp 等业务节点属于外部数据源，连接失败时自动降级（只保留 system），
   保证后台仍能登录和运维，避免一个业务库拖垮整个服务；
3. 初始化带重试，适配 Docker Compose 中 MySQL 容器「已启动但尚未就绪」的场景；
4. 日志只打印 host/port/database，不打印密码。
"""
import asyncio
import logging
from typing import Any, Dict

from tortoise import Tortoise

from utils.config import config, DatabaseNodeSettings
from utils.log import logger

# 初始化重试策略（MySQL 容器冷启动通常需要几秒）
INIT_RETRY_TIMES = 6
INIT_RETRY_INTERVAL = 3

# 核心连接别名：缺失则应用无法正常工作
CORE_CONNECTION_ALIAS = "system"


def _build_single_connection(node: DatabaseNodeSettings) -> Dict[str, Any]:
    """构建单个数据库节点的连接配置"""
    engine_map = {
        "mysql": "tortoise.backends.mysql",
        "postgresql": "tortoise.backends.asyncpg",
        "sqlite": "tortoise.backends.sqlite",
    }

    if node.engine == "sqlite":
        db_path = node.database if node.database else "fva.db"
        return {
            "engine": "tortoise.backends.sqlite",
            "credentials": {"file_path": db_path},
        }

    credentials = {
        "host": node.host,
        "port": node.port,
        "user": node.username,
        "password": node.password.get_secret_value() if node.password else None,
        "database": node.database,
    }

    if node.engine == "mysql":
        credentials["charset"] = node.charset
        credentials["init_command"] = "SET time_zone = '+08:00'"
        credentials["connect_timeout"] = 10
    elif node.engine == "postgresql":
        credentials["ssl"] = False
        credentials["timeout"] = 10
        credentials["server_settings"] = {"client_encoding": "utf8"}

    return {
        "engine": engine_map.get(node.engine, "tortoise.backends.mysql"),
        "credentials": credentials,
    }


def _build_db_connections() -> Dict[str, Dict[str, Any]]:
    """构建所有数据库连接配置"""
    return {
        node.alias: _build_single_connection(node)
        for node in config.database().get_all_nodes()
    }


def _build_db_apps() -> Dict[str, Dict[str, Any]]:
    """构建应用映射配置（app 名与连接别名一一对应）"""
    return {
        "system": {
            "models": [
                "modules.config.model",
                "modules.department.model", 
                "modules.dictionary.model",
                "modules.dictionary.item_model",
                "modules.file.model",
                "modules.log.model",
                "modules.notification.model",
                "modules.permission.model",
                "modules.role.model",
                "modules.tenant.model",
                "modules.user.model",
            ],
            "default_connection": "system",
        },
        "product_dp": {
            "models": ["modules.workspace_product_dp.model"],
            "default_connection": "product_dp",
        },
        "hr_dp": {
            "models": ["modules.workspace_hr_dp.model"],
            "default_connection": "product_dp",
        },
    }


def _configure_db_logging(enable: bool, log_level: str = "INFO"):
    tortoise_logger = logging.getLogger("tortoise")
    db_client_logger = logging.getLogger("tortoise.db_client")

    if enable:
        tortoise_logger.setLevel(getattr(logging, log_level))
        db_client_logger.setLevel(getattr(logging, log_level))
        if not tortoise_logger.handlers:
            console_handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            console_handler.setFormatter(formatter)
            tortoise_logger.addHandler(console_handler)
            db_client_logger.addHandler(console_handler)
    else:
        tortoise_logger.setLevel(logging.WARNING)
        db_client_logger.setLevel(logging.WARNING)


def _describe_connection(alias: str, node: DatabaseNodeSettings, conn: Dict[str, Any]) -> str:
    """生成不含密码的连接描述，用于日志输出"""
    if node.engine == "sqlite":
        return f"{alias}=sqlite://{node.database}"
    credentials = conn.get("credentials", {})
    return f"{alias}={node.engine}://{credentials.get('host')}:{credentials.get('port')}/{credentials.get('database')}"


async def _init_with_retry(tortoise_config: Dict[str, Any], retries: int = INIT_RETRY_TIMES) -> None:
    """带重试的 Tortoise 初始化（MySQL 容器就绪慢时自动等待）"""
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            await Tortoise.init(config=tortoise_config)
            return
        except Exception as exc:  # noqa: BLE001 - 需要捕获所有连接异常后重试
            last_error = exc
            await Tortoise.close_connections()
            if attempt < retries:
                logger.warning(
                    f"数据库初始化失败（第 {attempt}/{retries} 次）: "
                    f"{type(exc).__name__}: {exc}；{INIT_RETRY_INTERVAL} 秒后重试"
                )
                await asyncio.sleep(INIT_RETRY_INTERVAL)
    assert last_error is not None
    raise last_error


async def init_db():
    """异步初始化数据库连接（支持多数据源 + 业务库降级）"""
    try:
        connections = _build_db_connections()
        apps = _build_db_apps()
        default_node = config.database().get_node(CORE_CONNECTION_ALIAS)

        tortoise_config = {
            "connections": connections,
            "apps": apps,
            "use_tz": False,
            "timezone": default_node.timezone,
        }

        descriptions = [
            _describe_connection(alias, config.database().get_node(alias), conn)
            for alias, conn in connections.items()
        ]
        logger.info(f"开始初始化数据库连接: {', '.join(descriptions)}")
        logger.info(f"已配置 {len(connections)} 个数据库节点: {list(connections.keys())}")

        try:
            await _init_with_retry(tortoise_config)
        except Exception as exc:
            # 核心库失败则直接抛出；业务库失败则降级，保证系统主体可用
            if len(connections) <= 1 or CORE_CONNECTION_ALIAS not in connections:
                raise
            degraded_connections = {
                CORE_CONNECTION_ALIAS: connections[CORE_CONNECTION_ALIAS]
            }
            degraded_apps = {
                name: app for name, app in apps.items()
                if app.get("default_connection") == CORE_CONNECTION_ALIAS
            }
            logger.warning(
                f"非核心数据源连接失败，已降级为仅启用 {CORE_CONNECTION_ALIAS}: "
                f"{type(exc).__name__}: {exc}"
            )
            await Tortoise.close_connections()
            tortoise_config["connections"] = degraded_connections
            tortoise_config["apps"] = degraded_apps
            await _init_with_retry(tortoise_config, retries=1)

        if default_node.echo:
            logger.info("SQL查询日志已启用")
            _configure_db_logging(enable=True, log_level="INFO")
        else:
            logger.info("SQL查询日志已禁用")
            _configure_db_logging(enable=False)

        # safe=True 使用 CREATE TABLE IF NOT EXISTS，不会覆盖已有业务表
        logger.info("开始生成数据库表结构（safe 模式）...")
        await Tortoise.generate_schemas(safe=True)
        logger.success("数据库连接初始化成功")
        return tortoise_config

    except Exception as e:
        error_msg = f"{type(e).__name__}: {str(e)}"
        logger.error(f"数据库初始化失败: {error_msg}", exc_info=True)
        raise


async def close_db():
    """关闭所有数据库连接"""
    try:
        await Tortoise.close_connections()
        logger.success("所有数据库连接已关闭")
    except Exception as e:
        logger.error(f"关闭数据库连接失败: {type(e).__name__}: {e}", exc_info=True)
