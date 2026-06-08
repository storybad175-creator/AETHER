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
        Refreshes if the token is missing, expired, or near expiry (within 60s).
        """
        async with self._lock:
            now = time.time()
            if not self._token or now > (self._expires_at - 60):
                await self.refresh()
            return self._token

    async def refresh(self):
        """
        Performs the MajorLogin request to obtain a new JWT from Garena.
        Uses guest credentials from settings.
        """
        # Local import to avoid circular dependency with core.transport
        from core.transport import transport

        logger.info("Refreshing Garena MajorLogin JWT...")

        url = "https://loginbp.ggblueshark.com/MajorLogin"
        payload = {
            "uid": settings.GARENA_GUEST_UID,
            "token": settings.GARENA_GUEST_TOKEN,
            "region": "SG" # Usually a stable region for auth
        }

        try:
            # Note: We use the shared transport session but direct post to avoid auth header loop
            async with transport.session.post(url, json=payload, timeout=10) as resp:
                if resp.status == 401:
                    logger.error("MajorLogin failed: Invalid guest credentials.")
                    raise FFError(
                        ErrorCode.AUTH_FAILED,
                        "Garena authentication failed. Check GARENA_GUEST_UID/TOKEN."
                    )

                if resp.status != 200:
                    logger.error(f"MajorLogin failed with status {resp.status}")
                    raise FFError(
                        ErrorCode.AUTH_FAILED,
                        f"Garena auth endpoint returned {resp.status}."
                    )

                data = await resp.json()
                self._token = data.get("jwt")

                if not self._token:
                    raise FFError(ErrorCode.AUTH_FAILED, "No JWT found in Garena response.")

                # Use provided expiry or default to 24h
                expires_in = float(data.get("expires_in", 86400))
                self._expires_at = time.time() + expires_in

                logger.info(f"JWT refreshed. Valid until: {time.ctime(self._expires_at)}")

        except Exception as e:
            if isinstance(e, FFError):
                raise
            logger.exception("Unexpected error during JWT refresh")
            raise FFError(ErrorCode.AUTH_FAILED, f"JWT refresh failed: {str(e)}")

    def force_refresh(self):
        """Invalidates current token to trigger refresh on next get_token call."""
        self._token = None
        self._expires_at = 0

# Singleton instance
jwt_manager = JWTManager()
