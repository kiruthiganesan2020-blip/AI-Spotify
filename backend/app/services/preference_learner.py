from typing import Dict, Any, List
from loguru import logger
from datetime import datetime, timedelta
from collections import defaultdict
import json

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.models.feedback import Feedback
from app.models.conversation import Conversation


class PreferenceLearner:
    """Learn and adapt to user preferences from feedback and behavior."""
    
    def __init__(self):
        self.preference_weights = {
            "genre": 1.0,
            "artist": 1.5,
            "mood": 1.2,
            "energy_level": 1.0,
            "tempo": 0.8
        }
        self.decay_factor = 0.95  # Decay old preferences
        self.min_feedback_count = 3  # Minimum feedback before learning
    
    async def learn_from_feedback(
        self,
        user_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """
        Learn user preferences from feedback history.
        
        Args:
            user_id: User ID
            db: Database session
        
        Returns:
            Learned preferences dictionary
        """
        try:
            # Get recent feedback (last 30 days)
            thirty_days_ago = datetime.utcnow() - timedelta(days=30)
            
            result = await db.execute(
                select(Feedback)
                .where(Feedback.user_id == user_id)
                .where(Feedback.created_at >= thirty_days_ago)
                .order_by(Feedback.created_at.desc())
            )
            feedback_records = result.scalars().all()
            
            if len(feedback_records) < self.min_feedback_count:
                logger.info(f"Not enough feedback for learning: {len(feedback_records)}")
                return {}
            
            # Analyze feedback
            preferences = {
                "preferred_genres": defaultdict(float),
                "preferred_artists": defaultdict(float),
                "preferred_moods": defaultdict(float),
                "preferred_energy_levels": defaultdict(float),
                "avoided_genres": defaultdict(float),
                "avoided_artists": defaultdict(float)
            }
            
            for feedback in feedback_records:
                context = json.loads(feedback.context_snapshot) if feedback.context_snapshot else {}
                
                if feedback.feedback_type == "positive":
                    self._update_preferences(preferences, context, 1.0)
                elif feedback.feedback_type == "negative":
                    self._update_preferences(preferences, context, -1.0)
            
            # Normalize preferences
            learned_preferences = self._normalize_preferences(preferences)
            
            logger.info(f"Learned preferences for user {user_id}: {learned_preferences}")
            return learned_preferences
            
        except Exception as e:
            logger.error(f"Error learning from feedback: {e}")
            return {}
    
    def _update_preferences(
        self,
        preferences: Dict[str, Any],
        context: Dict[str, Any],
        weight: float
    ):
        """Update preferences based on context and feedback weight."""
        # Apply time decay based on feedback age
        time_weight = self._calculate_time_weight(context.get("timestamp"))
        total_weight = weight * time_weight
        
        # Update genre preferences
        if context.get("genres"):
            for genre in context["genres"]:
                if weight > 0:
                    preferences["preferred_genres"][genre] += total_weight * self.preference_weights["genre"]
                else:
                    preferences["avoided_genres"][genre] += abs(total_weight) * self.preference_weights["genre"]
        
        # Update artist preferences
        if context.get("artists"):
            for artist in context["artists"]:
                if weight > 0:
                    preferences["preferred_artists"][artist] += total_weight * self.preference_weights["artist"]
                else:
                    preferences["avoided_artists"][artist] += abs(total_weight) * self.preference_weights["artist"]
        
        # Update mood preferences
        if context.get("mood"):
            preferences["preferred_moods"][context["mood"]] += total_weight * self.preference_weights["mood"]
        
        # Update energy level preferences
        if context.get("energy_level"):
            preferences["preferred_energy_levels"][context["energy_level"]] += total_weight * self.preference_weights["energy_level"]
    
    def _calculate_time_weight(self, timestamp: str) -> float:
        """Calculate weight based on recency of feedback."""
        if not timestamp:
            return 1.0
        
        try:
            feedback_time = datetime.fromisoformat(timestamp)
            days_ago = (datetime.utcnow() - feedback_time).days
            return self.decay_factor ** days_ago
        except:
            return 1.0
    
    def _normalize_preferences(self, preferences: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize preference scores."""
        normalized = {}
        
        for key, value in preferences.items():
            if isinstance(value, dict):
                # Normalize to 0-1 range
                if value:
                    max_val = max(value.values())
                    if max_val > 0:
                        normalized[key] = {
                            k: v / max_val
                            for k, v in value.items()
                        }
                    else:
                        normalized[key] = value
                else:
                    normalized[key] = {}
        
        # Keep only top preferences
        for key in ["preferred_genres", "preferred_artists", "preferred_moods", "preferred_energy_levels"]:
            if key in normalized and normalized[key]:
                # Sort and keep top 5
                sorted_items = sorted(
                    normalized[key].items(),
                    key=lambda x: x[1],
                    reverse=True
                )
                normalized[key] = dict(sorted_items[:5])
        
        return normalized
    
    async def learn_from_conversation_history(
        self,
        user_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """
        Learn preferences from conversation history.
        
        Args:
            user_id: User ID
            db: Database session
        
        Returns:
            Learned preferences from conversations
        """
        try:
            # Get conversation history with intents
            result = await db.execute(
                select(Conversation)
                .join(Feedback, Conversation.id == Feedback.conversation_id, isouter=True)
                .where(Conversation.role == "user")
                .order_by(Conversation.created_at.desc())
                .limit(50)
            )
            conversations = result.scalars().all()
            
            preferences = {
                "mentioned_genres": defaultdict(int),
                "mentioned_artists": defaultdict(int),
                "mentioned_moods": defaultdict(int),
                "mentioned_activities": defaultdict(int)
            }
            
            for conv in conversations:
                intent = conv.intent if isinstance(conv.intent, dict) else json.loads(conv.intent) if conv.intent else {}
                
                if intent.get("genres"):
                    for genre in intent["genres"]:
                        preferences["mentioned_genres"][genre] += 1
                
                if intent.get("artists"):
                    for artist in intent["artists"]:
                        preferences["mentioned_artists"][artist] += 1
                
                if intent.get("mood"):
                    preferences["mentioned_moods"][intent["mood"]] += 1
                
                if intent.get("activity"):
                    preferences["mentioned_activities"][intent["activity"]] += 1
            
            # Convert to regular dicts
            learned = {
                "mentioned_genres": dict(preferences["mentioned_genres"]),
                "mentioned_artists": dict(preferences["mentioned_artists"]),
                "mentioned_moods": dict(preferences["mentioned_moods"]),
                "mentioned_activities": dict(preferences["mentioned_activities"])
            }
            
            logger.info(f"Learned from conversation history: {learned}")
            return learned
            
        except Exception as e:
            logger.error(f"Error learning from conversation history: {e}")
            return {}
    
    def merge_preferences(
        self,
        feedback_preferences: Dict[str, Any],
        conversation_preferences: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Merge preferences from different sources.
        
        Args:
            feedback_preferences: Preferences from feedback
            conversation_preferences: Preferences from conversations
        
        Returns:
            Merged preferences
        """
        merged = {}
        
        # Feedback preferences have higher weight
        feedback_weight = 0.7
        conversation_weight = 0.3
        
        # Merge genres
        if "preferred_genres" in feedback_preferences or "mentioned_genres" in conversation_preferences:
            merged["genres"] = self._merge_preference_scores(
                feedback_preferences.get("preferred_genres", {}),
                conversation_preferences.get("mentioned_genres", {}),
                feedback_weight,
                conversation_weight
            )
        
        # Merge artists
        if "preferred_artists" in feedback_preferences or "mentioned_artists" in conversation_preferences:
            merged["artists"] = self._merge_preference_scores(
                feedback_preferences.get("preferred_artists", {}),
                conversation_preferences.get("mentioned_artists", {}),
                feedback_weight,
                conversation_weight
            )
        
        # Merge moods
        if "preferred_moods" in feedback_preferences or "mentioned_moods" in conversation_preferences:
            merged["moods"] = self._merge_preference_scores(
                feedback_preferences.get("preferred_moods", {}),
                conversation_preferences.get("mentioned_moods", {}),
                feedback_weight,
                conversation_weight
            )
        
        # Add avoided items
        if "avoided_genres" in feedback_preferences:
            merged["avoid_genres"] = feedback_preferences["avoided_genres"]
        
        if "avoided_artists" in feedback_preferences:
            merged["avoid_artists"] = feedback_preferences["avoided_artists"]
        
        return merged
    
    def _merge_preference_scores(
        self,
        pref1: Dict[str, float],
        pref2: Dict[str, int],
        weight1: float,
        weight2: float
    ) -> Dict[str, float]:
        """Merge two preference dictionaries with weights."""
        merged = defaultdict(float)
        
        # Add weighted scores from pref1
        for key, value in pref1.items():
            merged[key] += value * weight1
        
        # Add weighted scores from pref2
        for key, value in pref2.items():
            merged[key] += value * weight2
        
        # Normalize
        if merged:
            max_val = max(merged.values())
            if max_val > 0:
                merged = {k: v / max_val for k, v in merged.items()}
        
        return dict(merged)


# Global preference learner instance
preference_learner = PreferenceLearner()
