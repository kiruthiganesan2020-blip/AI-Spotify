from collections import defaultdict, deque
from contextlib import asynccontextmanager
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse

from app.core.config import settings
from app.core.database import engine, Base
from app.api.v1.api import api_router
from app.core.logging import setup_logging
from loguru import logger

# Setup logging
setup_logging()
rate_limit_store = defaultdict(deque)
metrics_store = {
    "requests_total": 0,
    "responses_by_status": defaultdict(int),
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    # Create database tables
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    except Exception as exc:
        if settings.ENVIRONMENT.lower() == "production":
            raise
        logger.warning(f"Database startup skipped: {exc}")
    yield
    # Shutdown
    await engine.dispose()


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="AI-Native Music Discovery Assistant for Spotify",
    version="1.0.0",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan,
)

# Set up CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    request_times = rate_limit_store[client_ip]

    while request_times and now - request_times[0] > 60:
        request_times.popleft()

    if len(request_times) >= settings.RATE_LIMIT_PER_MINUTE:
        metrics_store["requests_total"] += 1
        metrics_store["responses_by_status"][429] += 1
        return JSONResponse(
            status_code=429,
            content={"detail": "Rate limit exceeded", "request_id": request_id},
            headers={"X-Request-ID": request_id, "Retry-After": "60"},
        )

    request_times.append(now)
    response = await call_next(request)
    metrics_store["requests_total"] += 1
    metrics_store["responses_by_status"][response.status_code] += 1
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if settings.ENVIRONMENT.lower() == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


# Include API router
app.include_router(api_router, prefix=settings.API_V1_STR)


@app.get("/")
async def root():
    return {
        "message": "AI Spotify Discovery API",
        "version": "1.0.0",
        "status": "healthy"
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "ai-spotify-discovery"
    }


@app.get("/metrics")
async def metrics():
    lines = [
        "# HELP ai_spotify_requests_total Total HTTP requests served.",
        "# TYPE ai_spotify_requests_total counter",
        f"ai_spotify_requests_total {metrics_store['requests_total']}",
        "# HELP ai_spotify_responses_total HTTP responses by status code.",
        "# TYPE ai_spotify_responses_total counter",
    ]
    for status_code, count in sorted(metrics_store["responses_by_status"].items()):
        lines.append(f'ai_spotify_responses_total{{status_code="{status_code}"}} {count}')
    return PlainTextResponse("\n".join(lines) + "\n")
