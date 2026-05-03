"""
用户 API 模块
==========

提供用户管理的 CRUD 操作
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.schemas import Response, PageResponse, PaginationParams
from app.schemas import UserCreate, UserUpdate, UserResponse
from app.services import UserService
from app.utils import NotFoundException

router = APIRouter(prefix="/users", tags=["用户管理"])


@router.post("/create_user", response_model=Response[UserResponse], summary="创建用户")
async def create_user(
        user_in: UserCreate,
        db: AsyncSession = Depends(get_db)
):
    """
    创建新用户

    - 需要提供邮箱、用户名和密码
    - 邮箱和用户名必须唯一
    - 密码会被哈希存储
    """
    user_service = UserService(db)
    user = await user_service.create(user_in)
    return Response.success(data=user, message="创建用户成功")


@router.get("/get_users", response_model=Response[PageResponse[UserResponse]], summary="获取用户列表")
async def get_users(
        pagination: PaginationParams = Depends(),
        db: AsyncSession = Depends(get_db)
):
    """
    获取用户列表（分页）

    - 支持分页查询
    - 默认每页 20 条记录
    - 按创建时间倒序排列
    """
    user_service = UserService(db)
    users = await user_service.get_multi(skip=pagination.skip, limit=pagination.page_size)
    total = await user_service.count()

    page_response = PageResponse.create(
        items=users,
        total=total,
        page=pagination.page,
        page_size=pagination.page_size
    )

    return Response.success(data=page_response, message="获取用户列表成功")


@router.get("/{user_id}", response_model=Response[UserResponse], summary="获取用户详情")
async def get_user(
        user_id: int,
        db: AsyncSession = Depends(get_db)
):
    """
    根据用户 ID 获取用户详情

    - 返回用户的所有信息（除密码外）
    """
    user_service = UserService(db)
    user = await user_service.get(user_id)
    if not user:
        raise NotFoundException(detail="用户不存在")
    return Response.success(data=user, message="获取用户信息成功")


@router.put("/{user_id}", response_model=Response[UserResponse], summary="更新用户信息")
async def update_user(
        user_id: int,
        user_in: UserUpdate,
        db: AsyncSession = Depends(get_db)
):
    """
    更新用户信息

    - 支持更新邮箱、用户名和密码
    - 邮箱和用户名不能与现有用户冲突
    - 更新密码时需要提供新密码
    """
    user_service = UserService(db)
    user = await user_service.update(user_id, user_in)
    return Response.success(data=user, message="更新用户成功")


@router.delete("/{user_id}", response_model=Response[None], summary="删除用户")
async def delete_user(
        user_id: int,
        db: AsyncSession = Depends(get_db)
):
    """
    删除用户

    - 此操作不可逆
    - 删除后用户关联的数据（如订单）也会被级联删除
    """
    user_service = UserService(db)
    await user_service.delete(user_id)
    return Response.success(data=None, message="删除用户成功")
