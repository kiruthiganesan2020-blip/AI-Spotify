from typing import Dict, Any, List
from loguru import logger

from app.llm.client import get_llm_client
from app.llm.prompts import PromptBuilder


class ConversationSummarizer:
    """Summarize conversations for context management."""
    
    def __init__(self):
        self.llm_client = get_llm_client()
    
    async def summarize_conversation(
        self,
        conversation_history: List[Dict],
        max_length: int = 200
    ) -> str:
        """
        Summarize a conversation history.
        
        Args:
            conversation_history: List of conversation messages
            max_length: Maximum length of summary
        
        Returns:
            Conversation summary
        """
        try:
            if not conversation_history:
                return "No conversation history."
            
            # Build summary prompt
            prompt = self._build_summary_prompt(conversation_history, max_length)
            
            # Generate summary
            summary = await self.llm_client.generate(prompt)
            
            logger.info("Generated conversation summary")
            return summary
            
        except Exception as e:
            logger.error(f"Error summarizing conversation: {e}")
            return self._fallback_summary(conversation_history)
    
    def _build_summary_prompt(
        self,
        conversation_history: List[Dict],
        max_length: int
    ) -> str:
        """Build prompt for conversation summarization."""
        # Format conversation history
        history_text = "\n".join([
            f"{msg['role']}: {msg['content']}"
            for msg in conversation_history[-10:]  # Last 10 messages
        ])
        
        prompt = f"""Summarize the following conversation about music discovery in {max_length} words or less.

Conversation:
{history_text}

Focus on:
- User's music preferences
- Current mood/activity context
- Any specific genres or artists mentioned
- Feedback on recommendations

Summary:"""
        
        return prompt
    
    def _fallback_summary(self, conversation_history: List[Dict]) -> str:
        """Generate a simple summary without LLM."""
        if not conversation_history:
            return "No conversation history."
        
        # Count messages by role
        user_messages = [msg for msg in conversation_history if msg["role"] == "user"]
        assistant_messages = [msg for msg in conversation_history if msg["role"] == "assistant"]
        
        # Extract key information
        genres = set()
        artists = set()
        
        for msg in conversation_history:
            intent = msg.get("intent", {})
            if intent.get("genres"):
                genres.update(intent["genres"])
            if intent.get("artists"):
                artists.update(intent["artists"])
        
        summary_parts = []
        summary_parts.append(f"Conversation with {len(user_messages)} user messages.")
        
        if genres:
            summary_parts.append(f"Genres mentioned: {', '.join(list(genres)[:3])}")
        
        if artists:
            summary_parts.append(f"Artists mentioned: {', '.join(list(artists)[:3])}")
        
        return " ".join(summary_parts)
    
    async def extract_key_preferences(
        self,
        conversation_history: List[Dict]
    ) -> Dict[str, Any]:
        """
        Extract key preferences from conversation history.
        
        Args:
            conversation_history: List of conversation messages
        
        Returns:
            Dictionary of key preferences
        """
        preferences = {
            "genres": [],
            "artists": [],
            "moods": [],
            "activities": [],
            "energy_levels": []
        }
        
        for msg in conversation_history:
            intent = msg.get("intent", {})
            
            if intent.get("genres"):
                preferences["genres"].extend(intent["genres"])
            
            if intent.get("artists"):
                preferences["artists"].extend(intent["artists"])
            
            if intent.get("mood"):
                preferences["moods"].append(intent["mood"])
            
            if intent.get("activity"):
                preferences["activities"].append(intent["activity"])
            
            if intent.get("energy_level"):
                preferences["energy_levels"].append(intent["energy_level"])
        
        # Remove duplicates and sort by frequency
        for key in preferences:
            preferences[key] = list(set(preferences[key]))
        
        logger.info(f"Extracted preferences: {preferences}")
        return preferences
    
    async def condense_history(
        self,
        conversation_history: List[Dict],
        target_length: int = 5
    ) -> List[Dict]:
        """
        Condense conversation history to target length.
        
        Args:
            conversation_history: List of conversation messages
            target_length: Target number of messages to keep
        
        Returns:
            Condensed conversation history
        """
        if len(conversation_history) <= target_length:
            return conversation_history
        
        # Keep first 2 and last target_length-2 messages
        condensed = (
            conversation_history[:2] +
            conversation_history[-(target_length - 2):]
        )
        
        # Add a summary message in between
        summary = await self.summarize_conversation(
            conversation_history[2:-(target_length - 2)]
        )
        
        condensed.insert(2, {
            "role": "system",
            "content": f"[Conversation summary: {summary}]"
        })
        
        logger.info(f"Condensed history from {len(conversation_history)} to {len(condensed)} messages")
        return condensed


# Global conversation summarizer instance
conversation_summarizer = ConversationSummarizer()
