import pytest
import asyncio
from unittest.mock import patch
from core.cache import TTLCache

@pytest.mark.asyncio
async def test_cache_set_get():
    cache = TTLCache()
    cache.set("123", "IND", {"name": "Test"})

    assert cache.get("123", "IND") == {"name": "Test"}
    assert cache.get("456", "IND") is None

@pytest.mark.asyncio
async def test_cache_expiry():
    cache = TTLCache()
    # Use a small TTL
    with patch("config.settings.settings.CACHE_TTL_SECONDS", -1):
        cache.set("123", "IND", {"name": "Test"})
        # Should be expired immediately
        assert cache.get("123", "IND") is None

@pytest.mark.asyncio
async def test_cache_eviction():
    cache = TTLCache()
    # Set limit to 2
    with patch("config.settings.settings.CACHE_MAX_ENTRIES", 2):
        cache.set("1", "IND", "data1")
        cache.set("2", "IND", "data2")

        # Adding 3rd should trigger eviction of oldest 50 (or all if < 50)
        cache.set("3", "IND", "data3")

        assert cache.get("1", "IND") is None
        assert cache.get("2", "IND") is None
        assert cache.get("3", "IND") == "data3"

@pytest.mark.asyncio
async def test_cache_lock():
    cache = TTLCache()
    lock1 = await cache.get_lock("123", "IND")
    lock2 = await cache.get_lock("123", "IND")
    assert lock1 is lock2

    lock3 = await cache.get_lock("456", "IND")
    assert lock1 is not lock3
