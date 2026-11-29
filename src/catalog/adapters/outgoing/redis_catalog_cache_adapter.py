"""Adaptador Redis para caché de catálogo (hexagonal, mejorado sobre legacy)."""

import json
import logging
from typing import Any

import redis
from redis.exceptions import RedisError

from src.catalog.domain.ports.out.cache.i_catalog_cache import ICatalogCache
from src.shared.config import CACHE_TTL, REDIS_URL

logger = logging.getLogger(__name__)

KEY_PREFIX = "cine:catalog:v1"


class RedisCatalogCacheAdapter(ICatalogCache):
    """Caché Redis con claves granulares, TTL configurable y fail-safe."""

    def __init__(self, redis_url: str | None = None, default_ttl: int = CACHE_TTL):
        self._default_ttl = default_ttl
        self._client = None
        self._enabled = bool(redis_url or REDIS_URL)
        if self._enabled:
            try:
                self._client = redis.from_url(
                    redis_url or REDIS_URL,
                    decode_responses=True,
                    socket_connect_timeout=2,
                    socket_timeout=2,
                )
                self._client.ping()
            except Exception as e:
                logger.warning(
                    "Redis no disponible, caché de catálogo deshabilitado: %s",
                    e,
                    exc_info=True,
                )
                self._client = None
                self._enabled = False

    def _serialize(self, data: Any) -> str:
        return json.dumps(data, ensure_ascii=False)

    def _deserialize(self, text: str) -> Any:
        try:
            return json.loads(text)
        except ValueError:
            logger.warning("Valor de caché ilegible; se ignora", exc_info=True)
            return None

    def _get(self, key: str) -> Any | None:
        if not self._enabled or not self._client:
            return None
        try:
            raw = self._client.get(key)
            if raw is None:
                return None
            return self._deserialize(raw)
        except RedisError as e:
            logger.warning("Redis GET error %s: %s", key, e)
            return None

    def _set(self, key: str, data: Any, ttl: int | None = None) -> None:
        if not self._enabled or not self._client:
            return
        try:
            payload = self._serialize(data)
            ttl = ttl if ttl is not None else self._default_ttl
            if ttl and ttl > 0:
                self._client.setex(key, ttl, payload)
            else:
                self._client.set(key, payload)
        except RedisError as e:
            logger.warning("Redis SET error %s: %s", key, e)

    def _delete_pattern(self, pattern: str) -> None:
        if not self._enabled or not self._client:
            return
        try:
            keys = list(self._client.scan_iter(match=pattern, count=100))
            if keys:
                self._client.delete(*keys)
        except RedisError as e:
            logger.warning("Redis DELETE pattern error %s: %s", pattern, e)

    def get_movies_list(
        self, limit: int, offset: int, sort: str, dir: str
    ) -> Any | None:
        return self._get(f"{KEY_PREFIX}:movies:list:{limit}:{offset}:{sort}:{dir}")

    def set_movies_list(
        self,
        limit: int,
        offset: int,
        sort: str,
        dir: str,
        data: Any,
        ttl: int | None = None,
    ) -> None:
        self._set(f"{KEY_PREFIX}:movies:list:{limit}:{offset}:{sort}:{dir}", data, ttl)

    def get_movies_recent(self, limit: int) -> Any | None:
        return self._get(f"{KEY_PREFIX}:movies:recent:{limit}")

    def set_movies_recent(self, limit: int, data: Any, ttl: int | None = None) -> None:
        self._set(f"{KEY_PREFIX}:movies:recent:{limit}", data, ttl)

    def get_movies_by_genre(self) -> Any | None:
        return self._get(f"{KEY_PREFIX}:movies:by-genre")

    def set_movies_by_genre(self, data: Any, ttl: int | None = None) -> None:
        self._set(f"{KEY_PREFIX}:movies:by-genre", data, ttl)

    def get_series_by_genre(self) -> Any | None:
        return self._get(f"{KEY_PREFIX}:series:by-genre")

    def set_series_by_genre(self, data: Any, ttl: int | None = None) -> None:
        self._set(f"{KEY_PREFIX}:series:by-genre", data, ttl)

    def invalidate_all(self) -> None:
        self._delete_pattern(f"{KEY_PREFIX}:*")
