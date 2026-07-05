from typing import Dict, Any, List, Optional
from loguru import logger
from datetime import datetime, timedelta
from collections import defaultdict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.models.feedback import Feedback
from app.models.conversation import Conversation
from app.models.session import Session as SessionModel


class AnalyticsEngine:
    """Engine for detailed analytics and insights."""
    
    def __init__(self):
        pass
    
    async def get_discovery_analytics(
        self,
        user_id: str,
        db: AsyncSession,
        days: int = 30
    ) -> Dict[str, Any]:
        """
        Get detailed discovery analytics for a user.
        
        Args:
            user_id: User ID
            db: Database session
            days: Number of days to analyze
        
        Returns:
            Discovery analytics data
        """
        try:
            start_date = datetime.utcnow() - timedelta(days=days)
            
            # Get conversation count
            conversation_result = await db.execute(
                select(func.count(Conversation.id))
                .where(Conversation.session_id.in_(
                    select(SessionModel.id)
                    .where(SessionModel.user_id == user_id)
                    .where(SessionModel.created_at >= start_date)
                ))
            )
            total_conversations = conversation_result.scalar() or 0
            
            # Get feedback count
            feedback_result = await db.execute(
                select(func.count(Feedback.id))
                .where(Feedback.user_id == user_id)
                .where(Feedback.created_at >= start_date)
            )
            total_feedback = feedback_result.scalar() or 0
            
            # Get positive/negative feedback ratio
            positive_result = await db.execute(
                select(func.count(Feedback.id))
                .where(Feedback.user_id == user_id)
                .where(Feedback.created_at >= start_date)
                .where(Feedback.feedback_type == "positive")
            )
            positive_feedback = positive_result.scalar() or 0
            
            negative_result = await db.execute(
                select(func.count(Feedback.id))
                .where(Feedback.user_id == user_id)
                .where(Feedback.created_at >= start_date)
                .where(Feedback.feedback_type == "negative")
            )
            negative_feedback = negative_result.scalar() or 0
            
            # Calculate feedback ratio
            feedback_ratio = positive_feedback / total_feedback if total_feedback > 0 else 0
            
            # Get unique genres discovered
            # This would require parsing conversation intents
            # Placeholder for now
            
            analytics = {
                "period_days": days,
                "total_conversations": total_conversations,
                "total_feedback": total_feedback,
                "positive_feedback": positive_feedback,
                "negative_feedback": negative_feedback,
                "feedback_ratio": feedback_ratio,
                "discovery_rate": total_conversations / days if days > 0 else 0
            }
            
            logger.info(f"Generated discovery analytics for user {user_id}")
            return analytics
            
        except Exception as e:
            logger.error(f"Error generating discovery analytics: {e}")
            return {}
    
    async def get_user_behavior_insights(
        self,
        user_id: str,
        db: AsyncSession,
        days: int = 30
    ) -> Dict[str, Any]:
        """
        Get user behavior insights.
        
        Args:
            user_id: User ID
            db: Database session
            days: Number of days to analyze
        
        Returns:
            User behavior insights
        """
        try:
            start_date = datetime.utcnow() - timedelta(days=days)
            
            # Get session activity by hour
            sessions_result = await db.execute(
                select(SessionModel)
                .where(SessionModel.user_id == user_id)
                .where(SessionModel.created_at >= start_date)
            )
            sessions = sessions_result.scalars().all()
            
            # Analyze activity patterns
            hourly_activity = defaultdict(int)
            daily_activity = defaultdict(int)
            
            for session in sessions:
                hour = session.created_at.hour
                day = session.created_at.strftime("%A")
                hourly_activity[hour] += 1
                daily_activity[day] += 1
            
            # Find peak activity times
            peak_hour = max(hourly_activity.items(), key=lambda x: x[1])[0] if hourly_activity else 0
            peak_day = max(daily_activity.items(), key=lambda x: x[1])[0] if daily_activity else "None"
            
            # Calculate session duration
            session_durations = []
            for session in sessions:
                if session.last_activity_at and session.created_at:
                    duration = (session.last_activity_at - session.created_at).total_seconds() / 60
                    session_durations.append(duration)
            
            avg_session_duration = sum(session_durations) / len(session_durations) if session_durations else 0
            
            insights = {
                "total_sessions": len(sessions),
                "peak_hour": peak_hour,
                "peak_day": peak_day,
                "hourly_activity": dict(hourly_activity),
                "daily_activity": dict(daily_activity),
                "avg_session_duration_minutes": avg_session_duration,
                "most_active_days": sorted(daily_activity.items(), key=lambda x: x[1], reverse=True)[:3]
            }
            
            logger.info(f"Generated behavior insights for user {user_id}")
            return insights
            
        except Exception as e:
            logger.error(f"Error generating behavior insights: {e}")
            return {}
    
    async def track_recommendation_effectiveness(
        self,
        user_id: str,
        db: AsyncSession,
        days: int = 30
    ) -> Dict[str, Any]:
        """
        Track recommendation effectiveness metrics.
        
        Args:
            user_id: User ID
            db: Database session
            days: Number of days to analyze
        
        Returns:
            Recommendation effectiveness data
        """
        try:
            start_date = datetime.utcnow() - timedelta(days=days)
            
            # Get all feedback in period
            feedback_result = await db.execute(
                select(Feedback)
                .where(Feedback.user_id == user_id)
                .where(Feedback.created_at >= start_date)
            )
            feedback_records = feedback_result.scalars().all()
            
            if not feedback_records:
                return {
                    "total_recommendations": 0,
                    "acceptance_rate": 0,
                    "rejection_rate": 0,
                    "avg_effectiveness": 0
                }
            
            # Calculate effectiveness metrics
            total_recommendations = len(feedback_records)
            positive_count = sum(1 for f in feedback_records if f.feedback_type == "positive")
            negative_count = sum(1 for f in feedback_records if f.feedback_type == "negative")
            
            acceptance_rate = positive_count / total_recommendations if total_recommendations > 0 else 0
            rejection_rate = negative_count / total_recommendations if total_recommendations > 0 else 0
            
            # Calculate effectiveness by genre (would need context parsing)
            effectiveness_by_genre = {}
            
            # Calculate effectiveness by mood
            effectiveness_by_mood = {}
            
            effectiveness = {
                "total_recommendations": total_recommendations,
                "positive_count": positive_count,
                "negative_count": negative_count,
                "acceptance_rate": acceptance_rate,
                "rejection_rate": rejection_rate,
                "effectiveness_by_genre": effectiveness_by_genre,
                "effectiveness_by_mood": effectiveness_by_mood
            }
            
            logger.info(f"Tracked recommendation effectiveness for user {user_id}")
            return effectiveness
            
        except Exception as e:
            logger.error(f"Error tracking recommendation effectiveness: {e}")
            return {}
    
    async def get_ab_test_analytics(
        self,
        test_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """
        Get analytics for an A/B test.
        
        Args:
            test_id: A/B test ID
            db: Database session
        
        Returns:
            A/B test analytics
        """
        try:
            # This would require A/B test tracking infrastructure
            # Placeholder implementation
            
            analytics = {
                "test_id": test_id,
                "variant_a": {
                    "users": 0,
                    "conversions": 0,
                    "conversion_rate": 0
                },
                "variant_b": {
                    "users": 0,
                    "conversions": 0,
                    "conversion_rate": 0
                },
                "winner": None,
                "confidence": 0
            }
            
            logger.info(f"Generated A/B test analytics for {test_id}")
            return analytics
            
        except Exception as e:
            logger.error(f"Error generating A/B test analytics: {e}")
            return {}
    
    async def predict_user_engagement(
        self,
        user_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """
        Predict user engagement for the next period.
        
        Args:
            user_id: User ID
            db: Database session
        
        Returns:
            Engagement prediction
        """
        try:
            # Get historical engagement data
            analytics = await self.get_discovery_analytics(user_id, db, days=90)
            behavior = await self.get_user_behavior_insights(user_id, db, days=90)
            
            # Simple prediction based on trends
            current_rate = analytics.get("discovery_rate", 0)
            feedback_ratio = analytics.get("feedback_ratio", 0)
            
            # Predict next 30 days
            predicted_conversations = current_rate * 30
            predicted_feedback = predicted_conversations * 0.5  # Assume 50% feedback rate
            
            # Engagement score (0-100)
            engagement_score = min(100, (feedback_ratio * 50) + (current_rate * 10))
            
            prediction = {
                "period_days": 30,
                "predicted_conversations": predicted_conversations,
                "predicted_feedback": predicted_feedback,
                "engagement_score": engagement_score,
                "engagement_level": self._get_engagement_level(engagement_score),
                "trend": "stable"  # Would require trend analysis
            }
            
            logger.info(f"Predicted engagement for user {user_id}")
            return prediction
            
        except Exception as e:
            logger.error(f"Error predicting user engagement: {e}")
            return {}
    
    def _get_engagement_level(self, score: float) -> str:
        """Get engagement level from score."""
        if score >= 80:
            return "high"
        elif score >= 50:
            return "medium"
        else:
            return "low"
    
    async def get_music_taste_evolution(
        self,
        user_id: str,
        db: AsyncSession,
        days: int = 90
    ) -> Dict[str, Any]:
        """
        Analyze evolution of user's music taste over time.
        
        Args:
            user_id: User ID
            db: Database session
            days: Number of days to analyze
        
        Returns:
            Music taste evolution data
        """
        try:
            start_date = datetime.utcnow() - timedelta(days=days)
            
            # Get conversation history with intents
            conversations_result = await db.execute(
                select(Conversation)
                .where(Conversation.session_id.in_(
                    select(SessionModel.id)
                    .where(SessionModel.user_id == user_id)
                    .where(SessionModel.created_at >= start_date)
                ))
                .order_by(Conversation.created_at.asc())
            )
            conversations = conversations_result.scalars().all()
            
            # Track genre preferences over time
            genre_timeline = defaultdict(lambda: defaultdict(int))
            mood_timeline = defaultdict(lambda: defaultdict(int))
            
            for conv in conversations:
                intent = conv.intent if isinstance(conv.intent, dict) else {}
                week = conv.created_at.strftime("%Y-W%W")
                
                if intent.get("genres"):
                    for genre in intent["genres"]:
                        genre_timeline[week][genre] += 1
                
                if intent.get("mood"):
                    mood_timeline[week][intent["mood"]] += 1
            
            # Calculate evolution metrics
            evolution = {
                "genre_timeline": dict(genre_timeline),
                "mood_timeline": dict(mood_timeline),
                "diversity_score": self._calculate_diversity_score(genre_timeline),
                "exploration_rate": self._calculate_exploration_rate(conversations)
            }
            
            logger.info(f"Analyzed music taste evolution for user {user_id}")
            return evolution
            
        except Exception as e:
            logger.error(f"Error analyzing music taste evolution: {e}")
            return {}
    
    def _calculate_diversity_score(self, timeline: Dict) -> float:
        """Calculate diversity score from timeline."""
        all_genres = set()
        for week_data in timeline.values():
            all_genres.update(week_data.keys())
        
        return len(all_genres) / 20  # Normalize to 0-1 (assuming ~20 genres max)
    
    def _calculate_exploration_rate(self, conversations: List) -> float:
        """Calculate exploration rate (new genres per conversation)."""
        if not conversations:
            return 0
        
        seen_genres = set()
        new_genres = 0
        
        for conv in conversations:
            intent = conv.intent if isinstance(conv.intent, dict) else {}
            if intent.get("genres"):
                for genre in intent["genres"]:
                    if genre not in seen_genres:
                        seen_genres.add(genre)
                        new_genres += 1
        
        return new_genres / len(conversations) if conversations else 0


# Global analytics engine instance
analytics_engine = AnalyticsEngine()
