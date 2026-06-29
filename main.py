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

def find_available_port(start_port: int, max_attempts: int = 5) -> int:
    """Checks for an available port starting from start_port."""
    for port in range(start_port, start_port + max_attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("0.0.0.0", port))
                return port
            except OSError:
                continue
    raise OSError(f"Could not find an available port after {max_attempts} attempts.")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handles startup and shutdown events."""
    logger.info(f"Starting Free Fire API (Version {settings.OB_VERSION})...")
    logger.info(f"Active Regions: {len(transport.session.headers) if transport._session else 'Initializing...'}")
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
# Error handler must be the outermost to catch exceptions from other middlewares
app.middleware("http")(error_handler_middleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(RequestIDMiddleware)

# Include Routes
app.include_router(router)

if __name__ == "__main__":
    import sys

    port = settings.SERVER_PORT
    if len(sys.argv) > 1 and sys.argv[1] == "--port":
        port = int(sys.argv[2])
    elif len(sys.argv) > 1 and sys.argv[1] == "--serve":
        pass # Default port or from env

    try:
        final_port = find_available_port(port)
        if final_port != port:
            logger.warning(f"Port {port} was busy. Using port {final_port} instead.")

        logger.info(f"API Banner: OB53 UNLIMITED - Running on port {final_port}")
        uvicorn.run(app, host="0.0.0.0", port=final_port)
    except Exception as e:
        logger.error(f"Failed to start server: {e}")
        sys.exit(1)
