import structlog
import logging
import json
import sys
from logging.handlers import RotatingFileHandler
from typing import Optional, Any
from pathlib import Path
from contextvars import ContextVar

from app.config import settings

request_id_var: ContextVar[str] = ContextVar("request_id", default="")


def add_request_id(
        logger: logging.Logger, method_name: str, event_dict: dict[str, Any]
) -> dict[str, Any]:
    """
    为日志事件添加请求 ID 的 structlog 处理器。

    从上下文变量中提取当前请求的唯一标识符，并将其添加到日志事件字典中，
    便于在分布式系统或并发请求中追踪特定请求的完整日志链路。

    Args:
        logger: Python 标准日志记录器实例。
        method_name: 被调用的日志方法名称（如 debug、info、error 等）。
        event_dict: 包含日志事件数据的字典，会被修改后返回。

    Returns:
        dict[str, Any]: 添加了 request_id 字段的事件字典（如果存在请求 ID）。
    """
    try:
        request_id = request_id_var.get()
        if request_id:
            event_dict["request_id"] = request_id
    except Exception:
        pass
    return event_dict


def configure_logging(
        log_level: Optional[str] = None,
        log_file: Optional[str] = None
):
    """
    配置应用的日志系统。

    基于 structlog 和 Python 标准 logging 模块配置完整的日志处理链路，
    支持控制台和文件两种输出方式，并根据运行环境自动选择格式化策略：
    - 开发环境：使用彩色控制台输出，便于阅读
    - 生产环境：使用 JSON 格式输出，便于日志聚合和分析

    配置内容包括：
    - 日志级别设置
    - 控制台和文件处理器（支持日志轮转）
    - structlog 处理器链（时间戳、异常信息、请求 ID 等）
    - 第三方库日志传播控制

    Args:
        log_level: 日志级别字符串（DEBUG/INFO/WARNING/ERROR/CRITICAL），
                   如果为 None 则根据 settings.DEBUG 自动判断。
        log_file: 日志文件路径，如果提供则启用文件日志并配置轮转策略
                  （单文件最大 10MB，保留 5 个备份文件）。
    """
    log_level = log_level or (
        "DEBUG" if settings.DEBUG else "INFO"
    )
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)

    # 配置日志处理器：控制台输出和可选的文件输出
    handlers = []

    console_handler = logging.StreamHandler(sys.stdout)
    handlers.append(console_handler)

    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=10 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8"
        )
        handlers.append(file_handler)

    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)

    for handler in handlers:
        root_logger.addHandler(handler)

    # 配置 structlog 处理器链，按顺序处理日志事件
    processors = [
        structlog.stdlib.filter_by_level,
        add_request_id,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso", utc=True, key="@timestamp"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
    ]

    # 根据运行环境选择不同的日志格式化策略
    if settings.ENVIRONMENT == "development":
        processors.extend([
            structlog.dev.set_exc_info,
            structlog.dev.ConsoleRenderer(
                colors=True,
                exception_formatter=structlog.dev.plain_traceback
            )
        ])
    else:
        processors.append(
            structlog.processors.JSONRenderer(serializer=json.dumps)
        )

    structlog.configure(
        processors=processors,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True
    )

    # 禁用第三方库的独立日志处理器，统一通过根日志器管理
    for name in ["uvicorn", "uvicorn.access", "uvicorn.error", "fastapi"]:
        logging.getLogger(name).propagate = True
        logging.getLogger(name).handlers = []


def get_logger(name: str, **kwargs) -> structlog.stdlib.BoundLogger:
    """
    获取结构化的日志记录器实例。

    创建或获取指定名称的 structlog 日志记录器，支持绑定额外的上下文信息
    到所有通过该记录器输出的日志事件中，便于日志分类和过滤。

    Args:
        name: 日志记录器名称，通常使用模块名或类名作为标识。
        **kwargs: 需要绑定到日志记录器的额外键值对，会附加到所有日志事件中。

    Returns:
        structlog.stdlib.BoundLogger: 配置好的结构化日志记录器实例。

    Example:
        >>> logger = get_logger("user_service")
        >>> logger.info("User created", user_id=123)
        >>>
        >>> db_logger = get_logger("database", module="db")
        >>> db_logger.error("Connection failed")
    """
    logger = structlog.get_logger(name)
    if kwargs:
        logger = logger.bind(**kwargs)
    return logger


# 自动配置日志系统
configure_logging(
    log_level=settings.LOG_LEVEL,
    log_file=settings.LOG_FILE
)


