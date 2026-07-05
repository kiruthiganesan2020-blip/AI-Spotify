from typing import Dict, Any, List, Optional
from loguru import logger
import random

from app.services.spotify_client import SpotifyClient
from app.services.intent_analyzer import IntentAnalyzer


class RecommendationEngine:
    """Generate music recommendations based on user intent."""
    
    def __init__(self):
        self.spotify_client = None
        self.intent_analyzer = IntentAnalyzer()
    
    def set_spotify_client(self, spotify_client: SpotifyClient):
        """Set the Spotify client for API calls."""
        self.spotify_client = spotify_client
    
    async def generate_recommendations(
        self,
        intent: Dict[str, Any],
        limit: int = 20,
        user_access_token: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Generate recommendations based on user intent.
        
        Args:
            intent: Extracted user intent
            limit: Number of recommendations to generate
            user_access_token: Spotify access token for authenticated requests
        
        Returns:
            List of recommended tracks with metadata
        """
        try:
            if not self.spotify_client:
                raise ValueError("Spotify client not set")
            
            if user_access_token:
                self.spotify_client.set_access_token(user_access_token)
            
            # Extract entities from intent
            entities = self.intent_analyzer.extract_entities(intent)
            
            # Resolve artist names to IDs
            if entities.get("seed_artists"):
                artist_ids = await self.spotify_client.resolve_artist_ids(entities["seed_artists"])
                entities["seed_artists"] = artist_ids
            
            # Build audio feature parameters
            target_features = entities.get("target_audio_features", {})
            
            # Adjust parameters based on familiarity preference
            familiarity = intent.get("familiarity", "mixed")
            if familiarity == "novel":
                # Add randomness for novelty
                target_features["popularity"] = random.uniform(0, 50)
            elif familiarity == "familiar":
                target_features["popularity"] = random.uniform(50, 100)
            
            # Get recommendations from Spotify
            tracks = await self.spotify_client.get_recommendations(
                seed_genres=entities.get("seed_genres"),
                seed_artists=entities.get("seed_artists"),
                seed_tracks=entities.get("seed_tracks"),
                limit=limit,
                target_audio_features=target_features if target_features else None
            )
            
            # Process and rank tracks
            processed_tracks = await self._process_tracks(tracks, intent)
            
            # Apply diversity control
            diversified_tracks = self._apply_diversity(processed_tracks, intent)
            
            logger.info(f"Generated {len(diversified_tracks)} recommendations")
            return diversified_tracks
            
        except Exception as e:
            logger.error(f"Recommendation generation error: {e}")
            return []
    
    async def _process_tracks(
        self,
        tracks: List[Dict],
        intent: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Process raw Spotify track data.
        
        Args:
            tracks: Raw track data from Spotify
            intent: User intent for context
        
        Returns:
            Processed track data
        """
        processed = []
        
        for track in tracks:
            try:
                processed_track = {
                    "id": track.get("id"),
                    "uri": track.get("uri"),
                    "name": track.get("name"),
                    "artists": [artist.get("name") for artist in track.get("artists", [])],
                    "artist_ids": [artist.get("id") for artist in track.get("artists", [])],
                    "album": track.get("album", {}).get("name"),
                    "album_art": track.get("album", {}).get("images", [{}])[0].get("url"),
                    "duration_ms": track.get("duration_ms"),
                    "popularity": track.get("popularity"),
                    "preview_url": track.get("preview_url"),
                    "external_url": track.get("external_urls", {}).get("spotify")
                }
                
                # Calculate relevance score
                processed_track["relevance_score"] = self._calculate_relevance(
                    processed_track,
                    intent
                )
                
                processed.append(processed_track)
                
            except Exception as e:
                logger.warning(f"Error processing track: {e}")
                continue
        
        # Sort by relevance
        processed.sort(key=lambda x: x["relevance_score"], reverse=True)
        
        return processed
    
    def _calculate_relevance(self, track: Dict, intent: Dict[str, Any]) -> float:
        """
        Calculate relevance score for a track based on intent.
        
        Args:
            track: Processed track data
            intent: User intent
        
        Returns:
            Relevance score (0-1)
        """
        score = 0.5  # Base score
        
        # Boost for matching genres (would need audio features for accurate matching)
        if intent.get("genres"):
            score += 0.1
        
        # Boost for matching artists
        if intent.get("artists"):
            track_artists = [a.lower() for a in track["artists"]]
            intent_artists = [a.lower() for a in intent["artists"]]
            if any(artist in track_artists for artist in intent_artists):
                score += 0.2
        
        # Adjust based on familiarity preference
        familiarity = intent.get("familiarity", "mixed")
        popularity = track.get("popularity", 50)
        
        if familiarity == "novel":
            # Prefer less popular tracks
            score += (100 - popularity) / 200
        elif familiarity == "familiar":
            # Prefer more popular tracks
            score += popularity / 200
        
        return min(score, 1.0)
    
    def _apply_diversity(
        self,
        tracks: List[Dict],
        intent: Dict[str, Any],
        diversity_factor: float = 0.3
    ) -> List[Dict]:
        """
        Apply diversity control to recommendations.
        
        Args:
            tracks: Processed tracks
            intent: User intent
            diversity_factor: How much to diversify (0-1)
        
        Returns:
            Diversified track list
        """
        if len(tracks) <= 1:
            return tracks
        
        familiarity = intent.get("familiarity", "mixed")
        
        if familiarity == "familiar":
            # Less diversity, keep top relevant tracks
            return tracks
        elif familiarity == "novel":
            # High diversity, mix in lower relevance tracks
            return self._mix_tracks(tracks, diversity_factor)
        else:
            # Balanced diversity
            return self._mix_tracks(tracks, diversity_factor / 2)
    
    def _mix_tracks(self, tracks: List[Dict], diversity_factor: float) -> List[Dict]:
        """Mix high and low relevance tracks for diversity."""
        if len(tracks) <= 2:
            return tracks
        
        # Split into high and low relevance
        mid_point = len(tracks) // 2
        high_relevance = tracks[:mid_point]
        low_relevance = tracks[mid_point:]
        
        # Interleave based on diversity factor
        mixed = []
        num_diverse = int(len(high_relevance) * diversity_factor)
        
        # Add high relevance tracks
        mixed.extend(high_relevance[:len(high_relevance) - num_diverse])
        
        # Add diverse tracks
        mixed.extend(low_relevance[:num_diverse])
        
        # Add remaining high relevance
        mixed.extend(high_relevance[len(high_relevance) - num_diverse:])
        
        return mixed
    
    async def generate_explanation(
        self,
        user_request: str,
        intent: Dict[str, Any],
        recommendations: List[Dict]
    ) -> str:
        """
        Generate an explanation for why these tracks were recommended.
        
        Args:
            user_request: Original user request
            intent: Extracted intent
            recommendations: List of recommended tracks
        
        Returns:
            Explanation text
        """
        try:
            from app.llm.client import get_llm_client
            from app.llm.prompts import PromptBuilder
            
            llm_client = get_llm_client()
            
            # Build explanation prompt
            prompt = PromptBuilder.build_explanation_prompt(
                user_request,
                intent,
                recommendations[:5]  # Use top 5 tracks
            )
            
            # Generate explanation
            explanation = await llm_client.generate(prompt)
            
            return explanation
            
        except Exception as e:
            logger.error(f"Explanation generation error: {e}")
            return "These tracks were selected based on your preferences for mood, activity, and musical style."


# Global recommendation engine instance
recommendation_engine = RecommendationEngine()
