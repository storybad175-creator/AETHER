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
    level=getattr(logging, settings.LOG_LEVEL, logging.INFO),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handles startup and shutdown events for the FastAPI application."""
    logger.info("=" * 60)
    logger.info(f"FREE FIRE UID VERIFICATION API — APEX v3.0 UNLIMITED")
    logger.info(f"Targeting version: {settings.OB_VERSION} (April 2026)")
    logger.info(f"Active Regions: 14 (IND, BR, SG, RU, ID, TW, US, VN, TH, ME, PK, CIS, BD, NA)")
    logger.info("=" * 60)

    # Session is lazily initialized, but we ensure transport is ready
    _ = transport.session

    yield

    logger.info("Shutting down Free Fire API...")
    await transport.close()

app = FastAPI(
    title="Free Fire UID Verification API",
    description="High-performance API for Garena Free Fire player data.",
    version="3.0.0",
    lifespan=lifespan
)

# Add Middleware (Order matters: outermost first)
app.middleware("http")(error_handler_middleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(RequestIDMiddleware)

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
                logger.warning(f"Port {port} is in use, trying {port + 1}...")
    raise OSError(f"Could not find an available port after {max_attempts} attempts.")

if __name__ == "__main__":
    import sys

    # CLI Overrides
    port = settings.SERVER_PORT
    if "--port" in sys.argv:
        try:
            port_idx = sys.argv.index("--port")
            port = int(sys.argv[port_idx + 1])
        except (ValueError, IndexError):
            logger.error("Invalid port specified with --port")
            sys.exit(1)

    try:
        final_port = find_available_port(port)
        logger.info(f"Starting server on port {final_port}")
        uvicorn.run("main:app", host="0.0.0.0", port=final_port, reload=False, access_log=True)
    except Exception as e:
        logger.error(f"Failed to start server: {e}")
        sys.exit(1)
