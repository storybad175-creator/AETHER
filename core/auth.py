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
    Includes proactive refresh and credential sanitization.
    """
    def __init__(self):
        self._token: Optional[str] = None
        self._expires_at: float = 0
        self._lock = asyncio.Lock()

    async def get_token(self) -> str:
        """
        Returns a valid JWT token.
        Proactively refreshes if within 60s of expiry.
        """
        async with self._lock:
            if not self._token or time.time() > (self._expires_at - 60):
                await self.refresh()
            return self._token

    async def refresh(self):
        """
        Performs MajorLogin to get a new JWT. Sanitizes all errors.
        """
        from core.transport import transport

        logger.info("Refreshing Garena MajorLogin token...")
        url = "https://loginbp.ggblueshark.com/MajorLogin"
        payload = {
            "uid": settings.GARENA_GUEST_UID,
            "token": settings.GARENA_GUEST_TOKEN,
            "region": "SG"
        }

        try:
            # Direct session call to avoid circular dependency via transport.post
            async with transport.session.post(url, json=payload, timeout=10) as resp:
                if resp.status != 200:
                    logger.error(f"MajorLogin failed: HTTP {resp.status}")
                    raise FFError(ErrorCode.AUTH_FAILED, "Failed to authenticate with Garena.")

                data = await resp.json()
                self._token = data.get("jwt")
                if not self._token:
                    raise FFError(ErrorCode.AUTH_FAILED, "Garena response missing JWT.")

                expires_in = data.get("expires_in", 86400)
                self._expires_at = time.time() + float(expires_in)
                logger.info("MajorLogin token refreshed successfully.")

        except Exception as e:
            if isinstance(e, FFError):
                raise
            # Sanitize: do not log the payload or specific exception details to caller
            logger.error(f"JWT refresh exception: {type(e).__name__}")
            raise FFError(ErrorCode.AUTH_FAILED, "Authentication service error.")

    def force_refresh(self):
        """Invalidates current token."""
        self._token = None
        self._expires_at = 0

jwt_manager = JWTManager()
