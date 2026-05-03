"""
PostgreSQL存储组件 - 用于持久化检查点和存储
基于 langgraph 的 PostgreSQL 异步实现
"""
from typing import Optional

import psycopg
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.store.postgres.aio import AsyncPostgresStore

from app.config import settings
from app.utils import get_logger

logger = get_logger(__name__)

# 全局单例
_postgres_checkpointer: Optional[AsyncPostgresSaver] = None
_postgres_store: Optional[AsyncPostgresStore] = None
_postgres_conn: Optional[psycopg.AsyncConnection] = None


def get_postgres_connection_string() -> str:
    db_url = settings.DATABASE_URL
    if db_url.startswith("postgresql+asyncpg://"):
        db_url = db_url.replace("postgresql+asyncpg://", "postgresql://")
    return db_url


async def init_postgres_checkpointer() -> AsyncPostgresSaver:
    global _postgres_checkpointer, _postgres_conn

    if _postgres_checkpointer is not None:
        return _postgres_checkpointer

    try:
        connection_string = get_postgres_connection_string()
        logger.info("初始化PostgreSQL检查点存储")

        _postgres_conn = await psycopg.AsyncConnection.connect(connection_string)
        await _postgres_conn.set_autocommit(True)

        _postgres_checkpointer = AsyncPostgresSaver(_postgres_conn)
        await _postgres_checkpointer.setup()

        logger.info("PostgreSQL检查点存储初始化完成")
        return _postgres_checkpointer

    except Exception as e:
        logger.error(f"PostgreSQL检查点存储初始化失败: {e}")
        raise


async def init_postgres_store() -> AsyncPostgresStore:
    global _postgres_store, _postgres_conn

    if _postgres_store is not None:
        return _postgres_store

    try:
        connection_string = get_postgres_connection_string()
        logger.info("初始化PostgreSQL存储")

        if _postgres_conn is None:
            _postgres_conn = await psycopg.AsyncConnection.connect(connection_string)
            await _postgres_conn.set_autocommit(True)

        _postgres_store = AsyncPostgresStore(_postgres_conn)
        await _postgres_store.setup()

        logger.info("PostgreSQL存储初始化完成")
        return _postgres_store

    except Exception as e:
        logger.error(f"PostgreSQL存储初始化失败: {e}")
        raise


async def close_postgres():
    global _postgres_checkpointer, _postgres_store, _postgres_conn

    try:
        if _postgres_checkpointer:
            await _postgres_checkpointer.close()
            _postgres_checkpointer = None
        if _postgres_store:
            await _postgres_store.close()
            _postgres_store = None
        if _postgres_conn:
            await _postgres_conn.close()
            _postgres_conn = None
        logger.info("PostgreSQL连接已关闭")
    except Exception as e:
        logger.error(f"关闭PostgreSQL连接失败: {e}")
        raise


async def get_postgres_checkpointer() -> AsyncPostgresSaver:
    return await init_postgres_checkpointer()


async def get_postgres_store() -> AsyncPostgresStore:
    return await init_postgres_store()