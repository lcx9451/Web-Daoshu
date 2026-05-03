"""
认证 API 模块
==========

提供用户注册、登录和个人信息查询功能
"""

from typing import Any
from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.db import get_db
from app.schemas import UserCreate, UserResponse, LoginRequest, TokenResponse, UserDetailResponse, UserStats
from app.schemas import Response
from app.services import UserService
from app.api import get_current_user
from app.models import User
from app.utils import create_access_token
from app.utils import UnauthorizedException
from app.utils import limit_per_minute, limit_per_hour
from app.utils import audit_logger

router = APIRouter(prefix="/auth", tags=["身份验证"])


@router.post("/register", response_model=Response[UserResponse], summary="用户注册")
@limit_per_minute
@limit_per_hour
async def register(
    request: Request,
    user_in: UserCreate,
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    用户注册

    - 使用邮箱和密码创建新用户
    - 邮箱和用户名是唯一的
    - 密码会被哈希存储
    - 有限流保护
    """
    user_service = UserService(db)
    user = await user_service.create(user_in)
    
    # 记录审计日志
    request_id = getattr(request.state, "request_id", None)
    ip_address = request.client.host if request.client else None
    
    await audit_logger.log_user_create(
        user_id=user.id,
        username=user.username,
        request_id=request_id,
        ip_address=ip_address
    )
    
    return Response.success(data=user, message="注册成功")


@router.post("/login", response_model=Response[TokenResponse], summary="用户登录")
@limit_per_minute
async def login(
    request: Request,
    login_data: LoginRequest,
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    用户登录

    - 使用邮箱和密码验证用户身份
    - 返回 JWT 令牌用于后续认证
    - 未激活的用户无法登录
    - 有限流保护
    """
    user_service = UserService(db)
    request_id = getattr(request.state, "request_id", None)
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    
    user = await user_service.authenticate(login_data.email, login_data.password)

    if not user:
        # 记录登录失败审计日志
        await audit_logger.log_login_failed(
            username=login_data.email,
            request_id=request_id,
            ip_address=ip_address,
            user_agent=user_agent
        )
        raise UnauthorizedException(detail="邮箱或密码错误")
    
    # 记录登录成功审计日志
    await audit_logger.log_login_success(
        user_id=user.id,
        username=user.username,
        request_id=request_id,
        ip_address=ip_address,
        user_agent=user_agent
    )

    access_token = create_access_token(data={"sub": user.email})
    return Response.success(
        data={"access_token": access_token, "token_type": "bearer"},
        message="登录成功"
    )


@router.get("/me", response_model=Response[UserDetailResponse], summary="获取当前用户详细信息")
@limit_per_minute
async def get_current_user_info(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """
    获取当前已认证用户的详细信息

    - 需要有效的认证令牌
    - 返回用户的基本信息和统计数据
    """
    # 记录审计日志
    request_id = getattr(request.state, "request_id", None)
    ip_address = request.client.host if request.client else None
    
    await audit_logger.log_user_info_read(
        user_id=current_user.id,
        username=current_user.username,
        request_id=request_id,
        ip_address=ip_address
    )
    
    # 获取用户详细信息
    user_service = UserService(db)
    user_detail = await user_service.get_user_detail(current_user.id)
    
    # 构建响应数据
    user_response = UserResponse.model_validate(user_detail["user"])
    stats = UserStats(**user_detail["stats"])
    
    response_data = UserDetailResponse(
        **user_response.model_dump(),
        stats=stats
    )
    
    return Response.success(data=response_data, message="获取用户信息成功")
