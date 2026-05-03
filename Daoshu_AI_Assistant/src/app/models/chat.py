"""
对话模型模块
定义聊天会话(Chat)和消息(Message)的数据模型
"""
from sqlalchemy import String, Text, Boolean, Integer, ForeignKey, JSON
from sqlalchemy.orm import relationship, Mapped, mapped_column
from typing import List, Optional, TYPE_CHECKING
from app.db.base_class import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.knowledge import KnowledgeBase


class Chat(Base):
    """
    聊天会话模型
    存储用户的对话会话信息
    """
    __tablename__ = 'chats'

    # 会话标题（通常是第一条消息的摘要）
    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        default='新对话',
        comment='会话标题'
    )

    # 聊天模式
    mode: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default='fast',
        comment='聊天模式: fast, deep, expert'
    )

    # 使用的模型名称
    model_name: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment='使用的模型名称'
    )

    # 是否置顶
    is_pinned: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
        comment='是否置顶'
    )

    # 是否归档
    is_archived: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
        comment='是否归档'
    )

    # 消息数量统计
    message_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment='消息数量'
    )

    # Token 使用统计
    prompt_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment='提示词Token数量'
    )

    completion_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment='补全Token数量'
    )

    # 关联的用户
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey('users.id', name='fk_chat_user', ondelete='CASCADE'),
        nullable=False,
        index=True,
        comment='用户ID'
    )

    # 关联的知识库（可选）
    knowledge_base_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey('knowledge_bases.id', name='fk_chat_knowledge_base', ondelete='SET NULL'),
        nullable=True,
        comment='关联的知识库ID'
    )

    # 关系
    user: Mapped['User'] = relationship(
        'User',
        back_populates='chats',
        lazy='joined'
    )

    knowledge_base: Mapped[Optional['KnowledgeBase']] = relationship(
        'KnowledgeBase',
        back_populates='chats',
        lazy='select'
    )

    messages: Mapped[List['Message']] = relationship(
        'Message',
        back_populates='chat',
        cascade='all, delete-orphan',
        order_by='Message.created_at.asc()',
        lazy='select'
    )

    def __repr__(self) -> str:
        return f"<Chat(id={self.id}, title='{self.title}', mode='{self.mode}')>"


class Message(Base):
    """
    消息模型
    存储聊天会话中的单条消息
    """
    __tablename__ = 'messages'

    # 消息角色
    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
        comment='消息角色: user, assistant, system, tool'
    )

    # 消息内容
    content: Mapped[str] = mapped_column(
        Text(),
        nullable=False,
        comment='消息内容'
    )

    # 附件信息（JSON格式）
    attachments: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
        comment='附件信息'
    )

    # Token 使用量
    prompt_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment='提示词Token数量'
    )

    completion_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment='补全Token数量'
    )

    # 完成原因
    finish_reason: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment='完成原因'
    )

    # 推理步骤（用于deep模式）
    reasoning_steps: Mapped[Optional[list]] = mapped_column(
        JSON,
        nullable=True,
        comment='推理步骤'
    )

    # MCP 工具调用（用于expert模式）
    mcp_tool_calls: Mapped[Optional[list]] = mapped_column(
        JSON,
        nullable=True,
        comment='MCP工具调用记录'
    )

    # 引用来源（用于知识库聊天）
    citations: Mapped[Optional[list]] = mapped_column(
        JSON,
        nullable=True,
        comment='引用来源'
    )

    # 关联的聊天会话
    chat_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey('chats.id', name='fk_message_chat', ondelete='CASCADE'),
        nullable=False,
        index=True,
        comment='聊天会话ID'
    )

    # 关系
    chat: Mapped['Chat'] = relationship(
        'Chat',
        back_populates='messages',
        lazy='joined'
    )

    def __repr__(self) -> str:
        return f"<Message(id={self.id}, role='{self.role}', chat_id={self.chat_id})>"
