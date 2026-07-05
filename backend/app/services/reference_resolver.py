from typing import Dict, Any, List, Optional
from loguru import logger
import re


class ReferenceResolver:
    """Resolve references in user messages to previous context."""
    
    # Reference patterns
    REFERENCE_PATTERNS = {
        "more_like_that": [
            r"more like that",
            r"more like this",
            r"similar to this",
            r"more of these",
            r"more songs like this"
        ],
        "less_like_that": [
            r"less like that",
            r"less like this",
            r"nothing like this",
            r"avoid this style"
        ],
        "same_artist": [
            r"more from this artist",
            r"same artist",
            r"more by them",
            r"other songs by"
        ],
        "same_genre": [
            r"more in this genre",
            r"same genre",
            r"more like this style"
        ],
        "different_mood": [
            r"something different",
            r"change the mood",
            r"different vibe",
            r"switch it up"
        ],
        "faster": [
            r"faster",
            r"more energetic",
            r"speed it up",
            r"higher energy"
        ],
        "slower": [
            r"slower",
            r"more chill",
            r"calm it down",
            r"lower energy"
        ]
    }
    
    def __init__(self):
        self.compiled_patterns = self._compile_patterns()
    
    def _compile_patterns(self) -> Dict[str, List[re.Pattern]]:
        """Compile regex patterns for matching."""
        compiled = {}
        for ref_type, patterns in self.REFERENCE_PATTERNS.items():
            compiled[ref_type] = [re.compile(pattern, re.IGNORECASE) for pattern in patterns]
        return compiled
    
    def detect_reference(self, message: str) -> Optional[str]:
        """
        Detect if the message contains a reference to previous context.
        
        Args:
            message: User's message
        
        Returns:
            Reference type or None if no reference detected
        """
        for ref_type, patterns in self.compiled_patterns.items():
            for pattern in patterns:
                if pattern.search(message):
                    logger.info(f"Detected reference: {ref_type}")
                    return ref_type
        
        return None
    
    def resolve_reference(
        self,
        reference_type: str,
        last_recommendations: List[Dict],
        current_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Resolve a reference to update the context.
        
        Args:
            reference_type: Type of reference detected
            last_recommendations: Last set of recommendations
            current_context: Current conversation context
        
        Returns:
            Updated context based on reference
        """
        updated_context = current_context.copy()
        
        if reference_type == "more_like_that":
            if last_recommendations:
                # Use last recommendation as seed
                top_track = last_recommendations[0]
                updated_context["artists"] = updated_context.get("artists", []) + top_track.get("artists", [])
                updated_context["familiarity"] = "novel"
        
        elif reference_type == "less_like_that":
            if last_recommendations:
                # Avoid artists from last recommendation
                last_artists = [artist for track in last_recommendations for artist in track.get("artists", [])]
                updated_context["avoid_artists"] = last_artists
                updated_context["familiarity"] = "novel"
        
        elif reference_type == "same_artist":
            if last_recommendations:
                top_track = last_recommendations[0]
                updated_context["artists"] = top_track.get("artists", [])
                updated_context["familiarity"] = "mixed"
        
        elif reference_type == "same_genre":
            if last_recommendations:
                # Infer genres from last recommendations (would need audio features)
                updated_context["familiarity"] = "novel"
        
        elif reference_type == "different_mood":
            # Invert current mood
            current_mood = updated_context.get("mood")
            mood_opposites = {
                "happy": "sad",
                "sad": "happy",
                "energetic": "calm",
                "calm": "energetic",
                "upbeat": "melancholic",
                "melancholic": "upbeat"
            }
            if current_mood in mood_opposites:
                updated_context["mood"] = mood_opposites[current_mood]
        
        elif reference_type == "faster":
            updated_context["energy_level"] = "high"
            updated_context["tempo"] = "fast"
        
        elif reference_type == "slower":
            updated_context["energy_level"] = "low"
            updated_context["tempo"] = "slow"
        
        logger.info(f"Resolved reference '{reference_type}': {updated_context}")
        return updated_context
    
    def extract_modifiers(self, message: str) -> Dict[str, Any]:
        """
        Extract modifiers from the message (e.g., "make it more upbeat").
        
        Args:
            message: User's message
        
        Returns:
            Dictionary of modifiers
        """
        modifiers = {}
        
        # Check for intensity modifiers
        if re.search(r"(very|really|extremely|quite)", message, re.IGNORECASE):
            modifiers["intensity"] = "high"
        
        # Check for quantity modifiers
        quantity_match = re.search(r"(\d+)\s*(more|songs|tracks)", message, re.IGNORECASE)
        if quantity_match:
            modifiers["quantity"] = int(quantity_match.group(1))
        
        # Check for negation
        if re.search(r"(don't|do not|never|no)", message, re.IGNORECASE):
            modifiers["negation"] = True
        
        return modifiers


# Global reference resolver instance
reference_resolver = ReferenceResolver()
