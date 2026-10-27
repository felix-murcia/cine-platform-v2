"""Cliente Redis para caché y colas"""
import redis.asyncio as redis
from src.shared.config import REDIS_URL

_redis: redis.Redis = None


async def get_redis() -> redis.Redis:
    """Obtiene conexión Redis"""
    global _redis
    if _redis is None:
        _redis = await redis.from_url(
            REDIS_URL,
            decode_responses=True,
            encoding="utf-8"
        )
    return _redis