"""
Redis 数据库模块
==============

提供 Redis 异步连接管理和常用操作
"""
import redis.asyncio as aioredis
from redis.asyncio import Redis
from typing import Optional, Any
from contextlib import asynccontextmanager
from app.config import settings
from app.utils import get_logger

logger = get_logger(__name__)


# 全局 Redis 连接池
_redis_client: Optional[Redis] = None


def create_redis_client(url: str, pool_size: int = 50) -> Redis:
    """
    创建 Redis 客户端连接池
    
    Args:
        url: Redis 连接 URL
        pool_size: 连接池大小
    
    Returns:
        Redis 客户端实例
    """
    logger.info(f"🔌 创建 Redis 连接池，地址: {url}")
    
    return aioredis.from_url(
        url,
        max_connections=pool_size,
        encoding="utf-8",
        decode_responses=True,
        socket_connect_timeout=5.0,
        socket_timeout=5.0,
        retry_on_timeout=True,
        health_check_interval=30,
    )


async def get_redis() -> Redis:
    """
    获取 Redis 客户端实例
    
    Returns:
        Redis 客户端实例
    
    Raises:
        RuntimeError: 如果 Redis 未初始化
    """
    global _redis_client
    
    if _redis_client is None:
        _redis_client = create_redis_client(
            settings.REDIS_URL,
            settings.REDIS_POOL_SIZE
        )
    
    return _redis_client


async def close_redis() -> None:
    """
    关闭 Redis 连接池
    """
    global _redis_client
    
    if _redis_client is not None:
        logger.info("🔌 关闭 Redis 连接池")
        await _redis_client.close()
        _redis_client = None


async def redis_health_check() -> bool:
    """
    Redis 健康检查
    
    Returns:
        连接是否正常
    """
    try:
        redis_client = await get_redis()
        await redis_client.ping()
        logger.debug("✅ Redis 健康检查通过")
        return True
    except Exception as e:
        logger.error(f"❌ Redis 健康检查失败: {e}")
        return False


@asynccontextmanager
async def redis_session():
    """
    Redis 会话上下文管理器
    
    使用示例:
    ```python
    async with redis_session() as redis:
        await redis.set('key', 'value')
    ```
    """
    redis_client = await get_redis()
    try:
        yield redis_client
    finally:
        # 连接由连接池管理，不需要手动关闭
        pass


class RedisHelper:
    @staticmethod
    async def _get_client() -> Redis:
        return await get_redis()

    @staticmethod
    async def set_key(key: str, value: Any, expire: Optional[int] = None) -> bool:
        try:
            redis = await RedisHelper._get_client()
            await redis.set(key, value, ex=expire)
            logger.debug(f"✅ 设置 Redis 键: {key}")
            return True
        except Exception as e:
            logger.error(f"❌ 设置 Redis 键失败 {key}: {e}")
            return False

    @staticmethod
    async def get_key(key: str) -> Optional[Any]:
        try:
            redis = await RedisHelper._get_client()
            value = await redis.get(key)
            logger.debug(f"📖 获取 Redis 键: {key}")
            return value
        except Exception as e:
            logger.error(f"❌ 获取 Redis 键失败 {key}: {e}")
            return None

    @staticmethod
    async def delete_key(key: str) -> bool:
        try:
            redis = await RedisHelper._get_client()
            await redis.delete(key)
            logger.debug(f"🗑️ 删除 Redis 键: {key}")
            return True
        except Exception as e:
            logger.error(f"❌ 删除 Redis 键失败 {key}: {e}")
            return False

    @staticmethod
    async def exists_key(key: str) -> bool:
        try:
            redis = await RedisHelper._get_client()
            exists = await redis.exists(key)
            return exists > 0
        except Exception as e:
            logger.error(f"❌ 检查 Redis 键失败 {key}: {e}")
            return False

    @staticmethod
    async def expire_key(key: str, seconds: int) -> bool:
        try:
            redis = await RedisHelper._get_client()
            await redis.expire(key, seconds)
            return True
        except Exception as e:
            logger.error(f"❌ 设置过期时间失败 {key}: {e}")
            return False

    @staticmethod
    async def get_ttl(key: str) -> Optional[int]:
        try:
            redis = await RedisHelper._get_client()
            ttl = await redis.ttl(key)
            return ttl
        except Exception as e:
            logger.error(f"❌ 获取 TTL 失败 {key}: {e}")
            return None

    @staticmethod
    async def increment(key: str, amount: int = 1) -> Optional[int]:
        try:
            redis = await RedisHelper._get_client()
            result = await redis.incrby(key, amount)
            return result
        except Exception as e:
            logger.error(f"❌ 自增失败 {key}: {e}")
            return None

    @staticmethod
    async def set_hash(key: str, mapping: dict) -> bool:
        try:
            redis = await RedisHelper._get_client()
            await redis.hset(key, mapping=mapping)
            return True
        except Exception as e:
            logger.error(f"❌ 设置哈希表失败 {key}: {e}")
            return False

    @staticmethod
    async def get_hash(key: str) -> Optional[dict]:
        try:
            redis = await RedisHelper._get_client()
            result = await redis.hgetall(key)
            return result
        except Exception as e:
            logger.error(f"❌ 获取哈希表失败 {key}: {e}")
            return None

    @staticmethod
    async def push_list(key: str, *values: Any, left: bool = False) -> bool:
        try:
            redis = await RedisHelper._get_client()
            if left:
                await redis.lpush(key, *values)
            else:
                await redis.rpush(key, *values)
            return True
        except Exception as e:
            logger.error(f"❌ 列表添加失败 {key}: {e}")
            return False

    @staticmethod
    async def get_list(key: str, start: int = 0, end: int = -1) -> Optional[list]:
        try:
            redis = await RedisHelper._get_client()
            result = await redis.lrange(key, start, end)
            return result
        except Exception as e:
            logger.error(f"❌ 获取列表失败 {key}: {e}")
            return None


# 便捷导出
redis_helper = RedisHelper()
