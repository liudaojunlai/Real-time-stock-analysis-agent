from __future__ import annotations
import time
from typing import Any, Optional
from cachetools import TTLCache
from config.settings import get_settings


class CacheManager:
    def __init__(self):
        settings = get_settings()
        self._realtime_cache = TTLCache(maxsize=1024, ttl=settings.cache_ttl_realtime)
        self._fundamental_cache = TTLCache(maxsize=256, ttl=settings.cache_ttl_fundamental)
        self._general_cache = TTLCache(maxsize=512, ttl=300)

    def get(self, key: str, cache_type: str = "realtime") -> Optional[Any]:
        cache = self._get_cache(cache_type)
        return cache.get(key)

    def set(self, key: str, value: Any, cache_type: str = "realtime"):
        cache = self._get_cache(cache_type)
        cache[key] = value

    def _get_cache(self, cache_type: str) -> TTLCache:
        if cache_type == "fundamental":
            return self._fundamental_cache
        elif cache_type == "general":
            return self._general_cache
        return self._realtime_cache

    def clear(self):
        self._realtime_cache.clear()
        self._fundamental_cache.clear()
        self._general_cache.clear()


cache_manager = CacheManager()
