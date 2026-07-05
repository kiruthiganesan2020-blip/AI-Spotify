from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from loguru import logger
from typing import List, Optional

from app.core.security import get_current_user
from app.core.database import get_db
from app.services.recommendation_engine import recommendation_engine
from app.services.spotify_client import SpotifyClient
from app.services.intent_analyzer import intent_analyzer
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter()


class RecommendationRequest(BaseModel):
    intent: dict
    limit: int = 20
    spotify_access_token: Optional[str] = None


class RecommendationResponse(BaseModel):
    tracks: List[dict]
    explanation: str


@router.post("/", response_model=RecommendationResponse)
async def get_recommendations(
    request: RecommendationRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Generate music recommendations based on user intent.
    """
    try:
        logger.info(f"Recommendation request from user {current_user['user_id']}")
        
        # Set up Spotify client
        spotify_client = SpotifyClient(request.spotify_access_token)
        recommendation_engine.set_spotify_client(spotify_client)
        
        # Generate recommendations
        tracks = await recommendation_engine.generate_recommendations(
            intent=request.intent,
            limit=request.limit,
            user_access_token=request.spotify_access_token
        )
        
        # Generate explanation
        explanation = await recommendation_engine.generate_explanation(
            user_request="Direct recommendation request",
            intent=request.intent,
            recommendations=tracks
        )
        
        return RecommendationResponse(
            tracks=tracks,
            explanation=explanation
        )
        
    except Exception as e:
        logger.error(f"Recommendation error: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate recommendations")
