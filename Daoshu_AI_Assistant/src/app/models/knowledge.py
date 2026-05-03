"""
知识库模型
定义知识库、文档、文档块等数据模型
企业级实现
"""
from sqlalchemy import String, Text, Boolean, Integer, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from sqlalchemy.types import DateTime
from app.db import Base
from typing import TYPE_CHECKING, List, Optional

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.chat import Chat


class KnowledgeBase(Base):
    """知识库模型"""

    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment="知识库名称"
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="知识库描述"
    )
    is_public: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="是否公开"
    )

    # 用户关联
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True,
        comment="所属用户ID"
    )

    # 关系
    user: Mapped["User"] = relationship(
        "User",
        back_populates="knowledge_bases"
    )
    documents: Mapped[List["Document"]] = relationship(
        "Document",
        back_populates="knowledge_base",
        cascade="all, delete-orphan",
        order_by="Document.created_at.desc()"
    )
    chats: Mapped[List["Chat"]] = relationship(
        "Chat",
        back_populates="knowledge_base",
        cascade="all, delete-orphan",
        lazy="select"
    )

    def __repr__(self) -> str:
        """返回知识库的字符串表示"""
        return f"<KnowledgeBase(id={self.id}, name='{self.name}', user_id={self.user_id})>"


class Document(Base):
    """文档模型 - 企业级实现"""

    # 基本信息
    filename: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        comment="原始文件名"
    )
    original_filename: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        comment="原始上传文件名"
    )

    # OSS存储信息
    oss_key: Mapped[str] = mapped_column(
        String(1000),
        nullable=False,
        comment="OSS对象键"
    )
    file_url: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="文件访问URL"
    )

    # 文件元数据
    file_size: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="文件大小(字节)"
    )
    file_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        default="unknown",
        comment="文件类型/扩展名"
    )
    mime_type: Mapped[Optional[str]] = mapped_column(
        String(200),
        nullable=True,
        comment="MIME类型"
    )
    etag: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="文件ETag"
    )
    last_modified: Mapped[Optional[DateTime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="文件最后修改时间"
    )

    # 文档处理状态
    is_processed: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        comment="是否已处理完成"
    )
    processing_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="pending",
        comment="处理状态: pending, processing, completed, failed"
    )
    processing_error: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="处理错误信息"
    )

    # 文本分割配置
    split_strategy: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="recursive",
        comment="分割策略: fixed_size, paragraph, sentence, recursive, semantic"
    )
    chunk_size: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1000,
        comment="分块大小(字符)"
    )
    chunk_overlap: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=200,
        comment="分块重叠大小(字符)"
    )
    chunk_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="分块数量"
    )

    # 知识库关联
    knowledge_base_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("knowledge_bases.id"),
        nullable=True,
        index=True,
        comment="所属知识库ID"
    )

    # 关系
    knowledge_base: Mapped[Optional["KnowledgeBase"]] = relationship(
        "KnowledgeBase",
        back_populates="documents"
    )

    # 索引
    __table_args__ = (
        Index('idx_document_kb_id', 'knowledge_base_id'),
        Index('idx_document_status', 'processing_status'),
        Index('idx_document_created', 'created_at'),
    )

    def __repr__(self) -> str:
        """返回文档的字符串表示"""
        return f"<Document(id={self.id}, filename='{self.filename}', status='{self.processing_status}')>"
