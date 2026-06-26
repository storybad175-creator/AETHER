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
    """Handles application startup and shutdown lifecycle."""
    logger.info("="*60)
    logger.info(f"FREE FIRE API - APEX v3.0 UNLIMITED")
    logger.info(f"Targeting OB Version: {settings.OB_VERSION}")
    logger.info(f"Active Regions: {', '.join(settings.__class__.model_fields.keys()) if hasattr(settings, 'REGION_MAP') else '14 Regions'}")
    logger.info("="*60)
    yield
    logger.info("Shutting down API server...")
    await transport.close()

app = FastAPI(
    title="Free Fire UID Verification API",
    description="Production-grade API for fetching Free Fire player data.",
    version="3.0.0",
    lifespan=lifespan
)

# Middleware stack (Order matters: outermost first)
app.middleware("http")(error_handler_middleware) # Global error formatter
app.add_middleware(RateLimitMiddleware)          # Rate limiting (30 RPM)
app.add_middleware(RequestIDMiddleware)          # X-Request-ID injector

# Routes
app.include_router(router)

def find_available_port(start_port: int, max_attempts: int = 5) -> int:
    """Attempts to find an available port starting from start_port."""
    for port in range(start_port, start_port + max_attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("0.0.0.0", port))
                return port
            except OSError:
                continue
    return start_port

if __name__ == "__main__":
    import sys
    port = settings.SERVER_PORT
    if "--port" in sys.argv:
        port_idx = sys.argv.index("--port") + 1
        if port_idx < len(sys.argv):
            port = int(sys.argv[port_idx])

    actual_port = find_available_port(port)
    if actual_port != port:
        logger.warning(f"Port {port} in use. Falling back to port {actual_port}.")

    uvicorn.run(app, host="0.0.0.0", port=actual_port, log_level=settings.LOG_LEVEL.lower())
