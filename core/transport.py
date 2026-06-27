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
    retries, and Garena JWT authentication.
    """
    def __init__(self):
        self._session: Optional[aiohttp.ClientSession] = None

    @property
    def session(self) -> aiohttp.ClientSession:
        """Lazily initializes the shared aiohttp session."""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=30),
                headers={
                    "User-Agent": "FreeFire/1.103.1 (Android 13; Pixel 7)",
                    "X-Unity-Version": "2022.3.12f1",
                    "Accept": "application/x-protobuf"
                }
            )
        return self._session

    async def close(self):
        """Gracefully closes the underlying session."""
        if self._session and not self._session.closed:
            await self._session.close()
            logger.debug("Transport session closed.")

    async def post(self, url: str, data: bytes, retry_count: int = 4) -> bytes:
        """
        Performs a POST request with exponential backoff and authentication.
        """
        for attempt in range(1, retry_count + 1):
            try:
                headers = {
                    "Content-Type": "application/x-protobuf",
                    "X-Garena-OB": settings.OB_VERSION
                }

                # Attempt to get JWT token
                try:
                    token = await jwt_manager.get_token()
                    if token:
                        headers["Authorization"] = f"Bearer {token}"
                except Exception as e:
                    logger.warning(f"Transport: Token retrieval failed: {e}. Attempting without auth.")

                async with self.session.post(url, data=data, headers=headers, timeout=12) as resp:
                    if resp.status == 200:
                        return await resp.read()

                    if resp.status == 401:
                        logger.warning(f"Transport: 401 Unauthorized on {url}. Refreshing token...")
                        jwt_manager.force_refresh()
                        if attempt < retry_count:
                            continue
                        raise FFError(ErrorCode.AUTH_FAILED, "Authentication failed after maximum retries.")

                    if resp.status == 404:
                        # Player not found often means they are in another region
                        msg = "Player UID not found in this region. Player may exist in SG, IND, BR, or ID."
                        raise FFError(ErrorCode.PLAYER_NOT_FOUND, msg)

                    if resp.status == 429:
                        retry_after = int(resp.headers.get("Retry-After", 10))
                        logger.warning(f"Transport: 429 Rate Limited. Waiting {retry_after}s...")
                        if attempt < retry_count:
                            await asyncio.sleep(retry_after)
                            continue
                        raise FFError(ErrorCode.RATE_LIMITED, "Garena API rate limit reached.", extra={"retry_after": retry_after})

                    if resp.status >= 500:
                        logger.error(f"Transport: Garena server error {resp.status}. Attempt {attempt}/{retry_count}")
                        if attempt < retry_count:
                            await self._backoff(attempt)
                            continue
                        raise FFError(ErrorCode.SERVICE_UNAVAILABLE, "Garena services are currently unavailable (5xx).")

                    # Handle unexpected status codes
                    body = await resp.text()
                    logger.error(f"Transport: Unexpected status {resp.status}: {body}")
                    raise FFError(ErrorCode.SERVICE_UNAVAILABLE, f"Unexpected Garena response: {resp.status}")

            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                logger.warning(f"Transport: Network error on attempt {attempt}: {type(e).__name__}: {e}")
                if attempt < retry_count:
                    await self._backoff(attempt)
                    continue
                raise FFError(ErrorCode.TIMEOUT, "Connection to Garena timed out.")

    async def _backoff(self, attempt: int):
        """Exponential backoff: 1s, 3s, 7s..."""
        wait = (2 ** attempt) - 1
        await asyncio.sleep(wait)

# Global singleton
transport = AsyncTransport()
