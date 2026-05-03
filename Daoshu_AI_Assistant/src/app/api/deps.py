from typing import Optional

from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import User
from app.services import UserService
from app.utils import UnauthorizedException, ForbiddenException, decode_access_token

security = HTTPBearer()


async def get_current_user(
        credentials: HTTPAuthorizationCredentials = Depends(security),
        db: AsyncSession = Depends(get_db)
) -> User:
    """
    获取当前认证用户的依赖函数。

    从请求头中提取Bearer Token，验证并解析token，
    然后从数据库中获取对应的用户信息。

    Args:
        credentials: HTTP授权凭证对象，包含从请求头中提取的token信息。
        db: 异步数据库会话对象，用于查询用户数据。

    Returns:
        User: 当前认证的用户对象。

    Raises:
        UnauthorizedException: 当token无效、无法解析或用户不存在时抛出。
        ForbiddenException: 当用户账户处于非激活状态时抛出。
    """
    token = credentials.credentials
    payload = decode_access_token(token)
    if not payload:
        raise UnauthorizedException(detail="Invalid authentication credentials")

    email: Optional[str] = payload.get("sub")
    if not email:
        raise UnauthorizedException(detail="Invalid authentication credentials")

    user_service = UserService(db)
    user = await user_service.get_by_email(email)
    if not user:
        raise UnauthorizedException(detail="User not found")

    if not user.is_active:
        raise ForbiddenException(detail="Inactive user")

    return user


async def get_current_active_user(
        current_user: User = Depends(get_current_user)
) -> User:
    """
    获取当前激活用户的依赖函数。

    基于get_current_user进行二次验证，确保用户处于激活状态。

    Args:
        current_user: 通过get_current_user获取的当前用户对象。

    Returns:
        User: 处于激活状态的当前用户对象。

    Raises:
        ForbiddenException: 当用户账户处于非激活状态时抛出。
    """
    if not current_user.is_active:
        raise ForbiddenException(detail="Inactive user")
    return current_user


async def get_current_superuser(
        current_user: User = Depends(get_current_user)
) -> User:
    """
    获取当前超级用户的依赖函数。

    基于get_current_user进行权限检查，确保用户具有超级管理员权限。

    Args:
        current_user: 通过get_current_user获取的当前用户对象。

    Returns:
        User: 具有超级管理员权限的当前用户对象。

    Raises:
        ForbiddenException: 当用户不具备超级管理员权限时抛出。
    """
    if not current_user.is_superuser:
        raise ForbiddenException(detail="The user doesn't have enough privileges")
    return current_user
