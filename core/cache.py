import time
import asyncio
import logging
from typing import Optional, Any, Dict, Tuple
from config.settings import settings

logger = logging.getLogger(__name__)

class TTLCache:
    """
    In-memory TTL cache with LRU eviction and per-key concurrency locks.
    Prevents cache stampedes and ensures thread-safe access.
    """
    def __init__(self):
        self._store: Dict[Tuple[str, str], Tuple[Any, float]] = {}
        self._locks: Dict[Tuple[str, str], asyncio.Lock] = {}
        self._master_lock = asyncio.Lock()

    def _get_key(self, uid: str, region: str) -> Tuple[str, str]:
        return (str(uid), region.upper())

    async def get_lock(self, uid: str, region: str) -> asyncio.Lock:
        """Returns an asyncio.Lock for a specific UID/Region key."""
        key = self._get_key(uid, region)
        async with self._master_lock:
            if key not in self._locks:
                self._locks[key] = asyncio.Lock()
            return self._locks[key]

    def get(self, uid: str, region: str) -> Optional[Any]:
        """Retrieves a value from the cache if not expired."""
        key = self._get_key(uid, region)
        if key in self._store:
            data, expires_at = self._store[key]
            if time.time() < expires_at:
                return data
            else:
                # Expired - remove it
                del self._store[key]
                logger.debug(f"Cache expired for {key}")
        return None

    def set(self, uid: str, region: str, data: Any):
        """Stores a value in the cache with the configured TTL."""
        key = self._get_key(uid, region)

        # Eviction policy: if limit reached, remove 50 oldest entries
        if len(self._store) >= settings.CACHE_MAX_ENTRIES:
            self._evict()

        expires_at = time.time() + settings.CACHE_TTL_SECONDS
        self._store[key] = (data, expires_at)
        logger.debug(f"Cache set for {key} (Expires in {settings.CACHE_TTL_SECONDS}s)")

    def _evict(self):
        """Evicts the 50 oldest entries based on insertion/expiry time."""
        logger.info(f"Cache capacity ({settings.CACHE_MAX_ENTRIES}) reached. Evicting 50 oldest entries...")
        # Sort by expires_at (effectively LRU for insertion if TTL is constant)
        sorted_keys = sorted(self._store.keys(), key=lambda k: self._store[k][1])
        for i in range(min(50, len(sorted_keys))):
            evict_key = sorted_keys[i]
            del self._store[evict_key]
            # Also clean up the lock if it exists and is not currently held
            if evict_key in self._locks and not self._locks[evict_key].locked():
                del self._locks[evict_key]

    def clear(self):
        """Full cache reset."""
        self._store.clear()
        self._locks.clear()

# Singleton instance
cache = TTLCache()
