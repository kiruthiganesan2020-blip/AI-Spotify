from fastapi import APIRouter
from loguru import logger
from sqlalchemy import text

router = APIRouter()


@router.get("/")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "ai-spotify-discovery",
        "version": "1.0.0"
    }


@router.get("/db")
async def database_health():
    """Database health check."""
    from app.core.database import engine
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return {"status": "unhealthy", "database": "disconnected"}


@router.get("/redis")
async def redis_health():
    """Redis health check."""
    import redis.asyncio as redis
    from app.core.config import settings
    try:
        client = redis.from_url(settings.REDIS_URL)
        await client.ping()
        await client.close()
        return {"status": "healthy", "redis": "connected"}
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        return {"status": "unhealthy", "redis": "disconnected"}
