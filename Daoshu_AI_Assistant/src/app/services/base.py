"""
通用 Service 基类模块
================

提供所有 Service 的基础业务逻辑功能
"""

from typing import Any, Dict, Generic, List, Optional, Type, TypeVar
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import Base, ModelType
from app.repositories import BaseRepository

# 定义泛型类型变量
CreateSchemaType = TypeVar("CreateSchemaType", bound=Base)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=Base)
RepositoryType = TypeVar("RepositoryType", bound=BaseRepository)


class BaseService(Generic[ModelType, RepositoryType, CreateSchemaType, UpdateSchemaType]):
    """
    通用 Service 基类

    提供基础的业务逻辑，所有具体的 Service 都应该继承此类
    """

    def __init__(self, repository: RepositoryType):
        """
        初始化 Service

        Args:
            repository: Repository 实例
        """
        self.repository = repository

    async def get(self, db: AsyncSession, id: int) -> Optional[ModelType]:
        """
        根据 ID 获取单个对象

        Args:
            db: 数据库会话
            id: 对象 ID

        Returns:
            找到的对象，未找到返回 None
        """
        return await self.repository.get(db, id)

    async def get_multi(
        self,
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        order_by: Optional[Any] = None
    ) -> List[ModelType]:
        """
        获取多个对象（分页）

        Args:
            db: 数据库会话
            skip: 跳过的记录数
            limit: 返回的记录数
            order_by: 排序字段

        Returns:
            对象列表
        """
        return await self.repository.get_multi(
            db, skip=skip, limit=limit, order_by=order_by
        )

    async def count(self, db: AsyncSession) -> int:
        """
        获取对象总数

        Args:
            db: 数据库会话

        Returns:
            对象总数
        """
        return await self.repository.count(db)

    async def get_all(
        self,
        db: AsyncSession,
        order_by: Optional[Any] = None
    ) -> List[ModelType]:
        """
        获取所有对象

        Args:
            db: 数据库会话
            order_by: 排序字段

        Returns:
            对象列表
        """
        return await self.repository.get_all(db, order_by=order_by)

    async def create(
        self,
        db: AsyncSession,
        obj_in: CreateSchemaType
    ) -> ModelType:
        """
        创建新对象

        Args:
            db: 数据库会话
            obj_in: 创建对象的数据

        Returns:
            创建后的对象
        """
        return await self.repository.create(db, obj_in)

    async def create_from_dict(
        self,
        db: AsyncSession,
        obj_in: Dict[str, Any]
    ) -> ModelType:
        """
        从字典创建新对象

        Args:
            db: 数据库会话
            obj_in: 数据字典

        Returns:
            创建后的对象
        """
        return await self.repository.create_from_dict(db, obj_in)

    async def update(
        self,
        db: AsyncSession,
        id: int,
        obj_in: UpdateSchemaType
    ) -> Optional[ModelType]:
        """
        更新对象

        Args:
            db: 数据库会话
            id: 对象 ID
            obj_in: 更新的数据

        Returns:
            更新后的对象，未找到返回 None
        """
        db_obj = await self.repository.get(db, id=id)
        if not db_obj:
            return None
        
        return await self.repository.update(db, db_obj=db_obj, obj_in=obj_in)

    async def update_from_dict(
        self,
        db: AsyncSession,
        id: int,
        obj_in: Dict[str, Any]
    ) -> Optional[ModelType]:
        """
        从字典更新对象

        Args:
            db: 数据库会话
            id: 对象 ID
            obj_in: 数据字典

        Returns:
            更新后的对象，未找到返回 None
        """
        return await self.repository.update_from_dict(db, id=id, obj_in=obj_in)

    async def delete(self, db: AsyncSession, id: int) -> bool:
        """
        删除对象

        Args:
            db: 数据库会话
            id: 对象 ID

        Returns:
            是否删除成功
        """
        return await self.repository.delete(db, id)

    async def exists(self, db: AsyncSession, id: int) -> bool:
        """
        检查对象是否存在

        Args:
            db: 数据库会话
            id: 对象 ID

        Returns:
            对象是否存在
        """
        return await self.repository.exists(db, id)
