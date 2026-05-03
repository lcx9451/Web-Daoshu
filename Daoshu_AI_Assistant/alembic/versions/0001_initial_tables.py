"""
初始迁移文件
创建核心数据库表: users, knowledge_bases, documents, mcp_configs
对话管理由 LangChain 自动处理
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.sql import func

# 版本标识
revision: str = '0001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """升级：创建核心表"""
    
    # 1. 创建 users 表
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False, primary_key=True, comment='主键 ID'),
        sa.Column('email', sa.String(length=255), nullable=False, comment='用户邮箱'),
        sa.Column('username', sa.String(length=100), nullable=False, comment='用户名'),
        sa.Column('hashed_password', sa.String(length=255), nullable=False, comment='密码哈希'),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True, comment='是否激活'),
        sa.Column('is_superuser', sa.Boolean(), nullable=False, default=False, comment='是否超级管理员'),
        sa.Column('last_login', sa.DateTime(timezone=True), nullable=True, comment='最后登录时间'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=func.now(), comment='创建时间'),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now(), comment='更新时间'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email'),
        sa.UniqueConstraint('username'),
        sa.Index('ix_users_created_at', 'created_at'),
        sa.Index('ix_users_email', 'email'),
        sa.Index('ix_users_id', 'id'),
        sa.Index('ix_users_is_active', 'is_active'),
        sa.Index('ix_users_updated_at', 'updated_at'),
        sa.Index('ix_users_username', 'username'),
        comment='用户表'
    )

    # 2. 创建 knowledge_bases 表
    op.create_table(
        'knowledge_bases',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False, primary_key=True, comment='主键 ID'),
        sa.Column('name', sa.String(length=200), nullable=False, comment='知识库名称'),
        sa.Column('description', sa.Text(), nullable=True, comment='知识库描述'),
        sa.Column('is_public', sa.Boolean(), nullable=False, default=False, comment='是否公开'),
        sa.Column('user_id', sa.Integer(), nullable=False, comment='所属用户ID'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=func.now(), comment='创建时间'),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now(), comment='更新时间'),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name='fk_knowledge_base_user'),
        sa.Index('ix_knowledge_bases_created_at', 'created_at'),
        sa.Index('ix_knowledge_bases_id', 'id'),
        sa.Index('ix_knowledge_bases_updated_at', 'updated_at'),
        sa.Index('ix_knowledge_bases_user_id', 'user_id'),
        comment='知识库表'
    )

    # 3. 创建 documents 表
    op.create_table(
        'documents',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False, primary_key=True, comment='主键 ID'),
        sa.Column('filename', sa.String(length=500), nullable=False, comment='原始文件名'),
        sa.Column('original_filename', sa.String(length=500), nullable=True, comment='原始上传文件名'),
        sa.Column('oss_key', sa.String(length=1000), nullable=False, comment='OSS对象键'),
        sa.Column('file_url', sa.Text(), nullable=False, comment='文件访问URL'),
        sa.Column('file_size', sa.Integer(), nullable=False, default=0, comment='文件大小(字节)'),
        sa.Column('file_type', sa.String(length=100), nullable=False, default='unknown', comment='文件类型/扩展名'),
        sa.Column('mime_type', sa.String(length=200), nullable=True, comment='MIME类型'),
        sa.Column('etag', sa.String(length=100), nullable=True, comment='文件ETag'),
        sa.Column('last_modified', sa.DateTime(timezone=True), nullable=True, comment='文件最后修改时间'),
        sa.Column('is_processed', sa.Boolean(), nullable=False, default=False, comment='是否已处理完成'),
        sa.Column('processing_status', sa.String(length=50), nullable=False, default='pending', comment='处理状态: pending, processing, completed, failed'),
        sa.Column('processing_error', sa.Text(), nullable=True, comment='处理错误信息'),
        sa.Column('split_strategy', sa.String(length=50), nullable=False, default='recursive', comment='分割策略: fixed_size, paragraph, sentence, recursive, semantic'),
        sa.Column('chunk_size', sa.Integer(), nullable=False, default=1000, comment='分块大小(字符)'),
        sa.Column('chunk_overlap', sa.Integer(), nullable=False, default=200, comment='分块重叠大小(字符)'),
        sa.Column('chunk_count', sa.Integer(), nullable=False, default=0, comment='分块数量'),
        sa.Column('knowledge_base_id', sa.Integer(), nullable=True, comment='所属知识库ID'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=func.now(), comment='创建时间'),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now(), comment='更新时间'),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['knowledge_base_id'], ['knowledge_bases.id'], name='fk_document_knowledge_base'),
        sa.Index('idx_document_created', 'created_at'),
        sa.Index('idx_document_kb_id', 'knowledge_base_id'),
        sa.Index('idx_document_status', 'processing_status'),
        sa.Index('ix_documents_created_at', 'created_at'),
        sa.Index('ix_documents_id', 'id'),
        sa.Index('ix_documents_updated_at', 'updated_at'),
        comment='文档表'
    )

    # 4. 创建 mcp_configs 表
    op.create_table(
        'mcp_configs',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False, primary_key=True, comment='主键 ID'),
        sa.Column('name', sa.String(length=255), nullable=False, comment='配置名称'),
        sa.Column('description', sa.Text(), nullable=True, comment='配置描述'),
        sa.Column('config', sa.Text(), nullable=True, comment='配置JSON数据'),
        sa.Column('user_id', sa.Integer(), nullable=False, comment='用户ID'),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True, comment='是否激活'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=func.now(), comment='创建时间'),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now(), comment='更新时间'),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name='fk_mcp_config_user'),
        sa.Index('ix_mcp_configs_created_at', 'created_at'),
        sa.Index('ix_mcp_configs_id', 'id'),
        sa.Index('ix_mcp_configs_updated_at', 'updated_at'),
        sa.Index('ix_mcp_configs_user_id', 'user_id'),
        comment='MCP配置表'
    )


def downgrade() -> None:
    """降级：删除所有表（注意顺序，先删有外键的）"""
    
    op.drop_table('mcp_configs')
    op.drop_table('documents')
    op.drop_table('knowledge_bases')
    op.drop_table('users')
