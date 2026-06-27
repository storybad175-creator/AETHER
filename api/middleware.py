import time
import uuid
import logging
import asyncio
from typing import Dict, List, Optional, Any
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi.responses import JSONResponse
from api.errors import FFError, ErrorCode, ERROR_HTTP_MAP
from config.settings import settings
from pydantic import ValidationError

logger = logging.getLogger(__name__)

class RequestIDMiddleware(BaseHTTPMiddleware):
    """Injects a unique X-Request-ID into every request and response."""
    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        response: Response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Implements a sliding-window rate limit per client IP.
    Uses asyncio.Lock to ensure thread-safety during check-and-update.
    """
    def __init__(self, app):
        super().__init__(app)
        self.visits: Dict[str, List[float]] = {}
        self._lock = asyncio.Lock()
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())

    async def _cleanup_loop(self):
        """Background task to prune inactive client IPs from memory every 10 minutes."""
        while True:
            await asyncio.sleep(600)
            async with self._lock:
                now = time.time()
                to_delete = [ip for ip, ts in self.visits.items() if not ts or now - ts[-1] > 600]
                for ip in to_delete:
                    del self.visits[ip]
                if to_delete:
                    logger.debug(f"RateLimit: Pruned {len(to_delete)} inactive IPs.")

    async def dispatch(self, request: Request, call_next):
        client_ip = request.client.host
        now = time.time()

        async with self._lock:
            # Filter and update window
            history = [t for t in self.visits.get(client_ip, []) if now - t < 60]

            if len(history) >= settings.RATE_LIMIT_RPM:
                return JSONResponse(
                    status_code=429,
                    content={
                        "metadata": self._get_error_metadata(request),
                        "data": None,
                        "error": {
                            "code": ErrorCode.RATE_LIMITED,
                            "message": f"Rate limit exceeded ({settings.RATE_LIMIT_RPM} RPM).",
                            "retryable": True,
                            "extra": {"retry_after": 60}
                        }
                    },
                    headers={"Retry-After": "60"}
                )

            history.append(now)
            self.visits[client_ip] = history

        return await call_next(request)

    def _get_error_metadata(self, request: Request) -> Dict[str, Any]:
        return {
            "request_uid": request.query_params.get("uid", "N/A"),
            "request_region": request.query_params.get("region", "N/A"),
            "fetched_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
            "response_time_ms": 0,
            "api_version": settings.OB_VERSION,
            "cache_hit": False
        }

async def error_handler_middleware(request: Request, call_next):
    """
    Global exception handler to ensure all errors follow the PlayerResponse schema.
    Catches FFError, Pydantic ValidationError, and unexpected Exceptions.
    """
    def build_error_response(code: str, message: str, retryable: bool, status: int, extra: Optional[dict] = None):
        return JSONResponse(
            status_code=status,
            content={
                "metadata": {
                    "request_uid": request.query_params.get("uid", "N/A"),
                    "request_region": request.query_params.get("region", "N/A"),
                    "fetched_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                    "response_time_ms": 0,
                    "api_version": settings.OB_VERSION,
                    "cache_hit": False
                },
                "data": None,
                "error": {
                    "code": code,
                    "message": message,
                    "retryable": retryable,
                    "extra": extra
                }
            }
        )

    try:
        return await call_next(request)
    except FFError as exc:
        return build_error_response(
            exc.code, exc.message, exc.retryable,
            ERROR_HTTP_MAP.get(exc.code, 500), exc.extra
        )
    except ValidationError as exc:
        # Refine validation errors to map to semantic codes
        errors = exc.errors()
        message = errors[0]["msg"] if errors else "Validation error"
        code = ErrorCode.INVALID_INPUT

        # Try to detect if it's UID or Region specifically
        loc = str(errors[0].get("loc", ""))
        if "uid" in loc: code = ErrorCode.INVALID_UID
        elif "region" in loc: code = ErrorCode.INVALID_REGION

        return build_error_response(code, message, False, 400, {"details": str(exc)})
    except Exception as exc:
        logger.exception(f"Unhandled system error: {exc}")
        return build_error_response(
            ErrorCode.INTERNAL_ERROR,
            "An unexpected internal server error occurred.",
            False, 500
        )
