"""
应用异常模块
===========

提供统一的异常类、错误响应格式和全局异常处理器。
采用分层设计：
- 自定义异常类（AppException 及其子类）
- 统一错误响应生成函数
- 全局异常处理器
- 异常处理器注册函数
"""
import traceback
from typing import Any, Dict, Optional
from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.config import settings
from .logger import get_logger

logger = get_logger(__name__)


# ------------------------------
# 1. 自定义异常类
# ------------------------------
class AppException(HTTPException):
    """
    应用基础异常类

    所有自定义异常都应继承此类，提供统一的错误码和消息格式。

    Attributes:
        status_code: HTTP 状态码
        detail: 错误详情字典，包含 message 和 code
        code: 业务错误码字符串
    """
    def __init__(
        self,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail: str = "Internal server error",
        code: str = "INTERNAL_ERROR"
    ):
        super().__init__(
            status_code=status_code,
            detail={"message": detail, "code": code}
        )
        self.business_code = code


class NotFoundException(AppException):
    """资源未找到异常 (404)"""
    def __init__(self, detail: str = "Resource not found", resource: str = None):
        message = f"{resource} not found" if resource else detail
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=message,
            code="NOT_FOUND"
        )


class UnauthorizedException(AppException):
    """未授权异常 (401)"""
    def __init__(self, detail: str = "Unauthorized"):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            code="UNAUTHORIZED"
        )


class ForbiddenException(AppException):
    """禁止访问异常 (403)"""
    def __init__(self, detail: str = "Forbidden"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail,
            code="FORBIDDEN"
        )


class ValidationException(AppException):
    """数据验证异常 (422)"""
    def __init__(self, detail: str = "Validation error", field: str = None):
        message = f"Invalid {field}" if field else detail
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=message,
            code="VALIDATION_ERROR"
        )


class BusinessException(AppException):
    """
    业务逻辑异常 (400)

    用于处理业务规则违反的情况，如余额不足、状态不允许等。
    """
    def __init__(self, detail: str = "Business logic error", code: str = "BUSINESS_ERROR"):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=detail,
            code=code
        )


# ------------------------------
# 2. 统一错误响应模型
# ------------------------------
class ErrorResponse(BaseModel):
    """统一的错误响应格式"""
    code: int
    message: str
    data: Optional[Dict[str, Any]] = None
    error_code: Optional[str] = None
    request_id: Optional[str] = None

    model_config = {"arbitrary_types_allowed": True}


def create_error_response(
    status_code: int,
    message: str,
    code: str,
    data: Optional[Dict[str, Any]] = None,
    request_id: Optional[str] = None
) -> JSONResponse:
    """
    创建统一的错误响应

    Args:
        status_code: HTTP 状态码
        message: 错误消息
        code: 业务错误码
        data: 额外错误数据（仅开发环境返回）
        request_id: 请求 ID

    Returns:
        JSONResponse: 标准化的错误响应对象
    """
    response_data = ErrorResponse(
        code=status_code,
        message=message,
        data=data,
        error_code=code,
        request_id=request_id
    ).model_dump()

    return JSONResponse(
        status_code=status_code,
        content=response_data,
        headers={"X-Content-Type-Options": "nosniff"} if not settings.DEBUG else {}
    )


# ------------------------------
# 3. 全局异常处理器
# ------------------------------
async def app_exception_handler(request: Request, exc: AppException):
    """
    处理应用自定义异常

    记录 INFO 级别日志，返回标准化错误响应。
    """
    request_id = getattr(request.state, "request_id", "unknown")

    message = exc.detail.get("message") if isinstance(exc.detail, dict) else str(exc.detail)
    code = exc.detail.get("code") if isinstance(exc.detail, dict) else "UNKNOWN"

    logger.info(
        "App exception",
        path=str(request.url),
        status=exc.status_code,
        code=code,
        message=message,
        request_id=request_id
    )

    return create_error_response(
        status_code=exc.status_code,
        message=message,
        code=code,
        request_id=request_id
    )


async def http_exception_handler(request: Request, exc: HTTPException):
    """
    处理 FastAPI HTTPException

    处理非自定义的 HTTPException，如参数验证失败等。
    """
    request_id = getattr(request.state, "request_id", "unknown")

    logger.info(
        "HTTP exception",
        path=str(request.url),
        status=exc.status_code,
        detail=exc.detail,
        request_id=request_id
    )

    return create_error_response(
        status_code=exc.status_code,
        message=str(exc.detail),
        code="HTTP_ERROR",
        request_id=request_id
    )


