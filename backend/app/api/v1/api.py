from fastapi import APIRouter
from app.api.v1.endpoints import auth, chat, recommendations, playlists, health, analytics

api_router = APIRouter()

api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(chat.router, prefix="/chat", tags=["chat"])
api_router.include_router(recommendations.router, prefix="/recommendations", tags=["recommendations"])
api_router.include_router(playlists.router, prefix="/playlists", tags=["playlists"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
