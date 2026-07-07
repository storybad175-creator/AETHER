import pytest
import time
from core.cache import TTLCache

@pytest.mark.asyncio
async def test_cache_hit_miss():
    cache = TTLCache()
    uid, reg = "123", "IND"

    assert cache.get(uid, reg) is None

    cache.set(uid, reg, {"data": "test"})
    assert cache.get(uid, reg) == {"data": "test"}

@pytest.mark.asyncio
async def test_cache_expiry():
    cache = TTLCache()
    uid, reg = "123", "IND"

    with patch("config.settings.settings.CACHE_TTL_SECONDS", 0.1):
        cache.set(uid, reg, {"data": "test"})
        import asyncio
        await asyncio.sleep(0.2)
        assert cache.get(uid, reg) is None

@pytest.mark.asyncio
async def test_cache_eviction():
    cache = TTLCache()
    from config.settings import settings

    # Fill cache to max
    max_entries = 5
    with patch("config.settings.settings.CACHE_MAX_ENTRIES", max_entries):
        for i in range(max_entries + 1):
            cache.set(f"uid_{i}", "IND", {"val": i})

        # One should have been evicted (we evict 50, but here only 1 extra)
        # Actually our _evict deletes min(50, len)
        assert len(cache._store) <= max_entries

from unittest.mock import patch
