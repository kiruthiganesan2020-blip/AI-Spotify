from typing import Dict, Any, List, Optional
from loguru import logger
from collections import defaultdict


class MoodDetector:
    """Detect mood patterns from listening history and feedback."""
    
    def __init__(self):
        self.mood_keywords = {
            "happy": [
                "happy", "joy", "upbeat", "cheerful", "positive", "energetic",
                "party", "dance", "celebration", "fun", "excited"
            ],
            "sad": [
                "sad", "melancholic", "depressed", "emotional", "tearful",
                "heartbreak", "lonely", "grief", "sorrow", "blue"
            ],
            "calm": [
                "calm", "relaxed", "peaceful", "serene", "tranquil",
                "chill", "mellow", "soothing", "gentle", "quiet"
            ],
            "energetic": [
                "energetic", "pumped", "hyped", "intense", "powerful",
                "strong", "dynamic", "vigorous", "lively", "spirited"
            ],
            "focused": [
                "focused", "concentrated", "studious", "productive",
                "working", "studying", "determined", "motivated"
            ],
            "romantic": [
                "romantic", "love", "intimate", "passionate", "tender",
                "affectionate", "sentimental", "loving"
            ],
            "nostalgic": [
                "nostalgic", "memories", "past", "retro", "classic",
                "old school", "throwback", "reminiscent"
            ]
        }
        
        self.audio_feature_moods = {
            "happy": {"valence": (0.7, 1.0), "energy": (0.6, 1.0)},
            "sad": {"valence": (0.0, 0.3), "energy": (0.0, 0.5)},
            "calm": {"valence": (0.4, 0.7), "energy": (0.0, 0.4)},
            "energetic": {"valence": (0.5, 1.0), "energy": (0.7, 1.0)},
            "focused": {"valence": (0.4, 0.6), "energy": (0.5, 0.7)},
            "romantic": {"valence": (0.5, 0.8), "energy": (0.3, 0.6)},
            "nostalgic": {"valence": (0.3, 0.6), "energy": (0.3, 0.6)}
        }
    
    def detect_mood_from_text(self, text: str) -> Optional[str]:
        """
        Detect mood from text input.
        
        Args:
            text: User's text input
        
        Returns:
            Detected mood or None
        """
        text_lower = text.lower()
        mood_scores = defaultdict(int)
        
        for mood, keywords in self.mood_keywords.items():
            for keyword in keywords:
                if keyword in text_lower:
                    mood_scores[mood] += 1
        
        if mood_scores:
            # Return mood with highest score
            detected_mood = max(mood_scores.items(), key=lambda x: x[1])[0]
            logger.info(f"Detected mood from text: {detected_mood}")
            return detected_mood
        
        return None
    
    def detect_mood_from_audio_features(
        self,
        audio_features: Dict[str, float]
    ) -> Optional[str]:
        """
        Detect mood from audio features.
        
        Args:
            audio_features: Dictionary of audio features (valence, energy, etc.)
        
        Returns:
            Detected mood or None
        """
        valence = audio_features.get("valence", 0.5)
        energy = audio_features.get("energy", 0.5)
        
        mood_scores = {}
        
        for mood, ranges in self.audio_feature_moods.items():
            valence_range, energy_range = ranges["valence"], ranges["energy"]
            
            # Check if features fall within mood ranges
            valence_match = valence_range[0] <= valence <= valence_range[1]
            energy_match = energy_range[0] <= energy <= energy_range[1]
            
            if valence_match and energy_match:
                mood_scores[mood] = 2
            elif valence_match or energy_match:
                mood_scores[mood] = 1
        
        if mood_scores:
            detected_mood = max(mood_scores.items(), key=lambda x: x[1])[0]
            logger.info(f"Detected mood from audio features: {detected_mood}")
            return detected_mood
        
        return None
    
    def detect_mood_from_listening_history(
        self,
        listening_history: List[Dict[str, Any]]
    ) -> Dict[str, float]:
        """
        Detect mood patterns from listening history.
        
        Args:
            listening_history: List of tracks with audio features
        
        Returns:
            Dictionary of mood probabilities
        """
        mood_counts = defaultdict(int)
        total_tracks = len(listening_history)
        
        if total_tracks == 0:
            return {}
        
        for track in listening_history:
            audio_features = track.get("audio_features", {})
            mood = self.detect_mood_from_audio_features(audio_features)
            if mood:
                mood_counts[mood] += 1
        
        # Calculate probabilities
        mood_probabilities = {
            mood: count / total_tracks
            for mood, count in mood_counts.items()
        }
        
        logger.info(f"Mood probabilities from history: {mood_probabilities}")
        return mood_probabilities
    
    def get_mood_transition(
        self,
        current_mood: str,
        target_activity: str
    ) -> str:
        """
        Suggest mood transition based on activity.
        
        Args:
            current_mood: Current mood
            target_activity: Target activity
        
        Returns:
            Suggested mood
        """
        activity_mood_map = {
            "studying": "focused",
            "working": "focused",
            "exercising": "energetic",
            "running": "energetic",
            "commuting": "calm",
            "relaxing": "calm",
            "sleeping": "calm",
            "partying": "happy",
            "socializing": "happy",
            "dating": "romantic",
            "meditating": "calm"
        }
        
        suggested_mood = activity_mood_map.get(target_activity, current_mood)
        
        logger.info(f"Mood transition: {current_mood} -> {suggested_mood} (activity: {target_activity})")
        return suggested_mood
    
    def get_complementary_moods(self, mood: str) -> List[str]:
        """
        Get complementary moods that pair well with the given mood.
        
        Args:
            mood: Current mood
        
        Returns:
            List of complementary moods
        """
        complementary_map = {
            "happy": ["energetic", "upbeat"],
            "sad": ["calm", "nostalgic"],
            "calm": ["focused", "romantic"],
            "energetic": ["happy", "focused"],
            "focused": ["calm", "energetic"],
            "romantic": ["calm", "nostalgic"],
            "nostalgic": ["sad", "calm"]
        }
        
        return complementary_map.get(mood, [])


# Global mood detector instance
mood_detector = MoodDetector()
