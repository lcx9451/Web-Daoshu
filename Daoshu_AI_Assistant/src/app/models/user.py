"""
用户模型模块
=========

定义用户相关的数据库模型
"""

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Boolean, DateTime
from app.db import Base
from typing import TYPE_CHECKING, List, Optional

if TYPE_CHECKING:
    from app.models.mcp import MCPConfig
    from app.models.chat import Chat
    from app.models.knowledge import KnowledgeBase


class User(Base):
    """
    用户模型

    存储用户的基本信息、认证信息和权限信息
    """
    # 邮箱 - 唯一，用于登录
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
        comment='用户邮箱'
    )

    # 用户名 - 唯一
    username: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=False,
        comment='用户名'
    )

    # 密码哈希 - 不存储明文密码
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment='密码哈希'
    )

    # 账号状态
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        index=True,
        comment='是否激活'
    )

    # 超级管理员权限
    is_superuser: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment='是否超级管理员'
    )

    # 最后登录时间
    last_login: Mapped[Optional[DateTime]] = mapped_column(
        DateTime,
        nullable=True,
        comment='最后登录时间'
    )

    # 关联的MCP配置
    mcp_configs: Mapped[List['MCPConfig']] = relationship(
        'MCPConfig',
        back_populates='user',
        cascade='all, delete-orphan'
    )

    # 关联的知识库
    knowledge_bases: Mapped[List['KnowledgeBase']] = relationship(
        'KnowledgeBase',
        back_populates='user',
        cascade='all, delete-orphan'
    )

    # 关联的聊天会话
    chats: Mapped[List['Chat']] = relationship(
        'Chat',
        back_populates='user',
        cascade='all, delete-orphan',
        lazy='select'
    )

    def __repr__(self) -> str:
        """
        返回用户的字符串表示
        """
        return f"<User(id={self.id}, email='{self.email}', username='{self.username}')>"
