"""
限流模块
=====

提供 API 请求限流功能，防止滥用和 DDoS 攻击
"""

from fastapi import Request, status
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi.responses import JSONResponse
from app.config import settings


def rate_limit_key_func(request: Request) -> str:
    """
    生成限流键的函数
    
    优先使用用户 ID（认证用户），否则使用 IP 地址
    
    Args:
        request: FastAPI 请求对象
    
    Returns:
        限流键字符串
    """
    # 如果有认证用户，使用用户 ID
    if hasattr(request.state, "user") and request.state.user:
        return f"user:{request.state.user.id}"
    
    # 否则使用 IP 地址
    return get_remote_address(request)


# 创建限流器实例
limiter = Limiter(
    key_func=rate_limit_key_func,
    headers_enabled=False,
    enabled=settings.RATE_LIMIT_ENABLED,
    strategy="fixed-window",
    storage_uri=settings.REDIS_URL if settings.RATE_LIMIT_USE_REDIS else None,
)


def rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    """
    限流异常处理器
    
    Args:
        request: FastAPI 请求对象
        exc: 限流异常
    
    Returns:
        格式化的 JSON 响应
    """
    retry_after = exc.headers.get("Retry-After", "60")
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={
            "code": status.HTTP_429_TOO_MANY_REQUESTS,
            "message": "Too many requests, please try again later.",
            "error_code": "RATE_LIMIT_EXCEEDED",
            "details": {
                "retry_after": retry_after
            },
            "request_id": getattr(request.state, "request_id", None)
        },
        headers=exc.headers
    )


# 便捷装饰器
limit_per_minute = limiter.limit(f"{settings.RATE_LIMIT_PER_MINUTE}/minute")
limit_per_hour = limiter.limit(f"{settings.RATE_LIMIT_PER_HOUR}/hour")
limit_per_day = limiter.limit(f"{settings.RATE_LIMIT_PER_DAY}/day")
