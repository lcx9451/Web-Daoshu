"""
MCP配置模型模块
=============

定义MCP配置相关的数据库模型
"""

from sqlalchemy import String, Text, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db import Base
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.user import User


class MCPConfig(Base):
    """
    MCP配置模型

    存储用户的MCP服务器配置信息，每个配置私有仅对创建者可见
    """
    # 服务器名称 - 用户内唯一
    server_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="MCP服务器名称"
    )

    # 传输类型
    transport: Mapped[str] = mapped_column(
        String(20),
        default="http",
        nullable=False,
        comment="传输类型"
    )

    # MCP地址
    url: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="MCP服务器地址"
    )

    # API密钥
    api_key: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="API密钥"
    )

    # 自定义请求头
    extra_headers: Mapped[str] = mapped_column(
        Text,
        default="{}",
        nullable=False,
        comment="自定义请求头(JSON格式)"
    )

    # 是否激活
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        comment="是否激活"
    )

    # 用户ID - 外键关联
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True,
        comment="所属用户ID"
    )

    # 关联用户
    user: Mapped["User"] = relationship(
        "User",
        back_populates="mcp_configs"
    )

    def __repr__(self) -> str:
        """
        返回MCP配置的字符串表示
        """
        return f"<MCPConfig(id={self.id}, server_name='{self.server_name}', user_id={self.user_id})>"
