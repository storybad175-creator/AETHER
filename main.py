import uvicorn
import logging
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
    logger.info(f"APEX v3.0 UNLIMITED — OB53 ({settings.OB_VERSION}) — April 2026")
    logger.info(f"Active Regions: IND, BR, SG, RU, ID, TW, US, VN, TH, ME, PK, CIS, BD, NA")

    # Pre-warming the transport session is not strictly required but ensures it's ready
    _ = transport.session

    yield

    logger.info("Gracefully shutting down services...")
    await transport.close()

app = FastAPI(
    title="Free Fire UID Verification API",
    description="APEX v3.0 UNLIMITED: The definitive player verification suite.",
    version="3.0.0",
    lifespan=lifespan
)

# Order matters: error_handler is outermost to catch everything
app.middleware("http")(error_handler_middleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(RequestIDMiddleware)

# Include Routes
app.include_router(router)

if __name__ == "__main__":
    port = settings.SERVER_PORT
    if len(sys.argv) > 1 and sys.argv[1] == "--port":
        try:
            port = int(sys.argv[2])
        except ValueError:
            logger.error(f"Invalid port: {sys.argv[2]}. Using default: {port}")

    uvicorn.run(app, host="0.0.0.0", port=port)
