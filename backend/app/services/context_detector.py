from typing import Dict, Any, Optional
from loguru import logger
from datetime import datetime
import pytz


class ContextDetector:
    """Detect and aggregate real-time context for recommendations."""
    
    def __init__(self):
        self.default_timezone = pytz.UTC
    
    def detect_location_context(
        self,
        location_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Detect context from location data.
        
        Args:
            location_data: Dictionary with latitude, longitude, etc.
        
        Returns:
            Location-based context
        """
        context = {}
        
        if location_data.get("latitude") and location_data.get("longitude"):
            lat = location_data["latitude"]
            lon = location_data["longitude"]
            
            # Determine if user is at home, work, or other
            # This would require stored locations for home/work
            context["location"] = {
                "latitude": lat,
                "longitude": lon,
                "type": self._classify_location_type(lat, lon)
            }
        
        return context
    
    def _classify_location_type(self, lat: float, lon: float) -> str:
        """
        Classify location type (home, work, other).
        
        Args:
            lat: Latitude
            lon: Longitude
        
        Returns:
            Location type
        """
        # This would be implemented with user's stored locations
        # For now, return a placeholder
        return "unknown"
    
    def detect_activity_context(
        self,
        sensor_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Detect activity from sensor data.
        
        Args:
            sensor_data: Dictionary with accelerometer, GPS speed, etc.
        
        Returns:
            Activity-based context
        """
        context = {}
        
        # Detect activity from accelerometer data
        if sensor_data.get("accelerometer"):
            activity = self._detect_activity_from_accelerometer(
                sensor_data["accelerometer"]
            )
            context["activity"] = activity
        
        # Detect activity from GPS speed
        if sensor_data.get("gps_speed"):
            activity = self._detect_activity_from_speed(sensor_data["gps_speed"])
            context["activity"] = activity
        
        return context
    
    def _detect_activity_from_accelerometer(
        self,
        accelerometer_data: Dict[str, float]
    ) -> str:
        """
        Detect activity from accelerometer data.
        
        Args:
            accelerometer_data: Dictionary with x, y, z values
        
        Returns:
            Detected activity
        """
        # Calculate magnitude of acceleration
        x = accelerometer_data.get("x", 0)
        y = accelerometer_data.get("y", 0)
        z = accelerometer_data.get("z", 0)
        
        magnitude = (x**2 + y**2 + z**2)**0.5
        
        # Simple activity detection logic
        if magnitude > 2.0:
            return "running"
        elif magnitude > 1.2:
            return "walking"
        elif magnitude > 0.8:
            return "exercising"
        else:
            return "stationary"
    
    def _detect_activity_from_speed(self, speed: float) -> str:
        """
        Detect activity from GPS speed.
        
        Args:
            speed: Speed in m/s
        
        Returns:
            Detected activity
        """
        if speed > 15:  # > 54 km/h
            return "driving"
        elif speed > 3:  # > 10.8 km/h
            return "running"
        elif speed > 1:  # > 3.6 km/h
            return "walking"
        else:
            return "stationary"
    
    def detect_battery_context(
        self,
        battery_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Detect context from battery status.
        
        Args:
            battery_data: Dictionary with battery level, charging status
        
        Returns:
            Battery-based context
        """
        context = {}
        
        battery_level = battery_data.get("level", 100)
        is_charging = battery_data.get("is_charging", False)
        
        if battery_level < 20 and not is_charging:
            context["battery_status"] = "low"
            context["energy_level"] = "low"  # Conserve energy
        elif battery_level < 50 and not is_charging:
            context["battery_status"] = "medium"
        else:
            context["battery_status"] = "high"
        
        return context
    
    def detect_ambient_context(
        self,
        ambient_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Detect context from ambient environment.
        
        Args:
            ambient_data: Dictionary with noise level, light level, etc.
        
        Returns:
            Ambient-based context
        """
        context = {}
        
        # Noise level detection
        if ambient_data.get("noise_level"):
            noise_level = ambient_data["noise_level"]
            if noise_level > 70:  # dB
                context["noise_level"] = "high"
                context["energy_level"] = "high"  # Need energetic music
            elif noise_level > 50:
                context["noise_level"] = "medium"
            else:
                context["noise_level"] = "low"
                context["energy_level"] = "low"  # Can use calm music
        
        # Light level detection
        if ambient_data.get("light_level"):
            light_level = ambient_data["light_level"]
            if light_level < 10:  # Dark environment
                context["light_level"] = "dark"
                context["mood"] = "calm"
            else:
                context["light_level"] = "bright"
        
        return context
    
    def aggregate_context(
        self,
        location_data: Optional[Dict[str, Any]] = None,
        sensor_data: Optional[Dict[str, Any]] = None,
        battery_data: Optional[Dict[str, Any]] = None,
        ambient_data: Optional[Dict[str, Any]] = None,
        user_provided_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Aggregate all context sources into a unified context.
        
        Args:
            location_data: Location data
            sensor_data: Sensor data
            battery_data: Battery data
            ambient_data: Ambient data
            user_provided_context: User-provided context (highest priority)
        
        Returns:
            Aggregated context
        """
        aggregated = {}
        
        # Detect context from each source
        if location_data:
            aggregated.update(self.detect_location_context(location_data))
        
        if sensor_data:
            aggregated.update(self.detect_activity_context(sensor_data))
        
        if battery_data:
            aggregated.update(self.detect_battery_context(battery_data))
        
        if ambient_data:
            aggregated.update(self.detect_ambient_context(ambient_data))
        
        # User-provided context has highest priority
        if user_provided_context:
            aggregated.update(user_provided_context)
        
        logger.info(f"Aggregated context: {aggregated}")
        return aggregated
    
    def get_context_confidence(
        self,
        context: Dict[str, Any],
        sources: list
    ) -> float:
        """
        Calculate confidence score for the detected context.
        
        Args:
            context: Detected context
            sources: List of context sources used
        
        Returns:
            Confidence score (0-1)
        """
        if not sources:
            return 0.0
        
        # More sources = higher confidence
        source_count = len(sources)
        confidence = min(source_count / 4.0, 1.0)  # Max 4 sources
        
        # Adjust based on context completeness
        required_fields = ["activity", "mood", "energy_level"]
        complete_fields = sum(1 for field in required_fields if field in context)
        
        if complete_fields > 0:
            confidence = (confidence + (complete_fields / len(required_fields))) / 2
        
        return confidence


# Global context detector instance
context_detector = ContextDetector()
