"""
添加聊天会话和消息表
创建 chats 和 messages 表用于存储历史对话
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.sql import func

# 版本标识
revision: str = '0003'
down_revision: Union[str, None] = '0002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """升级：创建聊天会话和消息表"""
    
    # 1. 创建 chats 表
    op.create_table(
        'chats',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False, primary_key=True, comment='主键 ID'),
        sa.Column('title', sa.String(length=200), nullable=False, server_default='新对话', comment='会话标题'),
        sa.Column('mode', sa.String(length=20), nullable=False, server_default='fast', comment='聊天模式: fast, deep, expert'),
        sa.Column('model_name', sa.String(length=100), nullable=True, comment='使用的模型名称'),
        sa.Column('is_pinned', sa.Boolean(), nullable=False, server_default='false', comment='是否置顶'),
        sa.Column('is_archived', sa.Boolean(), nullable=False, server_default='false', comment='是否归档'),
        sa.Column('message_count', sa.Integer(), nullable=False, server_default='0', comment='消息数量'),
        sa.Column('prompt_tokens', sa.Integer(), nullable=False, server_default='0', comment='提示词Token数量'),
        sa.Column('completion_tokens', sa.Integer(), nullable=False, server_default='0', comment='补全Token数量'),
        sa.Column('user_id', sa.Integer(), nullable=False, comment='用户ID'),
        sa.Column('knowledge_base_id', sa.Integer(), nullable=True, comment='关联的知识库ID'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=func.now(), comment='创建时间'),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now(), comment='更新时间'),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name='fk_chat_user', ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['knowledge_base_id'], ['knowledge_bases.id'], name='fk_chat_knowledge_base', ondelete='SET NULL'),
        sa.Index('ix_chats_created_at', 'created_at'),
        sa.Index('ix_chats_id', 'id'),
        sa.Index('ix_chats_is_archived', 'is_archived'),
        sa.Index('ix_chats_is_pinned', 'is_pinned'),
        sa.Index('ix_chats_updated_at', 'updated_at'),
        sa.Index('ix_chats_user_id', 'user_id'),
        comment='聊天会话表'
    )

    # 2. 创建 messages 表
    op.create_table(
        'messages',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False, primary_key=True, comment='主键 ID'),
        sa.Column('role', sa.String(length=20), nullable=False, comment='消息角色: user, assistant, system, tool'),
        sa.Column('content', sa.Text(), nullable=False, comment='消息内容'),
        sa.Column('attachments', sa.JSON(), nullable=True, comment='附件信息'),
        sa.Column('prompt_tokens', sa.Integer(), nullable=False, server_default='0', comment='提示词Token数量'),
        sa.Column('completion_tokens', sa.Integer(), nullable=False, server_default='0', comment='补全Token数量'),
        sa.Column('finish_reason', sa.String(length=50), nullable=True, comment='完成原因'),
        sa.Column('reasoning_steps', sa.JSON(), nullable=True, comment='推理步骤'),
        sa.Column('mcp_tool_calls', sa.JSON(), nullable=True, comment='MCP工具调用记录'),
        sa.Column('citations', sa.JSON(), nullable=True, comment='引用来源'),
        sa.Column('chat_id', sa.Integer(), nullable=False, comment='聊天会话ID'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=func.now(), comment='创建时间'),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now(), comment='更新时间'),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['chat_id'], ['chats.id'], name='fk_message_chat', ondelete='CASCADE'),
        sa.Index('ix_messages_chat_id', 'chat_id'),
        sa.Index('ix_messages_created_at', 'created_at'),
        sa.Index('ix_messages_id', 'id'),
        sa.Index('ix_messages_role', 'role'),
        sa.Index('ix_messages_updated_at', 'updated_at'),
        comment='消息表'
    )


def downgrade() -> None:
    """降级：删除聊天会话和消息表（注意顺序）"""
    
    op.drop_table('messages')
    op.drop_table('chats')
