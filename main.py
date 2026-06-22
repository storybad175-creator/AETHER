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

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handles startup and shutdown events."""
    logger.info(f"🚀 Initializing Free Fire API (Version {settings.OB_VERSION})...")
    logger.info(f"🌍 Active Regions: {', '.join(REGION_MAP.keys())}")
    # Session is lazily initialized in transport.session
    yield
    logger.info("🛑 Shutting down Free Fire API...")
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

def find_available_port(start_port: int, max_attempts: int = 5) -> int:
    """Attempts to find an available port starting from start_port."""
    for port in range(start_port, start_port + max_attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("0.0.0.0", port))
                return port
            except OSError:
                logger.warning(f"Port {port} is already in use. Retrying next port...")
                continue
    raise OSError(f"Could not find an available port after {max_attempts} attempts.")

if __name__ == "__main__":
    import sys

    # Check for port flag
    initial_port = settings.SERVER_PORT
    if "--port" in sys.argv:
        try:
            port_idx = sys.argv.index("--port")
            initial_port = int(sys.argv[port_idx + 1])
        except (ValueError, IndexError):
            logger.error("Invalid port specified. Using default.")

    try:
        final_port = find_available_port(initial_port)
        logger.info(f"✨ Starting server on port {final_port}")
        uvicorn.run(app, host="0.0.0.0", port=final_port)
    except Exception as e:
        logger.critical(f"Failed to start server: {e}")
        sys.exit(1)
