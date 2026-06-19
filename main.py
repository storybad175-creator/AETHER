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
logger = logging.getLogger("ff_api")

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
    return start_port

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handles startup and shutdown lifecycle events."""
    logger.info(f"🚀 Initializing Free Fire API (Version: {settings.OB_VERSION})")
    logger.info(f"🌍 Active Regions: {', '.join(sorted(REGION_MAP.keys()))}")
    yield
    logger.info("🛑 Shutting down Free Fire API...")
    await transport.close()

app = FastAPI(
    title="Free Fire UID Verification API — APEX v3.0",
    description="The definitive production-ready API for Garena Free Fire player data.",
    version="3.0.0",
    lifespan=lifespan
)

# Add Middleware (Order matters: Bottom to Top for execution)
app.add_middleware(RequestIDMiddleware)
app.add_middleware(RateLimitMiddleware)
app.middleware("http")(error_handler_middleware)

# Include API Router
app.include_router(router)

if __name__ == "__main__":
    import sys

    # Port selection: CLI Arg > Environment Setting > Auto-find
    target_port = settings.SERVER_PORT
    if "--port" in sys.argv:
        port_idx = sys.argv.index("--port") + 1
        if port_idx < len(sys.argv):
            target_port = int(sys.argv[port_idx])

    final_port = find_available_port(target_port)

    logger.info(f"✨ APEX v3.0 UNLIMITED is ready on port {final_port}")
    uvicorn.run(app, host="0.0.0.0", port=final_port, log_level=settings.LOG_LEVEL.lower())
