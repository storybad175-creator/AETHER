import time
import uuid
import logging
import asyncio
from typing import Dict, List, Optional
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi.responses import JSONResponse
from api.errors import FFError, ErrorCode, ERROR_HTTP_MAP
from config.settings import settings
from pydantic import ValidationError

logger = logging.getLogger(__name__)

class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        response: Response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app):
        super().__init__(app)
        self.visits: Dict[str, List[float]] = {}
        self._lock = asyncio.Lock()
        self._cleanup_task: Optional[asyncio.Task] = None

    def _ensure_cleanup_task(self):
        """Lazily starts the cleanup loop if it hasn't been started."""
        if self._cleanup_task is None:
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    self._cleanup_task = loop.create_task(self._cleanup_loop())
            except RuntimeError:
                # Loop not yet running, will retry on next dispatch
                pass

    async def _cleanup_loop(self):
        """Periodically removes inactive client IP records to prevent memory growth."""
        while True:
            await asyncio.sleep(600) # Every 10 minutes
            async with self._lock:
                now = time.time()
                to_delete = [ip for ip, ts in self.visits.items() if not ts or now - ts[-1] > 600]
                for ip in to_delete:
                    del self.visits[ip]

    async def dispatch(self, request: Request, call_next):
        self._ensure_cleanup_task()
        client_ip = request.client.host
        now = time.time()

        async with self._lock:
            # Filter timestamps within the last 60 seconds
            self.visits[client_ip] = [t for t in self.visits.get(client_ip, []) if now - t < 60]

            if len(self.visits[client_ip]) >= settings.RATE_LIMIT_RPM:
                return JSONResponse(
                    status_code=429,
                    content={
                        "metadata": _get_error_metadata(request),
                        "data": None,
                        "error": {
                            "code": "RATE_LIMITED",
                            "message": "Too many requests. Please try again later.",
                            "retryable": True
                        }
                    },
                    headers={"Retry-After": "60"}
                )

            self.visits[client_ip].append(now)

        return await call_next(request)

def _get_error_metadata(request: Request) -> dict:
    """Extracts metadata from request for consistent error responses."""
    uid = request.query_params.get("uid") or request.query_params.get("uids", "N/A")
    return {
        "request_uid": uid,
        "request_region": request.query_params.get("region", "N/A"),
        "fetched_at": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        "response_time_ms": 0,
        "api_version": settings.OB_VERSION,
        "cache_hit": False
    }

async def error_handler_middleware(request: Request, call_next):
    """Centralized exception handling middleware."""
    try:
        return await call_next(request)
    except FFError as exc:
        status_code = ERROR_HTTP_MAP.get(exc.code, 500)
        return JSONResponse(
            status_code=status_code,
            content={
                "metadata": _get_error_metadata(request),
                "data": None,
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "retryable": exc.retryable,
                    "extra": exc.extra
                }
            }
        )
    except ValidationError as exc:
        return JSONResponse(
            status_code=400,
            content={
                "metadata": _get_error_metadata(request),
                "data": None,
                "error": {
                    "code": "INVALID_INPUT",
                    "message": exc.errors()[0]["msg"],
                    "retryable": False
                }
            }
        )
    except Exception:
        logger.exception("Unhandled exception in API")
        return JSONResponse(
            status_code=500,
            content={
                "metadata": _get_error_metadata(request),
                "data": None,
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An unexpected internal error occurred.",
                    "retryable": False
                }
            }
        )
