from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer
from pydantic import BaseModel
from loguru import logger
import httpx

from app.core.config import settings
from app.core.security import create_access_token, get_current_user

router = APIRouter()
security = HTTPBearer()


class SpotifyAuthRequest(BaseModel):
    code: str
    redirect_uri: str


class SpotifyRefreshRequest(BaseModel):
    refresh_token: str


class SpotifyTokenResponse(BaseModel):
    access_token: str
    token_type: str
    expires_in: int
    refresh_token: str
    scope: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict
    spotify_access_token: str | None = None
    spotify_refresh_token: str | None = None


@router.post("/spotify", response_model=AuthResponse)
async def authenticate_with_spotify(request: SpotifyAuthRequest):
    """
    Authenticate user with Spotify OAuth code.
    Exchange the authorization code for access tokens.
    """
    try:
        # Exchange code for tokens
        token_url = f"{settings.SPOTIFY_ACCOUNTS_URL}/api/token"
        data = {
            "grant_type": "authorization_code",
            "code": request.code,
            "redirect_uri": request.redirect_uri,
            "client_id": settings.SPOTIFY_CLIENT_ID,
            "client_secret": settings.SPOTIFY_CLIENT_SECRET,
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(token_url, data=data)
            response.raise_for_status()
            token_data = response.json()
        
        # Get user info from Spotify
        user_url = f"{settings.SPOTIFY_API_BASE_URL}/me"
        headers = {"Authorization": f"Bearer {token_data['access_token']}"}
        
        async with httpx.AsyncClient() as client:
            response = await client.get(user_url, headers=headers)
            response.raise_for_status()
            user_data = response.json()
        
        # Create our JWT token
        jwt_token = create_access_token(
            data={"sub": user_data["id"], "spotify_id": user_data["id"]}
        )
        
        logger.info(f"User authenticated: {user_data['id']}")
        
        return AuthResponse(
            access_token=jwt_token,
            spotify_access_token=token_data.get("access_token"),
            spotify_refresh_token=token_data.get("refresh_token"),
            user={
                "id": user_data["id"],
                "display_name": user_data.get("display_name"),
                "email": user_data.get("email"),
                "country": user_data.get("country"),
                "product": user_data.get("product"),
            }
        )
        
    except httpx.HTTPError as e:
        logger.error(f"Spotify authentication failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Failed to authenticate with Spotify"
        )
    except Exception as e:
        logger.error(f"Authentication error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication failed"
        )


@router.post("/dev", response_model=AuthResponse)
async def authenticate_for_development():
    """Create a local-only demo session when Spotify OAuth is not configured."""
    if settings.ENVIRONMENT.lower() == "production":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Not found"
        )

    demo_user_id = "00000000-0000-4000-8000-000000000001"
    jwt_token = create_access_token(
        data={
            "sub": demo_user_id,
            "spotify_id": "local-demo",
            "demo": True,
        }
    )

    return AuthResponse(
        access_token=jwt_token,
        user={
            "id": demo_user_id,
            "display_name": "Demo Listener",
            "email": "demo@example.local",
            "country": "IN",
            "product": "demo",
        }
    )


@router.get("/me")
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    """Get current authenticated user info."""
    return current_user


@router.post("/refresh")
async def refresh_spotify_token(request: SpotifyRefreshRequest):
    """
    Refresh Spotify access token using refresh token.
    """
    if not settings.SPOTIFY_CLIENT_ID or not settings.SPOTIFY_CLIENT_SECRET:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Spotify OAuth is not configured"
        )

    try:
        token_url = f"{settings.SPOTIFY_ACCOUNTS_URL}/api/token"
        data = {
            "grant_type": "refresh_token",
            "refresh_token": request.refresh_token,
            "client_id": settings.SPOTIFY_CLIENT_ID,
            "client_secret": settings.SPOTIFY_CLIENT_SECRET,
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(token_url, data=data)
            response.raise_for_status()
            token_data = response.json()

        return {
            "spotify_access_token": token_data["access_token"],
            "spotify_refresh_token": token_data.get("refresh_token", request.refresh_token),
            "expires_in": token_data.get("expires_in"),
            "scope": token_data.get("scope"),
            "token_type": token_data.get("token_type", "Bearer"),
        }
    except httpx.HTTPError as e:
        logger.error(f"Spotify token refresh failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Failed to refresh Spotify token"
        )
