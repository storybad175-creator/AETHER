import uvicorn
import logging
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
    logger.info(f"Starting Free Fire API (Version {settings.OB_VERSION})...")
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

# Middleware Order: Outermost first (last in the chain to be called, first to catch responses/errors)
# error_handler_middleware (outermost) -> RateLimitMiddleware -> RequestIDMiddleware (innermost)
app.middleware("http")(error_handler_middleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(RequestIDMiddleware)

# Include Routes
app.include_router(router)

def start_server(port: int):
    logger.info(f"API Banner: {settings.OB_VERSION} UNLIMITED - Active Regions: 14")
    uvicorn.run(app, host="0.0.0.0", port=port)

if __name__ == "__main__":
    import sys

    # Handle --serve flag and optional --port
    if "--serve" in sys.argv:
        port = settings.SERVER_PORT
        if "--port" in sys.argv:
            try:
                idx = sys.argv.index("--port")
                port = int(sys.argv[idx + 1])
            except (ValueError, IndexError):
                pass
        start_server(port)
    else:
        # Fallback for standard uvicorn entry or if no flag
        logger.info("Use --serve to start the FastAPI server.")
        # If run directly without flags, just start server as default behavior for main.py
        start_server(settings.SERVER_PORT)
