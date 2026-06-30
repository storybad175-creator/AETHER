import uvicorn
import logging
import socket
from fastapi import FastAPI
from contextlib import asynccontextmanager
from api.routes import router
from api.middleware import RequestIDMiddleware, RateLimitMiddleware, error_handler_middleware
from core.transport import transport
from config.settings import settings

# Setup logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handles startup and shutdown events."""
    logger.info(f"Initializing APEX v3.0 UNLIMITED (OB Version {settings.OB_VERSION})...")
    yield
    logger.info("Shutting down APEX API...")
    await transport.close()

app = FastAPI(
    title="Free Fire UID Verification API — APEX v3.0",
    description="The definitive production-ready API for fetching player data across all 14 regions.",
    version="3.0.0",
    lifespan=lifespan
)

# Add Middleware (In order from inner to outer)
app.add_middleware(RequestIDMiddleware)
app.add_middleware(RateLimitMiddleware)
app.middleware("http")(error_handler_middleware)

# Include Routes
app.include_router(router)

def find_available_port(start_port: int, max_retries: int = 5) -> int:
    """Attempts to find an available port starting from start_port."""
    for i in range(max_retries):
        port = start_port + i
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("0.0.0.0", port))
                return port
            except OSError:
                logger.warning(f"Port {port} in use, trying {port + 1}...")
                continue
    return start_port # Fallback to original and let uvicorn fail if needed

if __name__ == "__main__":
    import sys
    port = settings.SERVER_PORT
    if len(sys.argv) > 1 and sys.argv[1] == "--port":
        port = int(sys.argv[2])
    else:
        port = find_available_port(port)

    logger.info(f"API Banner: OB53 UNLIMITED - Active Regions: 14")
    logger.info(f"Listening on port: {port}")
    uvicorn.run(app, host="0.0.0.0", port=port)
