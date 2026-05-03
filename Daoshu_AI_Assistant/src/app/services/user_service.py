"""
用户 Service 模块
=============

提供用户相关的业务逻辑
"""

from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import User
from app.schemas import UserCreate, UserUpdate
from app.repositories import UserRepository
from .base import BaseService
from app.utils import get_password_hash, verify_password
from app.utils import NotFoundException, ValidationException


class UserService(BaseService[User, UserRepository, UserCreate, UserUpdate]):
    """
    用户 Service

    继承自 BaseService，提供用户特定的业务逻辑
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = UserRepository()

    async def create(self, user_in: UserCreate) -> User:
        """
        创建用户

        Args:
            user_in: 用户创建数据

        Returns:
            创建后的用户

        Raises:
            ValidationException: 邮箱已存在或用户名已存在
        """
        # 检查邮箱是否已存在
        existing_user = await self.repository.get_by_email(self.db, user_in.email)
        if existing_user:
            raise ValidationException(detail="邮箱已被注册")

        # 检查用户名是否已存在
        existing_user = await self.repository.get_by_username(self.db, user_in.username)
        if existing_user:
            raise ValidationException(detail="用户名已被使用")

        # 准备数据 - 密码哈希
        user_data = user_in.model_dump()
        user_data["hashed_password"] = get_password_hash(user_data.pop("password"))

        return await self.repository.create_from_dict(self.db, user_data)

    async def get_by_email(self, email: str) -> Optional[User]:
        """
        根据邮箱查询用户

        Args:
            email: 用户邮箱

        Returns:
            找到的用户，未找到返回 None
        """
        return await self.repository.get_by_email(self.db, email)

    async def get_by_username(self, username: str) -> Optional[User]:
        """
        根据用户名查询用户

        Args:
            username: 用户名

        Returns:
            找到的用户，未找到返回 None
        """
        return await self.repository.get_by_username(self.db, username)

    async def authenticate(self, email: str, password: str) -> Optional[User]:
        """
        验证用户身份

        Args:
            email: 用户邮箱
            password: 用户密码

        Returns:
            验证通过的用户，验证失败返回 None
        """
        user = await self.repository.get_by_email(self.db, email)
        if not user:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        if not user.is_active:
            return None
        return user

    async def update(self, user_id: int, user_in: UserUpdate) -> Optional[User]:
        """
        更新用户信息

        Args:
            user_id: 用户 ID
            user_in: 用户更新数据

        Returns:
            更新后的用户，未找到返回 None

        Raises:
            ValidationException: 邮箱或用户名已存在
        """
        # 检查用户是否存在
        user = await self.repository.get(self.db, user_id)
        if not user:
            raise NotFoundException(detail="用户不存在")

        # 检查邮箱是否已被其他用户使用
        if user_in.email and user_in.email != user.email:
            existing_user = await self.repository.get_by_email(self.db, user_in.email)
            if existing_user:
                raise ValidationException(detail="邮箱已被使用")

        # 检查用户名是否已被其他用户使用
        if user_in.username and user_in.username != user.username:
            existing_user = await self.repository.get_by_username(self.db, user_in.username)
            if existing_user:
                raise ValidationException(detail="用户名已被使用")

        # 准备更新数据
        user_data = user_in.model_dump(exclude_unset=True)

        # 如果包含密码，需要哈希
        if "password" in user_data:
            user_data["hashed_password"] = get_password_hash(user_data.pop("password"))

        return await self.repository.update_from_dict(self.db, user_id, user_data)

    async def search(self, keyword: str, skip: int = 0, limit: int = 100) -> List[User]:
        """
        根据关键词搜索用户

        Args:
            keyword: 搜索关键词
            skip: 跳过记录数
            limit: 返回记录数

        Returns:
            用户列表
        """
        return await self.repository.search(self.db, keyword, skip, limit)

    async def get_active_users(self, skip: int = 0, limit: int = 100) -> List[User]:
        """
        获取所有激活用户

        Args:
            skip: 跳过记录数
            limit: 返回记录数

        Returns:
            激活用户列表
        """
        return await self.repository.get_active_users(self.db, skip, limit)

    async def get_user_detail(self, user_id: int) -> dict:
        """
        获取用户详细信息（包含统计数据）

        Args:
            user_id: 用户 ID

        Returns:
            包含用户信息和统计数据的字典
        """
        # 获取用户基础信息
        user = await self.repository.get(self.db, user_id)
        if not user:
            raise NotFoundException(detail="用户不存在")

        # 获取用户统计信息
        stats = await self.repository.get_user_stats(self.db, user_id)

        return {
            "user": user,
            "stats": stats
        }
