import pytest
import time
from unittest.mock import patch
from core.cache import TTLCache
from config.settings import settings

@pytest.mark.asyncio
async def test_cache_hit_miss():
    cache = TTLCache()
    cache.set("123", "IND", {"name": "test"})

    assert cache.get("123", "IND") == {"name": "test"}
    assert cache.get("456", "IND") is None

@pytest.mark.asyncio
async def test_cache_expiry():
    cache = TTLCache()

    # We must patch settings.CACHE_TTL_SECONDS directly or ensure it's not a mock that breaks logic
    with patch("config.settings.settings.CACHE_TTL_SECONDS", 1):
        now = time.time()
        with patch("time.time", return_value=now):
            cache.set("123", "IND", {"name": "test"})
            assert cache.get("123", "IND") is not None

        # Simulate time passing
        with patch("time.time", return_value=now + 2):
            assert cache.get("123", "IND") is None

@pytest.mark.asyncio
async def test_cache_eviction():
    cache = TTLCache()

    with patch("config.settings.settings.CACHE_MAX_ENTRIES", 10):
        for i in range(15):
            cache.set(str(i), "IND", {"i": i})

    # Logic: 11th triggers eviction of 50 (all 10). sets 11th. count=1.
    # 12th: count=1 < 10. sets 12th. count=2.
    # 15th: count=5.
    assert len(cache._store) == 5
