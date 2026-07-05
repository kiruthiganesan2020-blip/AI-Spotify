from typing import Dict, Any, List, Optional
from loguru import logger
import httpx


class YouTubeMusicClient:
    """Client for YouTube Music API integration."""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://www.googleapis.com/youtube/v3"
    
    async def search(
        self,
        query: str,
        limit: int = 20
    ) -> Optional[Dict[str, Any]]:
        """
        Search for music on YouTube Music.
        
        Args:
            query: Search query
            limit: Number of results
        
        Returns:
            Search results
        """
        try:
            params = {
                "part": "snippet",
                "q": query,
                "type": "video",
                "maxResults": limit,
                "videoCategoryId": "10",  # Music category
                "key": self.api_key
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/search",
                    params=params
                )
                response.raise_for_status()
                return response.json()
                
        except Exception as e:
            logger.error(f"Error searching YouTube Music: {e}")
            return None
    
    async def get_video_details(
        self,
        video_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get details for a video.
        
        Args:
            video_id: YouTube video ID
        
        Returns:
            Video details
        """
        try:
            params = {
                "part": "snippet,contentDetails",
                "id": video_id,
                "key": self.api_key
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/videos",
                    params=params
                )
                response.raise_for_status()
                return response.json()
                
        except Exception as e:
            logger.error(f"Error getting YouTube video details: {e}")
            return None
    
    async def create_playlist(
        self,
        title: str,
        description: str = "",
        video_ids: List[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Create a playlist on YouTube.
        
        Args:
            title: Playlist title
            description: Playlist description
            video_ids: List of video IDs to add
        
        Returns:
            Created playlist data
        """
        try:
            params = {"part": "snippet", "key": self.api_key}
            
            data = {
                "snippet": {
                    "title": title,
                    "description": description
                }
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/playlists",
                    params=params,
                    json=data
                )
                response.raise_for_status()
                playlist_data = response.json()
                
                # Add videos if provided
                if video_ids:
                    playlist_id = playlist_data["id"]
                    await self.add_videos_to_playlist(playlist_id, video_ids)
                
                return playlist_data
                
        except Exception as e:
            logger.error(f"Error creating YouTube playlist: {e}")
            return None
    
    async def add_videos_to_playlist(
        self,
        playlist_id: str,
        video_ids: List[str]
    ) -> bool:
        """
        Add videos to a playlist.
        
        Args:
            playlist_id: Playlist ID
            video_ids: List of video IDs
        
        Returns:
            Success status
        """
        try:
            for video_id in video_ids:
                params = {
                    "part": "snippet",
                    "key": self.api_key
                }
                
                data = {
                    "snippet": {
                        "playlistId": playlist_id,
                        "resourceId": {
                            "kind": "youtube#video",
                            "videoId": video_id
                        }
                    }
                }
                
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        f"{self.base_url}/playlistItems",
                        params=params,
                        json=data
                    )
                    response.raise_for_status()
            
            return True
                
        except Exception as e:
            logger.error(f"Error adding videos to YouTube playlist: {e}")
            return False
    
    async def get_music_recommendations(
        self,
        limit: int = 20
    ) -> Optional[Dict[str, Any]]:
        """
        Get music recommendations (using trending music videos).
        
        Args:
            limit: Number of recommendations
        
        Returns:
            Recommendations
        """
        try:
            params = {
                "part": "snippet,contentDetails,statistics",
                "chart": "mostPopular",
                "videoCategoryId": "10",  # Music category
                "maxResults": limit,
                "key": self.api_key
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/videos",
                    params=params
                )
                response.raise_for_status()
                return response.json()
                
        except Exception as e:
            logger.error(f"Error getting YouTube Music recommendations: {e}")
            return None
    
    def convert_spotify_to_youtube_music(
        self,
        spotify_track: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Convert Spotify track data to YouTube Music format.
        
        Args:
            spotify_track: Spotify track data
        
        Returns:
            YouTube Music search query
        """
        try:
            # Extract track info
            track_name = spotify_track.get("name", "")
            artists = spotify_track.get("artists", [])
            artist_name = artists[0].get("name", "") if artists else ""
            album_name = spotify_track.get("album", {}).get("name", "")
            
            # Build search query optimized for YouTube
            search_query = f"{artist_name} - {track_name} (Official Audio)"
            
            return {
                "query": search_query,
                "original_track": spotify_track
            }
            
        except Exception as e:
            logger.error(f"Error converting Spotify to YouTube Music: {e}")
            return None
    
    def get_audio_features_from_video(
        self,
        video_id: str
    ) -> Optional[Dict[str, float]]:
        """
        Extract audio features from YouTube video (placeholder).
        
        Note: This would require audio processing or third-party service.
        
        Args:
            video_id: YouTube video ID
        
        Returns:
            Audio features
        """
        # This would require audio analysis
        # Placeholder implementation
        return {
            "energy": 0.5,
            "valence": 0.5,
            "tempo": 120.0,
            "danceability": 0.5
        }


# Global YouTube Music client instance (initialized with credentials)
youtube_music_client = None


def get_youtube_music_client() -> Optional[YouTubeMusicClient]:
    """Get or initialize YouTube Music client."""
    global youtube_music_client
    
    if youtube_music_client is None:
        # API key would come from config
        api_key = None  # From config
        
        if api_key:
            youtube_music_client = YouTubeMusicClient(api_key)
    
    return youtube_music_client
