from typing import Dict, Any, List, Optional
from loguru import logger
from collections import defaultdict

from app.services.mood_detector import mood_detector
from app.services.sentiment_analyzer import sentiment_analyzer


class EmotionEngine:
    """Engine for emotion-based music recommendations."""
    
    def __init__(self):
        self.mood_detector = mood_detector
        self.sentiment_analyzer = sentiment_analyzer
        
        # Emotion to music feature mappings
        self.emotion_audio_features = {
            "joy": {
                "valence": (0.7, 1.0),
                "energy": (0.6, 1.0),
                "danceability": (0.6, 1.0)
            },
            "sadness": {
                "valence": (0.0, 0.3),
                "energy": (0.0, 0.5),
                "acousticness": (0.5, 1.0)
            },
            "anger": {
                "valence": (0.3, 0.6),
                "energy": (0.7, 1.0),
                "tempo": (120, 180)
            },
            "fear": {
                "valence": (0.2, 0.5),
                "energy": (0.5, 0.8),
                "instrumentalness": (0.5, 1.0)
            },
            "surprise": {
                "valence": (0.5, 0.8),
                "energy": (0.6, 0.9),
                "tempo": (100, 160)
            },
            "disgust": {
                "valence": (0.2, 0.4),
                "energy": (0.4, 0.7),
                "acousticness": (0.3, 0.7)
            },
            "anticipation": {
                "valence": (0.5, 0.8),
                "energy": (0.5, 0.8),
                "tempo": (100, 140)
            },
            "calm": {
                "valence": (0.4, 0.7),
                "energy": (0.0, 0.4),
                "acousticness": (0.4, 0.8)
            }
        }
        
        # Emotion regulation strategies
        self.emotion_regulation = {
            "sadness": {
                "strategy": "uplift",
                "target_emotion": "calm",
                "transition_steps": ["sadness", "calm", "joy"]
            },
            "anger": {
                "strategy": "calm",
                "target_emotion": "calm",
                "transition_steps": ["anger", "calm"]
            },
            "fear": {
                "strategy": "comfort",
                "target_emotion": "calm",
                "transition_steps": ["fear", "calm"]
            },
            "anxiety": {
                "strategy": "ground",
                "target_emotion": "calm",
                "transition_steps": ["anxiety", "calm"]
            }
        }
    
    def detect_emotion(
        self,
        text: Optional[str] = None,
        audio_features: Optional[Dict[str, float]] = None,
        facial_expression: Optional[str] = None,
        voice_emotion: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Detect emotion from multiple modalities.
        
        Args:
            text: Text input
            audio_features: Audio features from music
            facial_expression: Facial expression data
            voice_emotion: Voice emotion data
        
        Returns:
            Detected emotion with confidence
        """
        emotion_scores = defaultdict(float)
        sources = []
        
        # Detect from text sentiment
        if text:
            sentiment_result = self.sentiment_analyzer.analyze_sentiment(text)
            emotion = self.sentiment_analyzer.detect_emotion_from_sentiment(
                sentiment_result["sentiment"],
                text
            )
            emotion_scores[emotion] += sentiment_result["confidence"] * 0.3
            sources.append("text")
        
        # Detect from audio features
        if audio_features:
            mood = self.mood_detector.detect_mood_from_audio_features(audio_features)
            if mood:
                emotion_scores[mood] += 0.4
                sources.append("audio")
        
        # Detect from facial expression (would require ML model)
        if facial_expression:
            emotion_scores[facial_expression] += 0.4
            sources.append("facial")
        
        # Detect from voice emotion (would require ML model)
        if voice_emotion:
            emotion_scores[voice_emotion] += 0.3
            sources.append("voice")
        
        # Normalize scores
        if emotion_scores:
            total = sum(emotion_scores.values())
            emotion_scores = {k: v / total for k, v in emotion_scores.items()}
            
            # Get top emotion
            top_emotion = max(emotion_scores.items(), key=lambda x: x[1])
            
            return {
                "emotion": top_emotion[0],
                "confidence": top_emotion[1],
                "all_emotions": dict(emotion_scores),
                "sources": sources
            }
        else:
            return {
                "emotion": "calm",
                "confidence": 0.5,
                "all_emotions": {"calm": 1.0},
                "sources": []
            }
    
    def get_audio_features_for_emotion(
        self,
        emotion: str
    ) -> Dict[str, Any]:
        """
        Get target audio features for an emotion.
        
        Args:
            emotion: Target emotion
        
        Returns:
            Audio feature ranges
        """
        return self.emotion_audio_features.get(emotion, {})
    
    def generate_emotion_based_recommendation_params(
        self,
        emotion: str,
        current_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate recommendation parameters based on emotion.
        
        Args:
            emotion: Detected emotion
            current_context: Current context
        
        Returns:
            Recommendation parameters
        """
        params = current_context.copy()
        
        # Get audio features for emotion
        audio_features = self.get_audio_features_for_emotion(emotion)
        
        if audio_features:
            # Map audio features to Spotify parameters
            if "valence" in audio_features:
                valence_range = audio_features["valence"]
                params["target_valence"] = (valence_range[0] + valence_range[1]) / 2
            
            if "energy" in audio_features:
                energy_range = audio_features["energy"]
                params["target_energy"] = (energy_range[0] + energy_range[1]) / 2
            
            if "tempo" in audio_features:
                tempo_range = audio_features["tempo"]
                params["target_tempo"] = (tempo_range[0] + tempo_range[1]) / 2
            
            if "danceability" in audio_features:
                danceability_range = audio_features["danceability"]
                params["target_danceability"] = (danceability_range[0] + danceability_range[1]) / 2
        
        # Add emotion to context
        params["emotion"] = emotion
        
        logger.info(f"Generated emotion-based params for {emotion}: {params}")
        return params
    
    def get_emotion_regulation_strategy(
        self,
        current_emotion: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get emotion regulation strategy for current emotion.
        
        Args:
            current_emotion: Current emotion
        
        Returns:
            Regulation strategy or None
        """
        return self.emotion_regulation.get(current_emotion)
    
    def generate_emotion_transition_playlist(
        self,
        current_emotion: str,
        target_emotion: str,
        num_tracks: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Generate a playlist that transitions between emotions.
        
        Args:
            current_emotion: Starting emotion
            target_emotion: Target emotion
            num_tracks: Number of tracks to generate
        
        Returns:
            List of track recommendations with emotion labels
        """
        strategy = self.get_emotion_regulation_strategy(current_emotion)
        
        if strategy and "transition_steps" in strategy:
            transition_steps = strategy["transition_steps"]
        else:
            transition_steps = [current_emotion, target_emotion]
        
        # Distribute tracks across transition steps
        tracks_per_step = max(1, num_tracks // len(transition_steps))
        playlist = []
        
        for i, emotion in enumerate(transition_steps):
            for j in range(tracks_per_step):
                playlist.append({
                    "emotion": emotion,
                    "transition_position": i,
                    "track_position": len(playlist)
                })
        
        # Fill remaining tracks with target emotion
        while len(playlist) < num_tracks:
            playlist.append({
                "emotion": target_emotion,
                "transition_position": len(transition_steps) - 1,
                "track_position": len(playlist)
            })
        
        logger.info(f"Generated emotion transition playlist: {len(playlist)} tracks")
        return playlist
    
    def track_emotion_history(
        self,
        emotion_history: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Analyze emotion history patterns.
        
        Args:
            emotion_history: List of emotion detections
        
        Returns:
            Emotion pattern analysis
        """
        if not emotion_history:
            return {}
        
        # Count emotions
        emotion_counts = defaultdict(int)
        for entry in emotion_history:
            emotion_counts[entry["emotion"]] += 1
        
        # Calculate percentages
        total = len(emotion_history)
        emotion_percentages = {
            emotion: count / total
            for emotion, count in emotion_counts.items()
        }
        
        # Detect dominant emotion
        dominant_emotion = max(emotion_counts.items(), key=lambda x: x[1])[0]
        
        # Detect emotion stability
        if len(emotion_history) >= 5:
            recent_emotions = [e["emotion"] for e in emotion_history[-5:]]
            unique_recent = len(set(recent_emotions))
            stability = 1.0 - (unique_recent / 5.0)
        else:
            stability = 0.5
        
        return {
            "emotion_distribution": emotion_percentages,
            "dominant_emotion": dominant_emotion,
            "emotion_stability": stability,
            "total_entries": total
        }


# Global emotion engine instance
emotion_engine = EmotionEngine()
