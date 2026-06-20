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
                continue
    raise OSError(f"Could not find an available port in range {start_port}-{start_port + max_attempts - 1}")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handles startup and shutdown events."""
    logger.info("======================================================")
    logger.info(f"   FREE FIRE API - OB VERSION: {settings.OB_VERSION}")
    logger.info("   Status: ONLINE | Regions: 14 Active")
    logger.info("======================================================")
    yield
    logger.info("Shutting down Free Fire API...")
    await transport.close()

app = FastAPI(
    title="Free Fire UID Verification API",
    description="Professional multi-region player data extraction system.",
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
    if "--port" in sys.argv:
        port_idx = sys.argv.index("--port") + 1
        if port_idx < len(sys.argv):
            port = int(sys.argv[port_idx])

    try:
        final_port = find_available_port(port)
        if final_port != port:
            logger.warning(f"Port {port} was in use. Switched to {final_port}.")

        uvicorn.run(app, host="0.0.0.0", port=final_port)
    except Exception as e:
        logger.error(f"Startup failed: {e}")
        sys.exit(1)
