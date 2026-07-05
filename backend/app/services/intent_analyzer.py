from typing import Dict, Any, Optional
from loguru import logger

from app.llm.client import get_llm_client
from app.llm.prompts import PromptBuilder, INTENT_EXAMPLES
from app.llm.parser import ResponseParser
from app.llm.cache import llm_cache


class IntentAnalyzer:
    """Analyze user messages to extract music discovery intent."""
    
    def __init__(self):
        self.llm_client = get_llm_client()
        self.parser = ResponseParser()
    
    async def analyze_intent(
        self,
        user_message: str,
        context: Optional[Dict[str, Any]] = None,
        use_cache: bool = True
    ) -> Dict[str, Any]:
        """
        Analyze user message to extract intent.
        
        Args:
            user_message: The user's natural language message
            context: Current conversation context
            use_cache: Whether to use cached responses
        
        Returns:
            Dictionary containing extracted intent
        """
        try:
            # Sanitize input
            sanitized_message = self.parser.sanitize_input(user_message)
            
            # Build prompt
            prompt = PromptBuilder.build_intent_extraction_prompt(sanitized_message, context)
            
            # Add few-shot examples
            prompt = PromptBuilder.add_few_shot_examples(prompt, INTENT_EXAMPLES)
            
            # Check cache
            if use_cache:
                cached = await llm_cache.get(prompt)
                if cached:
                    logger.info("Using cached intent analysis")
                    return self.parser.extract_intent(cached)
            
            # Generate response from LLM
            response = await self.llm_client.generate(prompt)
            
            # Cache the response
            if use_cache:
                await llm_cache.set(prompt, response)
            
            # Parse and validate intent
            intent = self.parser.extract_intent(response)
            
            if not self.parser.validate_intent(intent):
                logger.warning("Intent validation failed, using defaults")
                intent = self._get_default_intent()
            
            logger.info(f"Intent extracted: {intent}")
            return intent
            
        except Exception as e:
            logger.error(f"Intent analysis error: {e}")
            return self._get_default_intent()
    
    def _get_default_intent(self) -> Dict[str, Any]:
        """Return default intent when analysis fails."""
        return {
            "mood": None,
            "activity": None,
            "genres": [],
            "artists": [],
            "energy_level": None,
            "familiarity": "mixed",
            "tempo": None,
            "primary_goal": "general_exploration",
            "clarification_needed": True,
            "clarification_questions": [
                "Could you tell me more about what kind of music you're looking for?",
                "What's your current mood or activity?"
            ]
        }
    
    def extract_entities(self, intent: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract entities from intent for Spotify API.
        
        Returns:
            Dictionary with Spotify-compatible parameters
        """
        entities = {
            "seed_genres": [],
            "seed_artists": [],
            "seed_tracks": [],
            "target_audio_features": {}
        }
        
        # Map genres to Spotify seeds
        if intent.get("genres"):
            entities["seed_genres"] = self._map_genres_to_spotify(intent["genres"])
        
        # Artists will be resolved to Spotify IDs later
        if intent.get("artists"):
            entities["seed_artists"] = intent["artists"]
        
        # Map energy level to audio features
        if intent.get("energy_level"):
            entities["target_audio_features"].update(
                self._map_energy_to_audio_features(intent["energy_level"])
            )
        
        # Map tempo to audio features
        if intent.get("tempo"):
            entities["target_audio_features"].update(
                self._map_tempo_to_audio_features(intent["tempo"])
            )
        
        return entities
    
    def _map_genres_to_spotify(self, genres: list) -> list:
        """Map user-described genres to Spotify genre seeds."""
        genre_mapping = {
            "indie": "indie",
            "rock": "rock",
            "pop": "pop",
            "electronic": "electronic",
            "edm": "edm",
            "hip-hop": "hip-hop",
            "rap": "hip-hop",
            "classical": "classical",
            "jazz": "jazz",
            "blues": "blues",
            "country": "country",
            "folk": "folk",
            "r&b": "r-n-b",
            "soul": "soul",
            "metal": "metal",
            "punk": "punk",
            "ambient": "ambient",
            "chill": "chill",
            "house": "house",
            "techno": "techno",
            "reggae": "reggae",
            "latin": "latin",
            "k-pop": "k-pop"
        }
        
        spotify_genres = []
        for genre in genres:
            genre_lower = genre.lower()
            if genre_lower in genre_mapping:
                spotify_genres.append(genre_mapping[genre_lower])
            else:
                # Try partial match
                for key, value in genre_mapping.items():
                    if key in genre_lower or genre_lower in key:
                        spotify_genres.append(value)
                        break
        
        return spotify_genres
    
    def _map_energy_to_audio_features(self, energy_level: str) -> Dict[str, float]:
        """Map energy level to Spotify audio features."""
        energy_mapping = {
            "low": {
                "energy": 0.3,
                "valence": 0.4,
                "danceability": 0.4
            },
            "medium": {
                "energy": 0.5,
                "valence": 0.5,
                "danceability": 0.5
            },
            "high": {
                "energy": 0.8,
                "valence": 0.7,
                "danceability": 0.7
            }
        }
        
        return energy_mapping.get(energy_level.lower(), {})
    
    def _map_tempo_to_audio_features(self, tempo: str) -> Dict[str, float]:
        """Map tempo to Spotify audio features."""
        tempo_mapping = {
            "slow": {
                "target_tempo_min": 60,
                "target_tempo_max": 100
            },
            "medium": {
                "target_tempo_min": 100,
                "target_tempo_max": 140
            },
            "fast": {
                "target_tempo_min": 140,
                "target_tempo_max": 180
            }
        }
        
        return tempo_mapping.get(tempo.lower(), {})
    
    def get_clarification_questions(self, intent: Dict[str, Any]) -> list:
        """Get clarification questions based on missing information."""
        questions = []
        
        if not intent.get("mood"):
            questions.append("What mood are you in right now?")
        
        if not intent.get("activity"):
            questions.append("What are you doing while listening?")
        
        if not intent.get("genres") and not intent.get("artists"):
            questions.append("Do you have any favorite genres or artists?")
        
        if intent.get("clarification_needed"):
            questions.extend(intent.get("clarification_questions", []))
        
        return questions[:3]  # Limit to 3 questions


# Global intent analyzer instance
intent_analyzer = IntentAnalyzer()
