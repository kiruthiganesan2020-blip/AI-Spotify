from typing import Dict, Any, Optional
from loguru import logger
from datetime import datetime, time
import pytz


class TimeBasedAdapter:
    """Adapt recommendations based on time of day and temporal patterns."""
    
    def __init__(self):
        self.timezone = pytz.UTC
        self.time_segments = {
            "morning": (time(5, 0), time(12, 0)),
            "afternoon": (time(12, 0), time(17, 0)),
            "evening": (time(17, 0), time(21, 0)),
            "night": (time(21, 0), time(5, 0))
        }
        
        self.segment_preferences = {
            "morning": {
                "energy_level": "medium",
                "mood": "upbeat",
                "tempo": "medium"
            },
            "afternoon": {
                "energy_level": "medium",
                "mood": "focused",
                "tempo": "medium"
            },
            "evening": {
                "energy_level": "medium",
                "mood": "relaxed",
                "tempo": "slow"
            },
            "night": {
                "energy_level": "low",
                "mood": "calm",
                "tempo": "slow"
            }
        }
    
    def get_time_segment(self, dt: datetime = None) -> str:
        """
        Get the time segment for a given datetime.
        
        Args:
            dt: DateTime object (defaults to current time)
        
        Returns:
            Time segment name
        """
        if dt is None:
            dt = datetime.now(self.timezone)
        
        current_time = dt.time()
        
        for segment, (start, end) in self.time_segments.items():
            if start <= current_time < end:
                return segment
        
        # Handle night segment (crosses midnight)
        if current_time >= self.time_segments["night"][0] or current_time < self.time_segments["night"][1]:
            return "night"
        
        return "afternoon"  # Default
    
    def adapt_context_for_time(
        self,
        context: Dict[str, Any],
        dt: datetime = None
    ) -> Dict[str, Any]:
        """
        Adapt context based on time of day.
        
        Args:
            context: Current context
            dt: DateTime object (defaults to current time)
        
        Returns:
            Adapted context
        """
        adapted = context.copy()
        segment = self.get_time_segment(dt)
        
        # Get segment preferences
        segment_prefs = self.segment_preferences.get(segment, {})
        
        # Apply time-based adaptations only if context doesn't already have strong preferences
        for key, value in segment_prefs.items():
            if key not in adapted or not adapted[key]:
                adapted[key] = value
        
        logger.info(f"Adapted context for {segment}: {adapted}")
        return adapted
    
    def get_day_type(self, dt: datetime = None) -> str:
        """
        Get the type of day (weekday, weekend).
        
        Args:
            dt: DateTime object (defaults to current time)
        
        Returns:
            Day type
        """
        if dt is None:
            dt = datetime.now(self.timezone)
        
        # Monday = 0, Sunday = 6
        if dt.weekday() >= 5:  # Saturday or Sunday
            return "weekend"
        else:
            return "weekday"
    
    def adapt_for_day_type(
        self,
        context: Dict[str, Any],
        dt: datetime = None
    ) -> Dict[str, Any]:
        """
        Adapt context based on day type.
        
        Args:
            context: Current context
            dt: DateTime object (defaults to current time)
        
        Returns:
            Adapted context
        """
        adapted = context.copy()
        day_type = self.get_day_type(dt)
        
        if day_type == "weekend":
            # Weekend preferences
            if not adapted.get("energy_level"):
                adapted["energy_level"] = "medium"
            if not adapted.get("mood"):
                adapted["mood"] = "relaxed"
        else:
            # Weekday preferences
            if not adapted.get("energy_level"):
                adapted["energy_level"] = "medium"
            if not adapted.get("mood"):
                adapted["mood"] = "focused"
        
        logger.info(f"Adapted context for {day_type}: {adapted}")
        return adapted
    
    def get_season(self, dt: datetime = None) -> str:
        """
        Get the current season.
        
        Args:
            dt: DateTime object (defaults to current time)
        
        Returns:
            Season name
        """
        if dt is None:
            dt = datetime.now(self.timezone)
        
        month = dt.month
        
        if month in [12, 1, 2]:
            return "winter"
        elif month in [3, 4, 5]:
            return "spring"
        elif month in [6, 7, 8]:
            return "summer"
        else:
            return "fall"
    
    def adapt_for_season(
        self,
        context: Dict[str, Any],
        dt: datetime = None
    ) -> Dict[str, Any]:
        """
        Adapt context based on season.
        
        Args:
            context: Current context
            dt: DateTime object (defaults to current time)
        
        Returns:
            Adapted context
        """
        adapted = context.copy()
        season = self.get_season(dt)
        
        season_preferences = {
            "winter": {
                "mood": "cozy",
                "energy_level": "low"
            },
            "spring": {
                "mood": "upbeat",
                "energy_level": "medium"
            },
            "summer": {
                "mood": "energetic",
                "energy_level": "high"
            },
            "fall": {
                "mood": "reflective",
                "energy_level": "medium"
            }
        }
        
        season_prefs = season_preferences.get(season, {})
        
        for key, value in season_prefs.items():
            if key not in adapted or not adapted[key]:
                adapted[key] = value
        
        logger.info(f"Adapted context for {season}: {adapted}")
        return adapted
    
    def full_temporal_adaptation(
        self,
        context: Dict[str, Any],
        dt: datetime = None
    ) -> Dict[str, Any]:
        """
        Apply full temporal adaptation (time, day type, season).
        
        Args:
            context: Current context
            dt: DateTime object (defaults to current time)
        
        Returns:
            Fully adapted context
        """
        adapted = context.copy()
        
        # Apply adaptations in order of specificity
        adapted = self.adapt_context_for_time(adapted, dt)
        adapted = self.adapt_for_day_type(adapted, dt)
        adapted = self.adapt_for_season(adapted, dt)
        
        return adapted


# Global time-based adapter instance
time_based_adapter = TimeBasedAdapter()
