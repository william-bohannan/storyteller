from fastapi import APIRouter
from sqlalchemy import text

from app.core.config import settings
from app.core.database import engine
from app.services.progress import ping_redis

router = APIRouter()


@router.get("/health")
async def health() -> dict:
    db_ok = False
    redis_ok = False
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
            db_ok = True
    except Exception:
        db_ok = False
    try:
        redis_ok = await ping_redis()
    except Exception:
        redis_ok = False

    return {
        "status": "ok" if db_ok and redis_ok else "degraded",
        "app": settings.app_name,
        "database": db_ok,
        "redis": redis_ok,
        "zen_configured": bool(settings.zen_api_key),
        "xai_configured": bool(settings.xai_api_key),
    }
