"""
数据库模型基类模块
================

提供所有数据库模型的基础功能和通用字段
"""

from datetime import datetime, timezone
from typing import Any, Dict, Generic, List, Optional, Type, TypeVar
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, declared_attr

# 定义泛型类型
ModelType = TypeVar("ModelType", bound="Base")


class Base(DeclarativeBase):
    """
    SQLAlchemy 声明式基类

    所有数据库模型都应该继承此类，提供通用的字段和功能
    """

    @declared_attr.directive
    def __tablename__(cls) -> str:
        """
        自动生成表名

        将类名从驼峰式转换为下划线式，例如: UserOrder -> user_order
        """
        # 自定义表名映射（处理复数和特殊情况）
        custom_names = {
            "User": "users",
            "MCPConfig": "mcp_configs",
            "KnowledgeBase": "knowledge_bases",
            "Document": "documents",
            "Chat": "chats",
            "Message": "messages"
        }
        if cls.__name__ in custom_names:
            return custom_names[cls.__name__]
        
        # 默认转换驼峰命名到下划线命名
        name = cls.__name__
        import re
        s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
        return re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1).lower()

    # 主键 - 自增 ID
    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
        autoincrement=True,
        comment="主键 ID"
    )

    # 创建时间 - 默认当前时间
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(),
        nullable=False,
        index=True,
        comment="创建时间"
    )

    # 更新时间 - 创建和更新时自动设置
    updated_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(),
        onupdate=lambda: datetime.now(),
        nullable=False,
        index=True,
        comment="更新时间"
    )

    def to_dict(self) -> Dict[str, Any]:
        """
        将模型对象转换为字典

        Returns:
            包含所有字段的字典
        """
        result = {}
        for column in self.__table__.columns:
            value = getattr(self, column.name)
            # 处理 datetime 类型
            if isinstance(value, datetime):
                result[column.name] = value.isoformat()
            else:
                result[column.name] = value
        return result

    def __repr__(self) -> str:
        """
        返回模型的字符串表示
        """
        return f"<{self.__class__.__name__}(id={self.id})>"
