import time
import asyncio
import logging
from typing import Optional
from config.settings import settings
from api.errors import FFError, ErrorCode

logger = logging.getLogger(__name__)

class JWTManager:
    """
    Manages the Garena MajorLogin JWT authentication lifecycle.
    Includes auto-refresh and proactive expiry handling.
    """
    def __init__(self):
        self._token: Optional[str] = None
        self._expires_at: float = 0
        self._lock = asyncio.Lock()

    async def get_token(self) -> str:
        """
        Returns a valid JWT token.
        Refreshes if the token is missing, expired, or near expiry (60s window).
        """
        async with self._lock:
            # Proactive refresh: if token expires in less than 60 seconds
            if not self._token or time.time() > (self._expires_at - 60):
                await self.refresh()
            return self._token

    async def refresh(self):
        """
        Performs the MajorLogin request to obtain a new JWT.
        """
        # Local import to avoid circular dependency with transport.py
        from core.transport import transport

        logger.info("Refreshing Garena MajorLogin JWT...")

        url = "https://loginbp.ggblueshark.com/MajorLogin"
        payload = {
            "uid": settings.GARENA_GUEST_UID,
            "token": settings.GARENA_GUEST_TOKEN,
            "region": "SG" # Stable region for auth
        }

        try:
            # Use raw aiohttp session to avoid Bearer header recursion
            async with transport.session.post(url, json=payload, timeout=10) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    self._token = data.get("jwt")

                    # Garena tokens typically last 24h (86400s)
                    expires_in = data.get("expires_in", 86400)
                    self._expires_at = time.time() + float(expires_in)

                    logger.info(f"JWT refreshed. Expires at: {time.ctime(self._expires_at)}")
                    return

                # Handle failure
                body = await resp.text()
                logger.error(f"MajorLogin failed ({resp.status}): {body}")
                raise FFError(
                    ErrorCode.AUTH_FAILED,
                    "Garena authentication failed. Check guest credentials in .env"
                )

        except asyncio.TimeoutError:
            logger.error("MajorLogin request timed out.")
            raise FFError(ErrorCode.AUTH_FAILED, "Authentication timed out.")
        except Exception as e:
            if isinstance(e, FFError):
                raise
            logger.exception("Unexpected error during MajorLogin")
            raise FFError(ErrorCode.AUTH_FAILED, f"Auth exception: {str(e)}")

    def force_refresh(self):
        """Invalidates current token to trigger refresh on next get_token call."""
        self._token = None
        self._expires_at = 0

# Singleton instance
jwt_manager = JWTManager()
