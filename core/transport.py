import asyncio
import aiohttp
import logging
import time
from typing import Optional, Dict, Any
from config.settings import settings
from core.auth import jwt_manager
from api.errors import FFError, ErrorCode

logger = logging.getLogger(__name__)

class AsyncTransport:
    """
    Handles asynchronous HTTP requests with exponential backoff,
    retries, and JWT authentication.
    """
    def __init__(self):
        self._session: Optional[aiohttp.ClientSession] = None

    @property
    def session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                headers={
                    "User-Agent": f"FreeFire/{settings.OB_VERSION} (Android 13; Pixel 7)",
                    "X-Unity-Version": "2022.3.12f1",
                    "Accept": "application/x-protobuf"
                },
                timeout=aiohttp.ClientTimeout(total=30)
            )
        return self._session

    async def close(self):
        if self._session and not self._session.closed:
            await self._session.close()

    async def post(self, url: str, data: bytes, retry_count: int = 4) -> bytes:
        """
        Performs a POST request with a robust 4-attempt retry policy.
        """
        for attempt in range(1, retry_count + 1):
            try:
                headers = {
                    "Content-Type": "application/x-protobuf",
                    "X-Garena-OB": settings.OB_VERSION
                }

                try:
                    token = await jwt_manager.get_token()
                    if token:
                        headers["Authorization"] = f"Bearer {token}"
                except Exception as e:
                    logger.warning(f"JWT retrieval failed on attempt {attempt}: {e}")

                async with self.session.post(url, data=data, headers=headers, timeout=12) as resp:
                    if resp.status == 200:
                        return await resp.read()

                    if resp.status == 401:
                        logger.warning(f"401 Unauthorized (Attempt {attempt}). Refreshing JWT...")
                        jwt_manager.force_refresh()
                        if attempt < retry_count:
                            continue
                        raise FFError(ErrorCode.AUTH_FAILED, "Authentication failed after multiple attempts.", retryable=True)

                    if resp.status == 404:
                        # 404 is usually immediate - UID doesn't exist
                        raise FFError(
                            ErrorCode.PLAYER_NOT_FOUND,
                            "Player UID not found. The player might exist in other regions (e.g., SG, IND, BR, ID)."
                        )

                    if resp.status == 429:
                        retry_after = int(resp.headers.get("Retry-After", 10))
                        logger.warning(f"Rate limited (429). Retry-After: {retry_after}s. Attempt {attempt}/{retry_count}")
                        if attempt < retry_count:
                            await asyncio.sleep(retry_after)
                            continue
                        raise FFError(ErrorCode.RATE_LIMITED, "Exceeded API rate limits.", retryable=True, extra={"retry_after": retry_after})

                    if resp.status >= 500:
                        logger.error(f"Garena server error ({resp.status}). Attempt {attempt}/{retry_count}")
                        if attempt < retry_count:
                            await self._backoff(attempt)
                            continue
                        raise FFError(ErrorCode.SERVICE_UNAVAILABLE, f"Garena services unavailable (Status {resp.status}).")

                    # Other status codes
                    body = await resp.text()
                    logger.error(f"Unexpected response {resp.status}: {body[:200]}")
                    raise FFError(ErrorCode.SERVICE_UNAVAILABLE, f"Unexpected Garena response code: {resp.status}")

            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                logger.warning(f"Network error on attempt {attempt}: {e}")
                if attempt < retry_count:
                    await self._backoff(attempt)
                    continue
                raise FFError(ErrorCode.TIMEOUT, "Connection to Garena timed out after 4 attempts.")

    async def _backoff(self, attempt: int):
        """Exponential backoff: 1, 3, 7 seconds for attempts 1, 2, 3."""
        wait = (2 ** attempt) - 1
        await asyncio.sleep(wait)

# Singleton instance
transport = AsyncTransport()
