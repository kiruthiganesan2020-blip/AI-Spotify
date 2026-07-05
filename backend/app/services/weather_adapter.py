from typing import Dict, Any, Optional
from loguru import logger
import httpx


class WeatherAdapter:
    """Adapt recommendations based on weather conditions."""
    
    def __init__(self):
        self.weather_api_key = None  # Set from config
        self.weather_api_url = "https://api.openweathermap.org/data/2.5/weather"
    
    async def get_weather(
        self,
        latitude: float,
        longitude: float
    ) -> Optional[Dict[str, Any]]:
        """
        Get current weather for location.
        
        Args:
            latitude: Latitude
            longitude: Longitude
        
        Returns:
            Weather data or None
        """
        if not self.weather_api_key:
            logger.warning("Weather API key not configured")
            return None
        
        try:
            params = {
                "lat": latitude,
                "lon": longitude,
                "appid": self.weather_api_key,
                "units": "metric"
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.get(self.weather_api_url, params=params)
                response.raise_for_status()
                return response.json()
                
        except Exception as e:
            logger.error(f"Error fetching weather: {e}")
            return None
    
    def classify_weather(self, weather_data: Dict[str, Any]) -> str:
        """
        Classify weather into categories.
        
        Args:
            weather_data: Weather API response
        
        Returns:
            Weather category
        """
        if not weather_data:
            return "unknown"
        
        main_weather = weather_data.get("weather", [{}])[0].get("main", "").lower()
        temp = weather_data.get("main", {}).get("temp", 20)
        
        # Weather classification
        if main_weather in ["rain", "drizzle", "thunderstorm"]:
            return "rainy"
        elif main_weather in ["snow", "sleet"]:
            return "snowy"
        elif main_weather in ["clear", "sunny"]:
            return "sunny"
        elif main_weather in ["clouds", "fog", "mist", "haze"]:
            return "cloudy"
        else:
            return "unknown"
    
    def adapt_context_for_weather(
        self,
        context: Dict[str, Any],
        weather_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Adapt context based on weather conditions.
        
        Args:
            context: Current context
            weather_data: Weather data
        
        Returns:
            Adapted context
        """
        adapted = context.copy()
        weather_category = self.classify_weather(weather_data)
        
        weather_preferences = {
            "sunny": {
                "mood": "upbeat",
                "energy_level": "high",
                "genres": ["pop", "rock", "electronic"]
            },
            "rainy": {
                "mood": "cozy",
                "energy_level": "low",
                "genres": ["lo-fi", "jazz", "acoustic"]
            },
            "snowy": {
                "mood": "peaceful",
                "energy_level": "low",
                "genres": ["classical", "ambient", "folk"]
            },
            "cloudy": {
                "mood": "reflective",
                "energy_level": "medium",
                "genres": ["indie", "alternative", "rock"]
            }
        }
        
        if weather_category in weather_preferences:
            prefs = weather_preferences[weather_category]
            
            # Apply weather preferences only if context doesn't have strong preferences
            if not adapted.get("mood"):
                adapted["mood"] = prefs["mood"]
            
            if not adapted.get("energy_level"):
                adapted["energy_level"] = prefs["energy_level"]
            
            if not adapted.get("genres"):
                adapted["genres"] = prefs["genres"]
        
        logger.info(f"Adapted context for {weather_category} weather: {adapted}")
        return adapted
    
    def get_temperature_mood_mapping(self, temp_celsius: float) -> str:
        """
        Map temperature to mood preference.
        
        Args:
            temp_celsius: Temperature in Celsius
        
        Returns:
            Suggested mood
        """
        if temp_celsius > 30:
            return "energetic"  # Hot weather
        elif temp_celsius > 20:
            return "upbeat"  # Warm weather
        elif temp_celsius > 10:
            return "focused"  # Mild weather
        elif temp_celsius > 0:
            return "cozy"  # Cool weather
        else:
            return "calm"  # Cold weather
    
    def adapt_for_temperature(
        self,
        context: Dict[str, Any],
        temperature: float
    ) -> Dict[str, Any]:
        """
        Adapt context based on temperature.
        
        Args:
            context: Current context
            temperature: Temperature in Celsius
        
        Returns:
            Adapted context
        """
        adapted = context.copy()
        mood = self.get_temperature_mood_mapping(temperature)
        
        if not adapted.get("mood"):
            adapted["mood"] = mood
        
        logger.info(f"Adapted context for temperature {temperature}°C: {adapted}")
        return adapted


# Global weather adapter instance
weather_adapter = WeatherAdapter()
