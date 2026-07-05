from typing import Dict, Any, List, Optional
from loguru import logger
import httpx
import jwt
import time


class AppleMusicClient:
    """Client for Apple Music API integration."""
    
    def __init__(self, team_id: str, key_id: str, private_key: str):
        self.team_id = team_id
        self.key_id = key_id
        self.private_key = private_key
        self.base_url = "https://api.music.apple.com/v1"
        self.developer_token = None
        self.developer_token_expiry = None
    
    def _generate_developer_token(self) -> str:
        """
        Generate JWT developer token for Apple Music API.
        
        Returns:
            JWT token
        """
        now = int(time.time())
        expiry = now + 1800  # 30 minutes
        
        payload = {
            "iss": self.team_id,
            "iat": now,
            "exp": expiry
        }
        
        headers = {
            "alg": "ES256",
            "kid": self.key_id
        }
        
        token = jwt.encode(payload, self.private_key, algorithm="ES256", headers=headers)
        self.developer_token = token
        self.developer_token_expiry = expiry
        
        return token
    
    def _get_auth_headers(self) -> Dict[str, str]:
        """Get authorization headers for API requests."""
        if not self.developer_token or time.time() >= self.developer_token_expiry:
            self._generate_developer_token()
        
        return {
            "Authorization": f"Bearer {self.developer_token}",
            "Content-Type": "application/json"
        }
    
    async def search(
        self,
        query: str,
        limit: int = 20,
        types: List[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Search for music on Apple Music.
        
        Args:
            query: Search query
            limit: Number of results
            types: Types to search (songs, albums, artists, playlists)
        
        Returns:
            Search results
        """
        if types is None:
            types = ["songs"]
        
        try:
            params = {
                "term": query,
                "limit": limit,
                "types": ",".join(types)
            }
            
            headers = self._get_auth_headers()
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/catalog/{self.team_id}/search",
                    params=params,
                    headers=headers
                )
                response.raise_for_status()
                return response.json()
                
        except Exception as e:
            logger.error(f"Error searching Apple Music: {e}")
            return None
    
    async def get_recommendations(
        self,
        limit: int = 20
    ) -> Optional[Dict[str, Any]]:
        """
        Get personalized recommendations from Apple Music.
        
        Args:
            limit: Number of recommendations
        
        Returns:
            Recommendations
        """
        try:
            params = {"limit": limit}
            headers = self._get_auth_headers()
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/me/recommendations",
                    params=params,
                    headers=headers
                )
                response.raise_for_status()
                return response.json()
                
        except Exception as e:
            logger.error(f"Error getting Apple Music recommendations: {e}")
            return None
    
    async def create_playlist(
        self,
        name: str,
        description: str = "",
        track_ids: List[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Create a playlist on Apple Music.
        
        Args:
            name: Playlist name
            description: Playlist description
            track_ids: List of track IDs to add
        
        Returns:
            Created playlist data
        """
        try:
            headers = self._get_auth_headers()
            
            data = {
                "attributes": {
                    "name": name,
                    "description": description
                }
            }
            
            async with httpx.AsyncClient() as client:
                # Create playlist
                response = await client.post(
                    f"{self.base_url}/me/library/playlists",
                    json=data,
                    headers=headers
                )
                response.raise_for_status()
                playlist_data = response.json()
                
                # Add tracks if provided
                if track_ids:
                    playlist_id = playlist_data["data"][0]["id"]
                    await self.add_tracks_to_playlist(playlist_id, track_ids)
                
                return playlist_data
                
        except Exception as e:
            logger.error(f"Error creating Apple Music playlist: {e}")
            return None
    
    async def add_tracks_to_playlist(
        self,
        playlist_id: str,
        track_ids: List[str]
    ) -> bool:
        """
        Add tracks to a playlist.
        
        Args:
            playlist_id: Playlist ID
            track_ids: List of track IDs
        
        Returns:
            Success status
        """
        try:
            headers = self._get_auth_headers()
            
            data = {
                "data": [{"id": track_id, "type": "songs"} for track_id in track_ids]
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/me/library/playlists/{playlist_id}/tracks",
                    json=data,
                    headers=headers
                )
                response.raise_for_status()
                return True
                
        except Exception as e:
            logger.error(f"Error adding tracks to Apple Music playlist: {e}")
            return False
    
    async def get_user_library(self) -> Optional[Dict[str, Any]]:
        """
        Get user's Apple Music library.
        
        Returns:
            Library data
        """
        try:
            headers = self._get_auth_headers()
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/me/library",
                    headers=headers
                )
                response.raise_for_status()
                return response.json()
                
        except Exception as e:
            logger.error(f"Error getting Apple Music library: {e}")
            return None
    
    def convert_spotify_to_apple_music(
        self,
        spotify_track: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Convert Spotify track data to Apple Music format.
        
        Args:
            spotify_track: Spotify track data
        
        Returns:
            Apple Music track search query
        """
        try:
            # Extract track info
            track_name = spotify_track.get("name", "")
            artists = spotify_track.get("artists", [])
            artist_name = artists[0].get("name", "") if artists else ""
            album_name = spotify_track.get("album", {}).get("name", "")
            
            # Build search query
            search_query = f"{track_name} {artist_name}"
            
            return {
                "query": search_query,
                "original_track": spotify_track
            }
            
        except Exception as e:
            logger.error(f"Error converting Spotify to Apple Music: {e}")
            return None


# Global Apple Music client instance (initialized with credentials)
apple_music_client = None


def get_apple_music_client() -> Optional[AppleMusicClient]:
    """Get or initialize Apple Music client."""
    global apple_music_client
    
    if apple_music_client is None:
        # Credentials would come from config
        team_id = None  # From config
        key_id = None  # From config
        private_key = None  # From config
        
        if team_id and key_id and private_key:
            apple_music_client = AppleMusicClient(team_id, key_id, private_key)
    
    return apple_music_client
