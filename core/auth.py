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
    Includes auto-refresh and proactive expiry handling (60s window).
    """
    def __init__(self):
        self._token: Optional[str] = None
        self._expires_at: float = 0
        self._lock = asyncio.Lock()

    async def get_token(self) -> str:
        """
        Returns a valid JWT token.
        Refreshes if the token is missing, expired, or within 60 seconds of expiry.
        """
        async with self._lock:
            # Proactive refresh: if token expires in less than 60 seconds
            now = time.time()
            if not self._token or now > (self._expires_at - 60):
                if self._token:
                    logger.info("JWT near expiry, performing proactive refresh...")
                await self.refresh()
            return self._token

    async def refresh(self):
        """
        Performs the MajorLogin request to obtain a new JWT using guest credentials.
        """
        from core.transport import transport # Local import to avoid circular dependency

        logger.info("Fetching new Garena MajorLogin JWT...")

        # Ensure credentials are present
        if settings.GARENA_GUEST_UID == "your_guest_uid_here" or \
           settings.GARENA_GUEST_TOKEN == "your_guest_token_here":
            logger.error("Garena guest credentials not configured in .env")
            raise FFError(
                ErrorCode.AUTH_FAILED,
                "Garena guest credentials are not configured. Please check your .env file."
            )

        url = "https://loginbp.ggblueshark.com/MajorLogin"
        payload = {
            "uid": settings.GARENA_GUEST_UID,
            "token": settings.GARENA_GUEST_TOKEN,
            "region": "SG" # MajorLogin endpoint is generally region-agnostic for guest tokens
        }

        try:
            # Direct use of session to avoid Bearer header loop in transport.post
            async with transport.session.post(url, json=payload, timeout=10) as resp:
                if resp.status == 401:
                    logger.error("MajorLogin rejected credentials (401)")
                    raise FFError(ErrorCode.AUTH_FAILED, "Garena guest credentials are invalid or expired.")

                if resp.status != 200:
                    body = await resp.text()
                    logger.error(f"MajorLogin failed with status {resp.status}: {body}")
                    raise FFError(
                        ErrorCode.AUTH_FAILED,
                        f"Garena authentication failed with status {resp.status}."
                    )

                data = await resp.json()
                new_token = data.get("jwt")
                if not new_token:
                    logger.error("MajorLogin response missing 'jwt' field")
                    raise FFError(ErrorCode.AUTH_FAILED, "Authentication response was malformed.")

                self._token = new_token
                # Use provided expiry or default to 24h (86400s)
                expires_in = data.get("expires_in", 86400)
                self._expires_at = time.time() + float(expires_in)

                logger.info(f"JWT refreshed. Valid until: {time.ctime(self._expires_at)}")

        except asyncio.TimeoutError:
            logger.error("MajorLogin request timed out")
            raise FFError(ErrorCode.TIMEOUT, "Timed out while authenticating with Garena.")
        except Exception as e:
            if isinstance(e, FFError):
                raise
            logger.exception("Unexpected error during JWT refresh")
            raise FFError(ErrorCode.AUTH_FAILED, f"An unexpected error occurred during authentication: {str(e)}")

    def force_refresh(self):
        """Invalidates current token to trigger a fresh login on the next request."""
        self._token = None
        self._expires_at = 0

# Singleton instance
jwt_manager = JWTManager()
