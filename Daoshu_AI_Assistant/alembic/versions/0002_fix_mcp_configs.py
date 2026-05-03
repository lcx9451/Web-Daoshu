"""修正 mcp_configs 表结构，对齐 ORM 模型

Revision ID: 0002
Revises: 0001
Create Date: 2026-05-01
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '0002'
down_revision: Union[str, None] = '0001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 删除旧列（无数据可以直接删，开发环境）
    op.drop_column('mcp_configs', 'config')
    op.drop_column('mcp_configs', 'description')
    op.drop_column('mcp_configs', 'name')

    # 添加新列
    op.add_column('mcp_configs', sa.Column('server_name', sa.String(100), nullable=False, comment='MCP服务器名称'))
    op.add_column('mcp_configs', sa.Column('transport', sa.String(20), nullable=False, server_default='http', comment='传输类型'))
    op.add_column('mcp_configs', sa.Column('url', sa.Text(), nullable=False, comment='MCP服务器地址'))
    op.add_column('mcp_configs', sa.Column('api_key', sa.Text(), nullable=False, comment='API密钥'))
    op.add_column('mcp_configs', sa.Column('extra_headers', sa.Text(), nullable=False, server_default='{}', comment='自定义请求头(JSON格式)'))


def downgrade() -> None:
    op.drop_column('mcp_configs', 'extra_headers')
    op.drop_column('mcp_configs', 'api_key')
    op.drop_column('mcp_configs', 'url')
    op.drop_column('mcp_configs', 'transport')
    op.drop_column('mcp_configs', 'server_name')

    op.add_column('mcp_configs', sa.Column('name', sa.String(255), nullable=False, comment='配置名称'))
    op.add_column('mcp_configs', sa.Column('description', sa.Text(), nullable=True, comment='配置描述'))
    op.add_column('mcp_configs', sa.Column('config', sa.Text(), nullable=True, comment='配置JSON数据'))
