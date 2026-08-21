from fastapi import APIRouter

from app.api import auth, debug, health, settings, stories

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(settings.router, prefix="/settings", tags=["settings"])
api_router.include_router(debug.router, prefix="/debug", tags=["debug"])
api_router.include_router(stories.router, prefix="/stories", tags=["stories"])
