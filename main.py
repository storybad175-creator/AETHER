import uvicorn
import logging
import socket
import sys
from fastapi import FastAPI
from contextlib import asynccontextmanager
from api.routes import router
from api.middleware import RequestIDMiddleware, RateLimitMiddleware, error_handler_middleware
from core.transport import transport
from config.settings import settings

# Setup logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL, logging.INFO),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def find_available_port(start_port: int, max_attempts: int = 5) -> int:
    """Attempts to find an available port starting from start_port."""
    for port in range(start_port, start_port + max_attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("0.0.0.0", port))
                return port
            except OSError:
                logger.warning(f"Port {port} is already in use. Retrying...")
                continue
    logger.error(f"Could not find an available port after {max_attempts} attempts.")
    return start_port

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handles application startup and shutdown events."""
    logger.info("================================================================")
    logger.info(f" FREE FIRE UID VERIFICATION API — APEX v3.0 UNLIMITED")
    logger.info(f" OB Version: {settings.OB_VERSION} | Active Regions: 14")
    logger.info("================================================================")

    # Session is lazily initialized in transport.session
    yield

    logger.info("Shutting down Free Fire API...")
    await transport.close()

app = FastAPI(
    title="Free Fire UID Verification API",
    description="The definitive API for fetching player data across all 14 regions.",
    version="3.0.0",
    lifespan=lifespan
)

# Add Middleware
app.add_middleware(RequestIDMiddleware)
app.add_middleware(RateLimitMiddleware)
app.middleware("http")(error_handler_middleware)

# Include Routes
app.include_router(router)

if __name__ == "__main__":
    port = settings.SERVER_PORT

    # Basic CLI arg parsing for port override
    if "--port" in sys.argv:
        try:
            idx = sys.argv.index("--port")
            port = int(sys.argv[idx + 1])
        except (ValueError, IndexError):
            pass

    actual_port = find_available_port(port)

    logger.info(f"Starting server on http://0.0.0.0:{actual_port}")
    uvicorn.run(app, host="0.0.0.0", port=actual_port, log_level="info")
