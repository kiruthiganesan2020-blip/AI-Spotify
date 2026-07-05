from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from loguru import logger
from typing import List, Optional
import hashlib

from app.core.security import get_current_user
from app.core.config import settings
from app.services.spotify_client import SpotifyClient

router = APIRouter()

DEMO_PLAYLISTS = {}


class CreatePlaylistRequest(BaseModel):
    name: str
    track_uris: List[str]
    description: Optional[str] = None
    tracks: Optional[List[dict]] = None
    spotify_access_token: Optional[str] = None


class PlaylistResponse(BaseModel):
    playlist_id: str
    url: str
    name: str
    track_count: int = 0
    tracks: List[dict] = []
    demo: bool = False


@router.post("/", response_model=PlaylistResponse)
async def create_playlist(
    request: CreatePlaylistRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Create a Spotify playlist from recommendations.
    """
    try:
        logger.info(f"Playlist creation request from user {current_user['user_id']}")

        if settings.ENVIRONMENT.lower() != "production" and current_user.get("demo"):
            source = "|".join(request.track_uris) or request.name
            playlist_id = f"demo-{hashlib.sha1(source.encode('utf-8')).hexdigest()[:10]}"
            tracks = request.tracks or [
                {"uri": uri, "name": f"Demo track {index}", "artists": ["Demo Artist"]}
                for index, uri in enumerate(request.track_uris, start=1)
            ]
            DEMO_PLAYLISTS[playlist_id] = {
                "name": request.name,
                "description": request.description,
                "track_uris": request.track_uris,
                "tracks": tracks,
                "user_id": current_user["user_id"],
            }

            return PlaylistResponse(
                playlist_id=playlist_id,
                url="",
                name=request.name,
                track_count=len(tracks),
                tracks=tracks,
                demo=True,
            )
        
        if not request.spotify_access_token:
            raise HTTPException(
                status_code=400,
                detail="Spotify access token is required to create a real playlist"
            )

        spotify_client = SpotifyClient(request.spotify_access_token)
        spotify_user_id = current_user.get("spotify_id") or current_user["user_id"]
        playlist = await spotify_client.create_playlist(
            user_id=spotify_user_id,
            name=request.name,
            description=request.description,
            public=False,
        )

        if request.track_uris:
            await spotify_client.add_tracks_to_playlist(
                playlist_id=playlist["id"],
                track_uris=request.track_uris,
            )

        return PlaylistResponse(
            playlist_id=playlist["id"],
            url=playlist.get("external_urls", {}).get("spotify", ""),
            name=playlist.get("name", request.name),
            track_count=len(request.track_uris),
            tracks=request.tracks or [],
        )
        
    except Exception as e:
        logger.error(f"Playlist creation error: {e}")
        raise HTTPException(status_code=500, detail="Failed to create playlist")
