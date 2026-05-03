"""
审计日志模块
========

提供用户操作审计功能，记录关键操作便于追踪和安全分析
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Optional, Any, Dict

from pydantic import BaseModel, Field

from .logger import get_logger

logger = get_logger(__name__)


class AuditAction(str, Enum):
    """审计操作类型"""
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"
    REGISTER = "register"
    PASSWORD_CHANGE = "password_change"
    PERMISSION_CHANGE = "permission_change"
    ACCESS_DENIED = "access_denied"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"


class AuditResource(str, Enum):
    """审计资源类型"""
    USER = "user"
    ORDER = "order"
    AUTH = "auth"
    SYSTEM = "system"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AuditLog(BaseModel):
    """审计日志模型"""
    timestamp: datetime = Field(default_factory=_utcnow)
    request_id: Optional[str] = Field(default=None)
    user_id: Optional[int] = Field(default=None)
    username: Optional[str] = Field(default=None)
    action: AuditAction = Field(...)
    resource: AuditResource = Field(...)
    resource_id: Optional[int] = Field(default=None)
    description: str = Field(...)
    ip_address: Optional[str] = Field(default=None)
    user_agent: Optional[str] = Field(default=None)
    status: str = Field(default="success")
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AuditLogger:
    """审计日志记录器"""

    def __init__(self):
        self.logger = logger

    async def log(
            self,
            action: AuditAction,
            resource: AuditResource,
            description: str,
            request_id: Optional[str] = None,
            user_id: Optional[int] = None,
            username: Optional[str] = None,
            resource_id: Optional[int] = None,
            ip_address: Optional[str] = None,
            user_agent: Optional[str] = None,
            status: str = "success",
            **metadata
    ):
        """
        记录审计日志
        
        Args:
            action: 操作类型
            resource: 资源类型
            description: 操作描述
            request_id: 请求 ID
            user_id: 用户 ID
            username: 用户名
            resource_id: 资源 ID
            ip_address: IP 地址
            user_agent: 用户代理
            status: 操作状态 (success/failed)
            **metadata: 其他元数据
        """
        audit_log = AuditLog(
            request_id=request_id,
            user_id=user_id,
            username=username,
            action=action,
            resource=resource,
            resource_id=resource_id,
            description=description,
            ip_address=ip_address,
            user_agent=user_agent,
            status=status,
            metadata=metadata
        )

        # 记录结构化日志
        log_func = self.logger.info if status == "success" else self.logger.warning
        log_func(
            "audit_log",
            request_id=request_id,
            user_id=user_id,
            username=username,
            action=action,
            resource=resource,
            resource_id=resource_id,
            description=description,
            ip_address=ip_address,
            status=status,
            metadata=metadata
        )

    async def log_login_success(
            self,
            user_id: int,
            username: str,
            request_id: Optional[str] = None,
            ip_address: Optional[str] = None,
            user_agent: Optional[str] = None
    ):
        """记录登录成功"""
        await self.log(
            action=AuditAction.LOGIN,
            resource=AuditResource.AUTH,
            description=f"User {username} logged in successfully",
            request_id=request_id,
            user_id=user_id,
            username=username,
            ip_address=ip_address,
            user_agent=user_agent,
            status="success"
        )

    async def log_login_failed(
            self,
            username: str,
            request_id: Optional[str] = None,
            ip_address: Optional[str] = None,
            user_agent: Optional[str] = None
    ):
        """记录登录失败"""
        await self.log(
            action=AuditAction.LOGIN,
            resource=AuditResource.AUTH,
            description=f"Login failed for user {username}",
            request_id=request_id,
            username=username,
            ip_address=ip_address,
            user_agent=user_agent,
            status="failed"
        )

    async def log_user_create(
            self,
            user_id: int,
            username: str,
            request_id: Optional[str] = None,
            ip_address: Optional[str] = None
    ):
        """记录用户创建"""
        await self.log(
            action=AuditAction.CREATE,
            resource=AuditResource.USER,
            resource_id=user_id,
            description=f"User {username} was created",
            request_id=request_id,
            username=username,
            ip_address=ip_address,
            status="success"
        )

    async def log_order_create(
            self,
            order_id: int,
            user_id: int,
            amount: float,
            request_id: Optional[str] = None
    ):
        """记录订单创建"""
        await self.log(
            action=AuditAction.CREATE,
            resource=AuditResource.ORDER,
            resource_id=order_id,
            description=f"Order {order_id} was created with amount {amount}",
            request_id=request_id,
            user_id=user_id,
            status="success",
            amount=amount
        )

    async def log_user_info_read(
            self,
            user_id: int,
            username: str,
            request_id: Optional[str] = None,
            ip_address: Optional[str] = None
    ):
        """记录用户信息查询"""
        await self.log(
            action=AuditAction.READ,
            resource=AuditResource.USER,
            resource_id=user_id,
            description=f"User {username} accessed their profile information",
            request_id=request_id,
            user_id=user_id,
            username=username,
            ip_address=ip_address,
            status="success"
        )


# 全局审计日志实例
audit_logger = AuditLogger()
