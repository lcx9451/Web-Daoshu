"""
Alembic 环境配置模块
===================

用于管理数据库迁移的运行时环境，支持在线/离线迁移模式。
"""
from logging.config import fileConfig

from sqlalchemy import create_engine
from sqlalchemy.engine import Connection

from alembic import context

from app.db.base_class import Base
from app.models.user import User
from app.models.mcp import MCPConfig
from app.models.knowledge import KnowledgeBase, Document
from app.models.chat import Chat, Message
from app.config.config import settings

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

sync_database_url = settings.DATABASE_URL.replace(
    "postgresql+asyncpg://", "postgresql+psycopg://"
)

config.set_main_option("sqlalchemy.url", sync_database_url)


def run_migrations_offline() -> None:
    """执行离线模式迁移（生成 SQL 脚本，不连接数据库）"""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """执行在线迁移的核心逻辑"""
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """执行在线模式迁移（直接连接数据库）"""
    engine = create_engine(sync_database_url)
    with engine.connect() as connection:
        do_run_migrations(connection)
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