async def validation_exception_handler(request: Request, exc):
    """
    处理 Pydantic 验证错误 (422)
    """
    request_id = getattr(request.state, "request_id", "unknown")

    logger.warning(
        "Validation exception",
        path=str(request.url),
        errors=exc.errors(),
        request_id=request_id
    )

    return create_error_response(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        message="Validation error",
        code="VALIDATION_ERROR",
        data={"details": exc.errors()},
        request_id=request_id
    )


async def integrity_error_handler(request: Request, exc: IntegrityError):
    """
    处理数据库完整性约束错误

    智能识别约束冲突类型，返回友好的错误提示。
    """
    request_id = getattr(request.state, "request_id", "unknown")

    logger.error(
        "Database integrity error",
        path=str(request.url),
        error=str(exc.orig),
        request_id=request_id,
        exc_info=exc
    )

    error_msg = str(exc.orig).lower()

    if "duplicate" in error_msg or "unique" in error_msg:
        detail = "数据已存在，请勿重复提交"
        code = "DUPLICATE_ENTRY"
    elif "foreign key" in error_msg:
        detail = "关联数据不存在，请检查输入的关联ID"
        code = "FOREIGN_KEY_VIOLATION"
    elif "not null" in error_msg:
        detail = "必填字段不能为空"
        code = "NOT_NULL_VIOLATION"
    else:
        detail = "数据约束冲突，请检查输入内容"
        code = "INTEGRITY_ERROR"

    error_data = None
    if settings.DEBUG:
        error_data = {
            "error_type": "IntegrityError",
            "error_detail": str(exc.orig),
            "constraint": exc.constraint if hasattr(exc, "constraint") else None
        }

    return create_error_response(
        status_code=status.HTTP_400_BAD_REQUEST,
        message=detail,
        code=code,
        data=error_data,
        request_id=request_id
    )


async def sqlalchemy_error_handler(request: Request, exc: SQLAlchemyError):
    """
    处理 SQLAlchemy 数据库错误

    记录 ERROR 级别日志，生产环境隐藏技术细节。
    """
    request_id = getattr(request.state, "request_id", "unknown")

    logger.error(
        "SQLAlchemy error",
        path=str(request.url),
        error_type=type(exc).__name__,
        request_id=request_id,
        exc_info=exc
    )

    error_data = None
    if settings.DEBUG:
        error_data = {
            "error_type": type(exc).__name__,
            "error_detail": str(exc),
            "traceback": traceback.format_exc()
        }

    return create_error_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        message="数据库操作失败，请稍后重试",
        code="DATABASE_ERROR",
        data=error_data,
        request_id=request_id
    )


async def general_exception_handler(request: Request, exc: Exception):
    """
    处理所有未捕获的异常

    记录 CRITICAL 级别日志，这是最后的异常防线。
    """
    request_id = getattr(request.state, "request_id", "unknown")

    logger.critical(
        "Uncaught exception",
        path=str(request.url),
        error_type=type(exc).__name__,
        request_id=request_id,
        exc_info=exc
    )

    error_data = None
    if settings.DEBUG:
        error_data = {
            "error_type": type(exc).__name__,
            "error_detail": str(exc),
            "traceback": traceback.format_exc()
        }

    message = "服务器内部错误" if not settings.DEBUG else f"未捕获异常：{str(exc)[:200]}"

    return create_error_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        message=message,
        code="INTERNAL_ERROR",
        data=error_data,
        request_id=request_id
    )


# ------------------------------
# 4. 异常处理器注册函数
# ------------------------------
def register_exception_handlers(app):
    """
    注册全局异常处理器到 FastAPI 应用

    优先级顺序（子类在前，父类在后）：
    1. AppException（自定义业务异常）
    2. HTTPException（FastAPI HTTP 异常）
    3. IntegrityError（数据库完整性约束）
    4. SQLAlchemyError（数据库通用错误）
    5. Exception（兜底异常）

    Args:
        app: FastAPI 应用实例

    Usage:
        from src.app.core.exceptions import register_exception_handlers
        register_exception_handlers(app)
    """
    from starlette.exceptions import HTTPException as StarletteHTTPException

    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(IntegrityError, integrity_error_handler)
    app.add_exception_handler(SQLAlchemyError, sqlalchemy_error_handler)
    app.add_exception_handler(Exception, general_exception_handler)

    logger.info("Exception handlers registered successfully")





