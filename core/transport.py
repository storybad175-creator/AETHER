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
                }
            )
        return self._session

    async def close(self):
        if self._session and not self._session.closed:
            await self._session.close()

    async def post(self, url: str, data: bytes, retry_count: int = 4) -> bytes:
        """
        Performs a POST request with retry logic and exponential backoff.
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
                    logger.warning(f"JWT retrieval failed: {e}. Proceeding without auth.")

                async with self.session.post(url, data=data, headers=headers, timeout=12) as resp:
                    if resp.status == 200:
                        return await resp.read()

                    if resp.status == 401:
                        logger.warning("401 Unauthorized. Forcing JWT refresh...")
                        jwt_manager.force_refresh()
                        if attempt < retry_count:
                            continue
                        raise FFError(ErrorCode.AUTH_FAILED, "Authentication failed after refresh.")

                    if resp.status == 404:
                        raise FFError(
                            ErrorCode.PLAYER_NOT_FOUND,
                            "Player not found. They might exist in another region. Try: SG, IND, BR, or ID."
                        )

                    if resp.status == 429:
                        retry_after = int(resp.headers.get("Retry-After", 10))
                        logger.warning(f"Rate limited (429). Retry after {retry_after}s.")
                        if attempt < retry_count:
                            await asyncio.sleep(retry_after)
                            continue
                        raise FFError(
                            ErrorCode.RATE_LIMITED,
                            "Garena API rate limit reached.",
                            retryable=True,
                            extra={"retry_after": retry_after}
                        )

                    if resp.status >= 500:
                        logger.error(f"Garena error {resp.status}. Attempt {attempt}/{retry_count}")
                        if attempt < retry_count:
                            await self._backoff(attempt)
                            continue
                        raise FFError(ErrorCode.SERVICE_UNAVAILABLE, "Garena services are currently unavailable.")

                    raise FFError(ErrorCode.SERVICE_UNAVAILABLE, f"Unexpected Garena response: {resp.status}")

            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                logger.warning(f"Network error on attempt {attempt}: {e}")
                if attempt < retry_count:
                    await self._backoff(attempt)
                    continue
                raise FFError(ErrorCode.TIMEOUT, "Request to Garena timed out.")

    async def _backoff(self, attempt: int):
        """Exponential backoff: 1s, 3s, 7s."""
        wait = (2 ** attempt) - 1
        await asyncio.sleep(wait)

# Singleton instance
transport = AsyncTransport()
