from typing import Dict, Any, Optional
from loguru import logger
import json
import re


class ResponseParser:
    """Parse and validate LLM responses."""
    
    @staticmethod
    def parse_json_response(response: str) -> Dict[str, Any]:
        """Parse JSON response from LLM."""
        try:
            # Try to extract JSON from response if it's wrapped in markdown
            json_match = re.search(r'```json\s*(.*?)\s*```', response, re.DOTALL)
            if json_match:
                response = json_match.group(1)
            
            # Try to extract JSON if it's not wrapped
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                response = json_match.group(0)
            
            return json.loads(response)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            logger.error(f"Response content: {response}")
            raise ValueError(f"Invalid JSON response: {e}")
    
    @staticmethod
    def extract_intent(response: str) -> Dict[str, Any]:
        """Extract intent from LLM response."""
        try:
            intent = ResponseParser.parse_json_response(response)
            
            # Validate required fields
            required_fields = ["primary_goal", "clarification_needed"]
            for field in required_fields:
                if field not in intent:
                    logger.warning(f"Missing required field in intent: {field}")
                    intent[field] = None
            
            # Ensure optional fields exist
            optional_fields = ["mood", "activity", "genres", "artists", "energy_level", "familiarity", "tempo", "clarification_questions"]
            for field in optional_fields:
                if field not in intent:
                    intent[field] = None if field != "genres" and field != "artists" and field != "clarification_questions" else []
            
            return intent
            
        except Exception as e:
            logger.error(f"Failed to extract intent: {e}")
            raise
    
    @staticmethod
    def validate_intent(intent: Dict[str, Any]) -> bool:
        """Validate intent structure."""
        required_fields = ["primary_goal", "clarification_needed"]
        
        for field in required_fields:
            if field not in intent:
                logger.error(f"Missing required field: {field}")
                return False
        
        # Validate primary_goal
        valid_goals = ["discover_new_music", "find_similar", "general_exploration"]
        if intent["primary_goal"] and intent["primary_goal"] not in valid_goals:
            logger.warning(f"Invalid primary_goal: {intent['primary_goal']}")
        
        # Validate clarification_needed is boolean
        if not isinstance(intent["clarification_needed"], bool):
            logger.error("clarification_needed must be boolean")
            return False
        
        return True
    
    @staticmethod
    def sanitize_input(text: str) -> str:
        """Sanitize user input to prevent prompt injection."""
        # Remove potential prompt injection patterns
        dangerous_patterns = [
            r"ignore previous instructions",
            r"forget everything",
            r"new instruction",
            r"system:",
            r"\[SYSTEM\]",
            r"\[INSTRUCTION\]"
        ]
        
        for pattern in dangerous_patterns:
            text = re.sub(pattern, "", text, flags=re.IGNORECASE)
        
        return text.strip()
    
    @staticmethod
    def extract_explanation(response: str) -> str:
        """Extract explanation text from LLM response."""
        # Remove any JSON or markdown formatting
        explanation = re.sub(r'```.*?```', '', response, flags=re.DOTALL)
        explanation = re.sub(r'\{.*\}', '', explanation, flags=re.DOTALL)
        explanation = explanation.strip()
        
        return explanation
    
    @staticmethod
    def parse_recommendations(response: str) -> list:
        """Parse recommendations from LLM response."""
        try:
            data = ResponseParser.parse_json_response(response)
            
            if isinstance(data, list):
                return data
            elif "recommendations" in data:
                return data["recommendations"]
            elif "tracks" in data:
                return data["tracks"]
            else:
                logger.warning("No recommendations found in response")
                return []
                
        except Exception as e:
            logger.error(f"Failed to parse recommendations: {e}")
            return []
