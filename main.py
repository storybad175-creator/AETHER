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
    level=getattr(logging, settings.LOG_LEVEL),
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
                logger.warning(f"Port {port} is in use, trying next...")
                continue
    raise OSError(f"Could not find an available port after {max_attempts} attempts.")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handles startup and shutdown events."""
    logger.info(f"Starting Free Fire API (Version {settings.OB_VERSION})...")
    # Session is lazily initialized in transport.session
    _ = transport.session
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

    # Check for --port override
    if "--port" in sys.argv:
        try:
            port_idx = sys.argv.index("--port") + 1
            port = int(sys.argv[port_idx])
        except (ValueError, IndexError):
            logger.error("Invalid port specified with --port flag.")
            sys.exit(1)
    else:
        # Auto-resolve if default port is busy
        try:
            port = find_available_port(port)
        except OSError as e:
            logger.error(str(e))
            sys.exit(1)

    logger.info(f"API Banner: {settings.OB_VERSION} UNLIMITED - Active Regions: 14")
    logger.info(f"Server will run on port: {port}")
    uvicorn.run(app, host="0.0.0.0", port=port)
