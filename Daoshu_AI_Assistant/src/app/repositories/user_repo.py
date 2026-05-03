"""
用户 Repository 模块
================

提供用户相关的数据库操作
"""

from typing import Optional, List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, func
from app.models import User
from app.models.knowledge import KnowledgeBase
from app.models.mcp import MCPConfig
from .base import BaseRepository


class UserRepository(BaseRepository[User, Any, Any]):
    """
    用户 Repository

    继承自 BaseRepository，额外提供用户特定的查询方法
    """

    def __init__(self):
        super().__init__(model=User)

    async def get_by_email(
        self,
        db: AsyncSession,
        email: str
    ) -> Optional[User]:
        """
        根据邮箱查询用户

        Args:
            db: 数据库会话
            email: 用户邮箱

        Returns:
            找到的用户，未找到返回 None
        """
        result = await db.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def get_by_username(
        self,
        db: AsyncSession,
        username: str
    ) -> Optional[User]:
        """
        根据用户名查询用户

        Args:
            db: 数据库会话
            username: 用户名

        Returns:
            找到的用户，未找到返回 None
        """
        result = await db.execute(
            select(User).where(User.username == username)
        )
        return result.scalar_one_or_none()

    async def search(
        self,
        db: AsyncSession,
        keyword: str,
        skip: int = 0,
        limit: int = 100
    ) -> List[User]:
        """
        根据关键词搜索用户

        Args:
            db: 数据库会话
            keyword: 搜索关键词
            skip: 跳过记录数
            limit: 返回记录数

        Returns:
            用户列表
        """
        result = await db.execute(
            select(User)
            .where(
                or_(
                    User.email.contains(keyword),
                    User.username.contains(keyword)
                )
            )
            .offset(skip)
            .limit(limit)
            .order_by(User.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_active_users(
        self,
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100
    ) -> List[User]:
        """
        获取所有激活用户

        Args:
            db: 数据库会话
            skip: 跳过记录数
            limit: 返回记录数

        Returns:
            激活用户列表
        """
        result = await db.execute(
            select(User)
            .where(User.is_active == True)
            .offset(skip)
            .limit(limit)
            .order_by(User.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_user_stats(
        self,
        db: AsyncSession,
        user_id: int
    ) -> Dict[str, int]:
        """
        获取用户统计信息

        Args:
            db: 数据库会话
            user_id: 用户 ID

        Returns:
            包含统计信息的字典
        """
        # 获取知识库数量
        kb_result = await db.execute(
            select(func.count(KnowledgeBase.id)).where(KnowledgeBase.user_id == user_id)
        )
        knowledge_base_count = kb_result.scalar() or 0

        # 获取 MCP 配置数量
        mcp_result = await db.execute(
            select(func.count(MCPConfig.id)).where(MCPConfig.user_id == user_id)
        )
        mcp_config_count = mcp_result.scalar() or 0

        return {
            "knowledge_base_count": knowledge_base_count,
            "mcp_config_count": mcp_config_count
        }
