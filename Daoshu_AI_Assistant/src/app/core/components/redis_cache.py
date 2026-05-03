"""
LangChain 官方 Redis 缓存组件 - 用于 LLM 响应缓存
遵循 langchain_core 标准缓存接口
"""
from typing import Optional

import redis
from langchain_community.cache import RedisCache
from langchain_core.caches import BaseCache
from redis.asyncio import Redis as AsyncRedis

from app.config import settings
from app.utils import get_logger

logger = get_logger(__name__)

# 全局单例
_redis_cache: Optional[BaseCache] = None
_redis_client: Optional[AsyncRedis] = None
_redis_sync_client: Optional[redis.Redis] = None


def get_redis_connection_params(db: int = 1) -> dict:
    """
    健壮的 Redis 连接参数构造（替代脆弱的正则替换）
    支持无密码、有密码、指定库
    """
    return {
        "url": settings.REDIS_URL,
        "db": db,
        "decode_responses": True
    }


async def init_redis_cache() -> BaseCache:
    """
    初始化 LangChain 标准 Redis 缓存（单例）
    """
    global _redis_cache, _redis_client, _redis_sync_client

    if _redis_cache is not None:
        return _redis_cache

    try:
        # 1. 创建同步 Redis 客户端（用于 LangChain 缓存）
        _redis_sync_client = redis.from_url(
            settings.REDIS_URL,
            db=1,
            decode_responses=True
        )
        # 测试连接
        _redis_sync_client.ping()

        # 2. 创建异步 Redis 客户端（用于其他异步操作）
        _redis_client = AsyncRedis.from_url(
            **get_redis_connection_params(db=1)
        )
        await _redis_client.ping()

        # 3. 创建 LangChain 标准缓存（使用同步客户端）
        _redis_cache = RedisCache(
            redis_=_redis_sync_client,
            ttl=3600  # 缓存过期时间 1 小时
        )

        logger.info("✅ LangChain Redis 缓存初始化完成")
        return _redis_cache

    except Exception as e:
        logger.error(f"❌ Redis 缓存初始化失败: {str(e)}")
        raise


async def close_redis():
    """安全关闭 Redis 连接"""
    global _redis_cache, _redis_client, _redis_sync_client
    try:
        # 关闭异步客户端
        if _redis_client:
            await _redis_client.close()
            await _redis_client.connection_pool.disconnect()

        # 关闭同步客户端
        if _redis_sync_client:
            _redis_sync_client.close()

        _redis_cache = None
        _redis_client = None
        _redis_sync_client = None
        logger.info("✅ Redis 连接已关闭")
    except Exception as e:
        logger.error(f"❌ 关闭 Redis 失败: {str(e)}")


# 对外导出
async def get_redis_cache() -> BaseCache:
    """获取缓存实例（懒加载）"""
    return await init_redis_cache()
