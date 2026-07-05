from typing import Dict, Any, List, Optional
from loguru import logger
from enum import Enum

from app.services.spotify_client import SpotifyClient
from app.services.apple_music_client import get_apple_music_client
from app.services.youtube_music_client import get_youtube_music_client


class MusicPlatform(Enum):
    """Supported music platforms."""
    SPOTIFY = "spotify"
    APPLE_MUSIC = "apple_music"
    YOUTUBE_MUSIC = "youtube_music"


class CrossPlatformSync:
    """Synchronize playlists and recommendations across platforms."""
    
    def __init__(self):
        self.spotify_client = SpotifyClient()
        self.apple_music_client = get_apple_music_client()
        self.youtube_music_client = get_youtube_music_client()
    
    async def sync_playlist_to_platform(
        self,
        playlist_data: Dict[str, Any],
        target_platform: MusicPlatform,
        source_platform: MusicPlatform = MusicPlatform.SPOTIFY
    ) -> Optional[Dict[str, Any]]:
        """
        Sync a playlist to a target platform.
        
        Args:
            playlist_data: Playlist data from source platform
            target_platform: Target platform
            source_platform: Source platform
        
        Returns:
            Created playlist data on target platform
        """
        try:
            # Extract playlist info
            name = playlist_data.get("name", "Cross-platform Playlist")
            description = playlist_data.get("description", "")
            tracks = playlist_data.get("tracks", [])
            
            # Convert tracks to target platform format
            converted_tracks = await self._convert_tracks(
                tracks,
                source_platform,
                target_platform
            )
            
            # Create playlist on target platform
            if target_platform == MusicPlatform.APPLE_MUSIC:
                if self.apple_music_client:
                    track_ids = [track.get("id") for track in converted_tracks if track.get("id")]
                    return await self.apple_music_client.create_playlist(
                        name,
                        description,
                        track_ids
                    )
            
            elif target_platform == MusicPlatform.YOUTUBE_MUSIC:
                if self.youtube_music_client:
                    video_ids = [track.get("id") for track in converted_tracks if track.get("id")]
                    return await self.youtube_music_client.create_playlist(
                        name,
                        description,
                        video_ids
                    )
            
            elif target_platform == MusicPlatform.SPOTIFY:
                track_uris = [track.get("uri") for track in converted_tracks if track.get("uri")]
                return await self.spotify_client.create_playlist(
                    name,
                    track_uris,
                    description
                )
            
            logger.warning(f"Target platform {target_platform} not available")
            return None
            
        except Exception as e:
            logger.error(f"Error syncing playlist to {target_platform}: {e}")
            return None
    
    async def _convert_tracks(
        self,
        tracks: List[Dict[str, Any]],
        source_platform: MusicPlatform,
        target_platform: MusicPlatform
    ) -> List[Dict[str, Any]]:
        """
        Convert tracks from source to target platform.
        
        Args:
            tracks: List of tracks from source platform
            source_platform: Source platform
            target_platform: Target platform
        
        Returns:
            List of converted tracks
        """
        converted = []
        
        for track in tracks:
            converted_track = await self._convert_single_track(
                track,
                source_platform,
                target_platform
            )
            if converted_track:
                converted.append(converted_track)
        
        return converted
    
    async def _convert_single_track(
        self,
        track: Dict[str, Any],
        source_platform: MusicPlatform,
        target_platform: MusicPlatform
    ) -> Optional[Dict[str, Any]]:
        """
        Convert a single track between platforms.
        
        Args:
            track: Track data from source platform
            source_platform: Source platform
            target_platform: Target platform
        
        Returns:
            Converted track data
        """
        try:
            if source_platform == MusicPlatform.SPOTIFY:
                if target_platform == MusicPlatform.APPLE_MUSIC:
                    if self.apple_music_client:
                        search_data = self.apple_music_client.convert_spotify_to_apple_music(track)
                        if search_data:
                            results = await self.apple_music_client.search(search_data["query"])
                            if results and results.get("data"):
                                top_result = results["data"]["results"]["songs"]["data"][0]
                                return {
                                    "id": top_result["id"],
                                    "name": top_result["attributes"]["name"],
                                    "artists": [a["attributes"]["name"] for a in top_result["attributes"]["artistUrl"]],
                                    "uri": f"apple_music:track:{top_result['id']}"
                                }
                
                elif target_platform == MusicPlatform.YOUTUBE_MUSIC:
                    if self.youtube_music_client:
                        search_data = self.youtube_music_client.convert_spotify_to_youtube_music(track)
                        if search_data:
                            results = await self.youtube_music_client.search(search_data["query"])
                            if results and results.get("items"):
                                top_result = results["items"][0]
                                return {
                                    "id": top_result["id"]["videoId"],
                                    "name": top_result["snippet"]["title"],
                                    "artists": [top_result["snippet"]["channelTitle"]],
                                    "uri": f"youtube:video:{top_result['id']['videoId']}"
                                }
            
            # Add more conversion paths as needed
            
            return None
            
        except Exception as e:
            logger.error(f"Error converting track: {e}")
            return None
    
    async def sync_recommendations(
        self,
        recommendations: List[Dict[str, Any]],
        target_platforms: List[MusicPlatform]
    ) -> Dict[MusicPlatform, List[Dict[str, Any]]]:
        """
        Sync recommendations to multiple platforms.
        
        Args:
            recommendations: List of recommended tracks (from Spotify)
            target_platforms: List of target platforms
        
        Returns:
            Dictionary of platform to converted recommendations
        """
        synced = {}
        
        for platform in target_platforms:
            converted = []
            for track in recommendations:
                converted_track = await self._convert_single_track(
                    track,
                    MusicPlatform.SPOTIFY,
                    platform
                )
                if converted_track:
                    converted.append(converted_track)
            
            synced[platform] = converted
        
        logger.info(f"Synced recommendations to {len(synced)} platforms")
        return synced
    
    def get_platform_availability(self) -> Dict[MusicPlatform, bool]:
        """
        Check which platforms are available.
        
        Returns:
            Dictionary of platform to availability status
        """
        return {
            MusicPlatform.SPOTIFY: True,  # Always available
            MusicPlatform.APPLE_MUSIC: self.apple_music_client is not None,
            MusicPlatform.YOUTUBE_MUSIC: self.youtube_music_client is not None
        }
    
    async def get_unified_library(
        self,
        user_id: str
    ) -> Dict[MusicPlatform, List[Dict[str, Any]]]:
        """
        Get unified library view across all platforms.
        
        Args:
            user_id: User ID
        
        Returns:
            Dictionary of platform to library tracks
        """
        unified = {}
        
        # Get Spotify library
        try:
            spotify_library = await self.spotify_client.get_user_library()
            unified[MusicPlatform.SPOTIFY] = spotify_library or []
        except Exception as e:
            logger.error(f"Error getting Spotify library: {e}")
            unified[MusicPlatform.SPOTIFY] = []
        
        # Get Apple Music library
        if self.apple_music_client:
            try:
                apple_library = await self.apple_music_client.get_user_library()
                unified[MusicPlatform.APPLE_MUSIC] = apple_library or []
            except Exception as e:
                logger.error(f"Error getting Apple Music library: {e}")
                unified[MusicPlatform.APPLE_MUSIC] = []
        
        # YouTube Music doesn't have a direct library API
        # Would need to use user's playlists
        
        return unified


# Global cross-platform sync instance
cross_platform_sync = CrossPlatformSync()
