"""
Production FastAPI application with comprehensive setup.
Includes health checks, CORS, error handling, and middleware.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.middleware.gzip import GZIPMiddleware
import logging
import time

from app.core.config import settings
from app.core.logging import setup_logging
from app.core.health import HealthChecker, MetricsCollector
from app.database.base import Base
from app.database.session import engine
from app.api.routes.improved_extraction import router as extraction_router

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)

# Metrics collector
metrics = MetricsCollector()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown.
    """
    # Startup
    logger.info("=" * 50)
    logger.info("IntelliExtract AI - Starting Application")
    logger.info("=" * 50)

    # Create tables
    logger.info("Initializing database...")
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {str(e)}", exc_info=True)

    # Verify dependencies
    logger.info("Verifying dependencies...")
    health = await HealthChecker.check_all()
    logger.info(f"Health check: {health['status']}")
    if health['summary']['unhealthy'] > 0:
        logger.warning(
            f"⚠️  {health['summary']['unhealthy']} service(s) unhealthy. "
            "Check configuration and dependencies."
        )

    logger.info("Application startup complete")
    yield

    # Shutdown
    logger.info("=" * 50)
    logger.info("IntelliExtract AI - Shutting Down")
    logger.info("=" * 50)
    logger.info("Application shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="IntelliExtract AI",
    description="Production-grade AI document extraction API",
    version="1.0.0",
    lifespan=lifespan,
)

# Middleware: Response compression
app.add_middleware(GZIPMiddleware, minimum_size=1000)

# Middleware: CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Total-Count", "X-Processing-Time"],
)

# Middleware: Trusted hosts
if settings.ENVIRONMENT == "production":
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["localhost", "127.0.0.1", "*.yourdomain.com"]
    )

# Middleware: Request logging and timing
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log requests and include processing time."""
    start_time = time.time()
    request_id = request.headers.get("X-Request-ID", "unknown")

    logger.debug(f"[{request_id}] {request.method} {request.url.path}")

    response = await call_next(request)

    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    response.headers["X-Request-ID"] = request_id

    if request.method in ["GET", "POST", "PUT", "DELETE"]:
        logger.info(
            f"[{request_id}] {request.method} {request.url.path} "
            f"status={response.status_code} time={process_time:.3f}s"
        )

    return response


# Include routers
app.include_router(extraction_router, prefix="/api/v1", tags=["Extraction"])


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint for load balancers."""
    health = await HealthChecker.check_all()
    status_code = 200 if health["status"] == "healthy" else 503

    return JSONResponse(content=health, status_code=status_code)


# Metrics endpoint
@app.get("/metrics", tags=["Monitoring"])
async def get_metrics():
    """Get application metrics."""
    metrics_data = await metrics.update_metrics()
    return {
        "timestamp": metrics_data.get("timestamp"),
        "extractions": {
            "total": metrics_data.get("total_extractions", 0),
            "completed": metrics_data.get("completed_extractions", 0),
            "failed": metrics_data.get("failed_extractions", 0),
            "pending": metrics_data.get("pending_extractions", 0),
        },
        "rates": {
            "completion_rate": metrics_data.get("completion_rate", 0),
        },
    }


# Ready check (for Kubernetes)
@app.get("/ready", tags=["Health"])
async def readiness_check():
    """Readiness check for orchestrators."""
    health = await HealthChecker.check_database()
    if health["status"] == "healthy":
        return {"status": "ready"}
    else:
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "reason": "Database unavailable"}
        )


# Error handlers
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle uncaught exceptions."""
    logger.error(
        f"Uncaught exception: {str(exc)}",
        exc_info=True,
        extra={"path": request.url.path, "method": request.method}
    )

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "code": "INTERNAL_ERROR",
            "message": "An unexpected error occurred",
            "timestamp": time.time(),
        },
    )


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """API root endpoint."""
    return {
        "name": "IntelliExtract AI",
        "version": "1.0.0",
        "status": "running",
        "documentation": "/docs",
        "health": "/health",
    }


# Development endpoint (remove in production)
if settings.ENVIRONMENT != "production":
    @app.get("/dev/config", tags=["Development"])
    async def get_config():
        """Get current configuration (dev only)."""
        return {
            "environment": settings.ENVIRONMENT,
            "debug": settings.DEBUG,
            "max_file_size_mb": settings.MAX_FILE_SIZE_MB,
            "supported_types": settings.SUPPORTED_FILE_TYPES,
        }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main_improved:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="info",
    )
