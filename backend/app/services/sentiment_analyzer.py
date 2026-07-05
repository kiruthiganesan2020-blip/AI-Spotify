from typing import Dict, Any, Optional
from loguru import logger
from collections import defaultdict

from app.llm.client import get_llm_client


class SentimentAnalyzer:
    """Analyze sentiment from text and user interactions."""
    
    def __init__(self):
        self.llm_client = get_llm_client()
        
        # Sentiment keywords
        self.positive_keywords = [
            "love", "great", "awesome", "amazing", "excellent", "perfect",
            "happy", "excited", "enjoy", "like", "favorite", "best",
            "wonderful", "fantastic", "brilliant", "good", "nice"
        ]
        
        self.negative_keywords = [
            "hate", "terrible", "awful", "bad", "worst", "dislike",
            "sad", "angry", "frustrated", "annoying", "boring", "disappointed",
            "horrible", "poor", "wrong", "fail", "issue", "problem"
        ]
        
        self.neutral_keywords = [
            "okay", "fine", "alright", "maybe", "perhaps", "possibly",
            "think", "feel", "seem", "look", "sound"
        ]
    
    def analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """
        Analyze sentiment of text using keyword-based approach.
        
        Args:
            text: Text to analyze
        
        Returns:
            Sentiment analysis results
        """
        text_lower = text.lower()
        
        positive_count = sum(1 for word in self.positive_keywords if word in text_lower)
        negative_count = sum(1 for word in self.negative_keywords if word in text_lower)
        neutral_count = sum(1 for word in self.neutral_keywords if word in text_lower)
        
        total = positive_count + negative_count + neutral_count
        
        if total == 0:
            sentiment = "neutral"
            confidence = 0.5
        elif positive_count > negative_count:
            sentiment = "positive"
            confidence = positive_count / total
        elif negative_count > positive_count:
            sentiment = "negative"
            confidence = negative_count / total
        else:
            sentiment = "neutral"
            confidence = 0.5
        
        return {
            "sentiment": sentiment,
            "confidence": confidence,
            "positive_score": positive_count,
            "negative_score": negative_count,
            "neutral_score": neutral_count
        }
    
    async def analyze_sentiment_llm(self, text: str) -> Dict[str, Any]:
        """
        Analyze sentiment using LLM for more nuanced analysis.
        
        Args:
            text: Text to analyze
        
        Returns:
            Sentiment analysis results
        """
        try:
            prompt = f"""Analyze the sentiment of the following text. 
Respond with a JSON object containing:
- sentiment: "positive", "negative", or "neutral"
- confidence: a number between 0 and 1
- emotion: the primary emotion (e.g., "joy", "sadness", "anger", "fear", "surprise")
- explanation: brief explanation of the sentiment

Text: {text}

JSON response:"""
            
            response = await self.llm_client.generate(prompt)
            
            # Parse LLM response
            # This would need proper JSON parsing
            logger.info(f"LLM sentiment analysis: {response}")
            
            return {
                "sentiment": "neutral",
                "confidence": 0.5,
                "emotion": "neutral",
                "explanation": response
            }
            
        except Exception as e:
            logger.error(f"Error in LLM sentiment analysis: {e}")
            return self.analyze_sentiment(text)
    
    def detect_emotion_from_sentiment(
        self,
        sentiment: str,
        text: str
    ) -> str:
        """
        Detect emotion from sentiment and text.
        
        Args:
            sentiment: Sentiment label
            text: Text input
        
        Returns:
            Detected emotion
        """
        text_lower = text.lower()
        
        emotion_keywords = {
            "joy": ["happy", "excited", "joy", "delighted", "thrilled"],
            "sadness": ["sad", "depressed", "unhappy", "down", "gloomy"],
            "anger": ["angry", "furious", "irritated", "mad", "annoyed"],
            "fear": ["scared", "afraid", "fearful", "anxious", "worried"],
            "surprise": ["surprised", "shocked", "amazed", "astonished"],
            "disgust": ["disgusted", "revolted", "repulsed"],
            "anticipation": ["excited", "eager", "looking forward", "anticipating"]
        }
        
        for emotion, keywords in emotion_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                return emotion
        
        # Default mapping from sentiment
        sentiment_emotion_map = {
            "positive": "joy",
            "negative": "sadness",
            "neutral": "calm"
        }
        
        return sentiment_emotion_map.get(sentiment, "calm")
    
    def track_sentiment_over_time(
        self,
        sentiment_history: list
    ) -> Dict[str, Any]:
        """
        Track sentiment trends over time.
        
        Args:
            sentiment_history: List of sentiment analyses
        
        Returns:
            Sentiment trend analysis
        """
        if not sentiment_history:
            return {}
        
        # Count sentiments
        sentiment_counts = defaultdict(int)
        for analysis in sentiment_history:
            sentiment_counts[analysis["sentiment"]] += 1
        
        # Calculate percentages
        total = len(sentiment_history)
        sentiment_percentages = {
            sentiment: count / total
            for sentiment, count in sentiment_counts.items()
        }
        
        # Detect trend
        if len(sentiment_history) >= 3:
            recent = sentiment_history[-3:]
            older = sentiment_history[:-3]
            
            recent_positive = sum(1 for s in recent if s["sentiment"] == "positive")
            older_positive = sum(1 for s in older if s["sentiment"] == "positive")
            
            if recent_positive > older_positive:
                trend = "improving"
            elif recent_positive < older_positive:
                trend = "declining"
            else:
                trend = "stable"
        else:
            trend = "insufficient_data"
        
        return {
            "sentiment_distribution": sentiment_percentages,
            "trend": trend,
            "total_analyzed": total
        }
    
    def adapt_recommendations_for_sentiment(
        self,
        context: Dict[str, Any],
        sentiment: str
    ) -> Dict[str, Any]:
        """
        Adapt recommendations based on user sentiment.
        
        Args:
            context: Current context
            sentiment: Detected sentiment
        
        Returns:
            Adapted context
        """
        adapted = context.copy()
        
        sentiment_preferences = {
            "positive": {
                "mood": "upbeat",
                "energy_level": "high",
                "familiarity": "mixed"
            },
            "negative": {
                "mood": "calm",
                "energy_level": "low",
                "familiarity": "familiar"  # Comfort music
            },
            "neutral": {
                "mood": "focused",
                "energy_level": "medium",
                "familiarity": "novel"  # Discovery mode
            }
        }
        
        if sentiment in sentiment_preferences:
            prefs = sentiment_preferences[sentiment]
            
            for key, value in prefs.items():
                if key not in adapted or not adapted[key]:
                    adapted[key] = value
        
        logger.info(f"Adapted context for sentiment {sentiment}: {adapted}")
        return adapted


# Global sentiment analyzer instance
sentiment_analyzer = SentimentAnalyzer()
