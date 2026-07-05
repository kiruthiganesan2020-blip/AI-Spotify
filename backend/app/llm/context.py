from typing import Dict, Any, Optional
from loguru import logger
import json


class ContextManager:
    """Manage conversation context and user preferences."""
    
    def __init__(self):
        self.current_context: Dict[str, Any] = {
            "mood": None,
            "activity": None,
            "energy_level": None,
            "familiarity": "mixed",
            "genres": [],
            "artists": [],
            "tempo": None,
            "primary_goal": None
        }
    
    def update_context(self, new_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update context with new information."""
        for key, value in new_data.items():
            if value is not None and value != []:
                # Handle lists (append instead of replace)
                if key in ["genres", "artists"] and isinstance(value, list):
                    if key not in self.current_context or not isinstance(self.current_context[key], list):
                        self.current_context[key] = []
                    self.current_context[key].extend([v for v in value if v not in self.current_context[key]])
                else:
                    self.current_context[key] = value
        
        logger.info(f"Context updated: {self.current_context}")
        return self.current_context
    
    def get_context(self) -> Dict[str, Any]:
        """Get current context."""
        return self.current_context.copy()
    
    def clear_context(self):
        """Clear all context."""
        self.current_context = {
            "mood": None,
            "activity": None,
            "energy_level": None,
            "familiarity": "mixed",
            "genres": [],
            "artists": [],
            "tempo": None,
            "primary_goal": None
        }
        logger.info("Context cleared")
    
    def merge_with_preferences(self, user_preferences: Dict[str, Any]) -> Dict[str, Any]:
        """Merge current context with long-term user preferences."""
        merged = self.current_context.copy()
        
        for key, value in user_preferences.items():
            if value and (key not in merged or not merged[key]):
                merged[key] = value
        
        return merged
    
    def to_string(self) -> str:
        """Convert context to string for LLM prompt."""
        parts = []
        for key, value in self.current_context.items():
            if value:
                if isinstance(value, list):
                    value_str = ", ".join(value) if value else "None"
                else:
                    value_str = str(value)
                parts.append(f"{key}: {value_str}")
        
        return "\n".join(parts) if parts else "No context available"
    
    def to_json(self) -> str:
        """Convert context to JSON string."""
        return json.dumps(self.current_context)
    
    def from_json(self, json_str: str):
        """Load context from JSON string."""
        try:
            self.current_context = json.loads(json_str)
            logger.info(f"Context loaded from JSON: {self.current_context}")
        except json.JSONDecodeError as e:
            logger.error(f"Failed to load context from JSON: {e}")
            raise
