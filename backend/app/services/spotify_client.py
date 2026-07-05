from typing import Dict, Any, List, Optional
from loguru import logger
import httpx

from app.core.config import settings


class SpotifyClient:
    """Client for interacting with Spotify Web API."""
    
    def __init__(self, access_token: Optional[str] = None):
        self.access_token = access_token
        self.api_base_url = settings.SPOTIFY_API_BASE_URL
        self.accounts_url = settings.SPOTIFY_ACCOUNTS_URL
    
    def set_access_token(self, access_token: str):
        """Set the access token for authenticated requests."""
        self.access_token = access_token
    
    async def _request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict] = None,
        params: Optional[Dict] = None,
        require_auth: bool = True
    ) -> Dict[str, Any]:
        """
        Make a request to the Spotify API.
        
        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            endpoint: API endpoint
            data: Request body data
            params: Query parameters
            require_auth: Whether authentication is required
        
        Returns:
            Response data as dictionary
        """
        url = f"{self.api_base_url}{endpoint}"
        headers = {"Content-Type": "application/json"}
        
        if require_auth:
            if not self.access_token:
                raise ValueError("Access token required for authenticated requests")
            headers["Authorization"] = f"Bearer {self.access_token}"
        
        async with httpx.AsyncClient() as client:
            try:
                if method == "GET":
                    response = await client.get(url, headers=headers, params=params)
                elif method == "POST":
                    response = await client.post(url, headers=headers, json=data, params=params)
                elif method == "PUT":
                    response = await client.put(url, headers=headers, json=data, params=params)
                elif method == "DELETE":
                    response = await client.delete(url, headers=headers, params=params)
                else:
                    raise ValueError(f"Unsupported HTTP method: {method}")
                
                response.raise_for_status()
                return response.json()
                
            except httpx.HTTPStatusError as e:
                logger.error(f"Spotify API error: {e.response.status_code} - {e.response.text}")
                raise
            except Exception as e:
                logger.error(f"Spotify request error: {e}")
                raise
    
    async def get_user_profile(self) -> Dict[str, Any]:
        """Get current user's profile."""
        return await self._request("GET", "/me")
    
    async def search(
        self,
        query: str,
        types: List[str] = ["track"],
        limit: int = 10,
        offset: int = 0
    ) -> Dict[str, Any]:
        """
        Search for items on Spotify.
        
        Args:
            query: Search query
            types: Item types to search (track, artist, album, playlist)
            limit: Maximum number of results
            offset: Result offset
        
        Returns:
            Search results
        """
        params = {
            "q": query,
            "type": ",".join(types),
            "limit": limit,
            "offset": offset
        }
        return await self._request("GET", "/search", params=params)
    
    async def get_artist(self, artist_id: str) -> Dict[str, Any]:
        """Get artist information."""
        return await self._request("GET", f"/artists/{artist_id}")
    
    async def get_artist_top_tracks(self, artist_id: str, country: str = "US") -> List[Dict]:
        """Get an artist's top tracks."""
        params = {"market": country}
        result = await self._request("GET", f"/artists/{artist_id}/top-tracks", params=params)
        return result.get("tracks", [])
    
    async def get_audio_features(self, track_ids: List[str]) -> List[Dict]:
        """
        Get audio features for multiple tracks.
        
        Args:
            track_ids: List of Spotify track IDs
        
        Returns:
            List of audio feature objects
        """
        params = {"ids": ",".join(track_ids)}
        result = await self._request("GET", "/audio-features", params=params)
        return result.get("audio_features", [])
    
    async def get_recommendations(
        self,
        seed_genres: Optional[List[str]] = None,
        seed_artists: Optional[List[str]] = None,
        seed_tracks: Optional[List[str]] = None,
        limit: int = 20,
        target_audio_features: Optional[Dict[str, float]] = None,
        min_audio_features: Optional[Dict[str, float]] = None,
        max_audio_features: Optional[Dict[str, float]] = None
    ) -> List[Dict]:
        """
        Get track recommendations based on seeds.
        
        Args:
            seed_genres: List of genre seeds
            seed_artists: List of artist IDs
            seed_tracks: List of track IDs
            limit: Number of recommendations
            target_audio_features: Target audio feature values
            min_audio_features: Minimum audio feature values
            max_audio_features: Maximum audio feature values
        
        Returns:
            List of recommended tracks
        """
        params = {"limit": limit}
        
        if seed_genres:
            params["seed_genres"] = ",".join(seed_genres[:5])  # Max 5 seeds
        if seed_artists:
            params["seed_artists"] = ",".join(seed_artists[:5])
        if seed_tracks:
            params["seed_tracks"] = ",".join(seed_tracks[:5])
        
        # Audio feature parameters
        audio_feature_params = [
            ("target_", target_audio_features),
            ("min_", min_audio_features),
            ("max_", max_audio_features)
        ]
        
        for prefix, features in audio_feature_params:
            if features:
                for key, value in features.items():
                    params[f"{prefix}{key}"] = value
        
        result = await self._request("GET", "/recommendations", params=params)
        return result.get("tracks", [])
    
    async def create_playlist(
        self,
        user_id: str,
        name: str,
        description: Optional[str] = None,
        public: bool = False
    ) -> Dict[str, Any]:
        """
        Create a playlist for a user.
        
        Args:
            user_id: Spotify user ID
            name: Playlist name
            description: Playlist description
            public: Whether playlist is public
        
        Returns:
            Created playlist object
        """
        data = {
            "name": name,
            "public": public
        }
        if description:
            data["description"] = description
        
        return await self._request("POST", f"/users/{user_id}/playlists", data=data)
    
    async def add_tracks_to_playlist(
        self,
        playlist_id: str,
        track_uris: List[str],
        position: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Add tracks to a playlist.
        
        Args:
            playlist_id: Spotify playlist ID
            track_uris: List of track URIs
            position: Position to insert tracks
        
        Returns:
            Response with snapshot ID
        """
        data = {"uris": track_uris}
        if position is not None:
            data["position"] = position
        
        return await self._request("POST", f"/playlists/{playlist_id}/tracks", data=data)
    
    async def resolve_artist_id(self, artist_name: str) -> Optional[str]:
        """
        Search for an artist and return their Spotify ID.
        
        Args:
            artist_name: Name of the artist
        
        Returns:
            Artist ID or None if not found
        """
        try:
            result = await self.search(artist_name, types=["artist"], limit=1)
            artists = result.get("artists", {}).get("items", [])
            if artists:
                return artists[0]["id"]
        except Exception as e:
            logger.error(f"Error resolving artist ID: {e}")
        
        return None
    
    async def resolve_artist_ids(self, artist_names: List[str]) -> List[str]:
        """
        Resolve multiple artist names to Spotify IDs.
        
        Args:
            artist_names: List of artist names
        
        Returns:
            List of artist IDs
        """
        artist_ids = []
        for artist_name in artist_names:
            artist_id = await self.resolve_artist_id(artist_name)
            if artist_id:
                artist_ids.append(artist_id)
        
        return artist_ids
