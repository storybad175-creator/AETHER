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

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handles startup and shutdown events."""
    logger.info(f"🚀 Starting Free Fire API (Version {settings.OB_VERSION})...")
    # Session is lazily initialized in transport.session
    yield
    logger.info("🛑 Shutting down Free Fire API...")
    await transport.close()

app = FastAPI(
    title="Free Fire UID Verification API",
    description="The definitive API for fetching player data across all 14 regions.",
    version="3.0.0-unlimited",
    lifespan=lifespan
)

# Add Middleware (Execution order: RequestID -> RateLimit -> ErrorHandler -> Router)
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
                logger.warning(f"Port {port} is in use, trying next...")
                continue
    raise RuntimeError(f"Could not find an available port in range {start_port}-{start_port + max_attempts - 1}")

def main():
    """Main entry point for starting the FastAPI server."""
    # Banner
    print("="*72)
    print(f"  FREE FIRE UID VERIFICATION API — APEX v3.0 UNLIMITED")
    print(f"  OB Version: {settings.OB_VERSION} | Active Regions: 14")
    print("="*72)

    port = settings.SERVER_PORT
    if "--port" in sys.argv:
        try:
            port_idx = sys.argv.index("--port") + 1
            port = int(sys.argv[port_idx])
        except (ValueError, IndexError):
            pass

    try:
        actual_port = find_available_port(port)
        if actual_port != port:
            logger.info(f"Requested port {port} unavailable. Using {actual_port} instead.")

        uvicorn.run(app, host="0.0.0.0", port=actual_port, log_level=settings.LOG_LEVEL.lower())
    except Exception as e:
        logger.error(f"Failed to start server: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
