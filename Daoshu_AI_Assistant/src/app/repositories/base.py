"""
通用 Repository 基类模块
====================

提供所有 Repository 的基础 CRUD 功能
"""

from typing import Any, Dict, Generic, List, Optional, Type, TypeVar
from sqlalchemy import select, delete, update, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.expression import Select

from app.db import Base, ModelType

# 定义泛型类型变量
CreateSchemaType = TypeVar("CreateSchemaType", bound=Base)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=Base)


class BaseRepository(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    """
    通用 Repository 基类

    提供基础的 CRUD 操作，所有具体的 Repository 都应该继承此类
    """

    def __init__(self, model: Type[ModelType]):
        """
        初始化 Repository

        Args:
            model: 数据库模型类
        """
        self.model = model

    async def get(self, db: AsyncSession, id: int) -> Optional[ModelType]:
        """
        根据 ID 获取单个对象

        Args:
            db: 数据库会话
            id: 对象 ID

        Returns:
            找到的对象，未找到返回 None
        """
        result = await db.execute(select(self.model).where(self.model.id == id))
        return result.scalar_one_or_none()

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
        query = select(self.model).offset(skip).limit(limit)
        if order_by is not None:
            query = query.order_by(order_by)
        else:
            query = query.order_by(self.model.created_at.desc())
        
        result = await db.execute(query)
        return list(result.scalars().all())

    async def count(self, db: AsyncSession) -> int:
        """
        获取对象总数

        Args:
            db: 数据库会话

        Returns:
            对象总数
        """
        result = await db.execute(select(func.count()).select_from(self.model))
        return result.scalar_one()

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
        query = select(self.model)
        if order_by is not None:
            query = query.order_by(order_by)
        else:
            query = query.order_by(self.model.created_at.desc())
        
        result = await db.execute(query)
        return list(result.scalars().all())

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
        obj_data = obj_in.model_dump(exclude_unset=True)
        db_obj = self.model(**obj_data)
        
        db.add(db_obj)
        await db.flush()
        await db.refresh(db_obj)
        
        return db_obj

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
        db_obj = self.model(**obj_in)
        
        db.add(db_obj)
        await db.flush()
        await db.refresh(db_obj)
        
        return db_obj

    async def update(
        self,
        db: AsyncSession,
        db_obj: ModelType,
        obj_in: UpdateSchemaType
    ) -> ModelType:
        """
        更新对象

        Args:
            db: 数据库会话
            db_obj: 数据库中的对象
            obj_in: 更新的数据

        Returns:
            更新后的对象
        """
        obj_data = obj_in.model_dump(exclude_unset=True)
        
        for field, value in obj_data.items():
            setattr(db_obj, field, value)
        
        await db.flush()
        await db.refresh(db_obj)
        
        return db_obj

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
        db_obj = await self.get(db, id=id)
        if not db_obj:
            return None
        
        for field, value in obj_in.items():
            setattr(db_obj, field, value)
        
        await db.flush()
        await db.refresh(db_obj)
        
        return db_obj

    async def delete(self, db: AsyncSession, id: int) -> bool:
        """
        删除对象

        Args:
            db: 数据库会话
            id: 对象 ID

        Returns:
            是否删除成功
        """
        db_obj = await self.get(db, id=id)
        if not db_obj:
            return False
        
        await db.delete(db_obj)
        await db.flush()
        
        return True

    async def exists(self, db: AsyncSession, id: int) -> bool:
        """
        检查对象是否存在

        Args:
            db: 数据库会话
            id: 对象 ID

        Returns:
            对象是否存在
        """
        result = await db.execute(
            select(select(self.model.id).where(self.model.id == id).exists())
        )
        return result.scalar_one()
