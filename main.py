import uvicorn
import logging
import socket
from fastapi import FastAPI
from contextlib import asynccontextmanager
from api.routes import router
from api.middleware import RequestIDMiddleware, RateLimitMiddleware, error_handler_middleware
from core.transport import transport
from config.settings import settings
from config.regions import REGION_MAP

# Setup logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def find_available_port(start_port: int, max_attempts: int = 5) -> int:
    """Finds an available port starting from start_port."""
    for port in range(start_port, start_port + max_attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("0.0.0.0", port))
                return port
            except OSError:
                continue
    return start_port

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handles startup and shutdown events."""
    logger.info(f"🚀 Initializing Free Fire API ({settings.OB_VERSION})")
    logger.info(f"🌍 Active Regions: {', '.join(REGION_MAP.keys())}")
    yield
    logger.info("🛑 Shutting down Free Fire API...")
    await transport.close()

app = FastAPI(
    title="Free Fire UID Verification API",
    description="The gold standard for fetching Garena player data across all 14 regions.",
    version="3.0.0",
    lifespan=lifespan
)

# Middleware stack
# Order of execution (Request): RequestID -> RateLimit -> ErrorHandler -> Router
# To ensure ErrorHandler is the OUTMOST layer (catching everything), it must be added LAST.
app.add_middleware(RequestIDMiddleware)
app.add_middleware(RateLimitMiddleware)
app.middleware("http")(error_handler_middleware)

# Routes
app.include_router(router)

if __name__ == "__main__":
    import sys
    port = settings.SERVER_PORT
    if len(sys.argv) > 1 and sys.argv[1] == "--port":
        port = int(sys.argv[2])

    # Check for port conflict
    actual_port = find_available_port(port)
    if actual_port != port:
        logger.warning(f"Port {port} in use, falling back to {actual_port}")

    logger.info(f"🔥 Starting server on http://0.0.0.0:{actual_port}")
    uvicorn.run(app, host="0.0.0.0", port=actual_port, log_level="error")
