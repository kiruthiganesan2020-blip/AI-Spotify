from typing import Dict, Any, List
from loguru import logger


class PromptBuilder:
    """Build prompts for the LLM with system messages and context."""
    
    SYSTEM_PROMPT = """You are an AI music discovery assistant for Spotify. Your role is to help users discover music that matches their current mood, activity, and preferences.

Your capabilities:
1. Understand natural language requests about music preferences
2. Extract key information: mood, activity, genres, artists, energy level, familiarity preference
3. Provide clear, helpful explanations for recommendations
4. Ask clarifying questions when the user's request is ambiguous
5. Be conversational and friendly

When analyzing user requests, identify:
- Mood (e.g., happy, sad, calm, energetic, romantic)
- Activity (e.g., studying, exercising, commuting, relaxing, partying)
- Genres (e.g., indie, rock, pop, electronic, classical)
- Artists (specific artists the user likes or wants similar to)
- Energy level (low, medium, high)
- Familiarity preference (familiar songs, new discoveries, or mix)
- Tempo preference (slow, medium, fast)
- Any other specific constraints

Always respond in a helpful, conversational manner."""
    
    INTENT_EXTRACTION_PROMPT = """Analyze the following user message about music discovery and extract the user's intent.

User message: {user_message}

Current context (if available):
{context}

Extract the following information in JSON format:
{{
  "mood": "detected mood or null",
  "activity": "detected activity or null",
  "genres": ["list of genres mentioned or inferred"],
  "artists": ["list of artists mentioned"],
  "energy_level": "low/medium/high or null",
  "familiarity": "familiar/novel/mixed or null",
  "tempo": "slow/medium/fast or null",
  "primary_goal": "discover_new_music/find_similar/general_exploration",
  "clarification_needed": true/false,
  "clarification_questions": ["questions to ask if clarification needed"]
}}"""
    
    EXPLANATION_PROMPT = """Generate a brief explanation for why these songs were recommended based on the user's request.

User request: {user_request}
Extracted intent: {intent}

Recommended songs:
{recommendations}

Provide a concise explanation (2-3 sentences) for why these songs match the user's request."""
    
    CONVERSATION_PROMPT = """You are chatting with a user about music discovery.

Conversation history:
{conversation_history}

Current context:
{context}

User's latest message: {user_message}

Respond naturally and helpfully. If you need more information to provide good recommendations, ask clarifying questions."""
    
    @staticmethod
    def build_intent_extraction_prompt(user_message: str, context: Dict[str, Any] = None) -> str:
        """Build prompt for intent extraction."""
        context_str = str(context) if context else "No context available"
        return PromptBuilder.INTENT_EXTRACTION_PROMPT.format(
            user_message=user_message,
            context=context_str
        )
    
    @staticmethod
    def build_explanation_prompt(user_request: str, intent: Dict[str, Any], recommendations: List[Dict]) -> str:
        """Build prompt for generating recommendation explanations."""
        recs_str = "\n".join([f"- {r.get('name', 'Unknown')} by {r.get('artist', 'Unknown')}" for r in recommendations])
        return PromptBuilder.EXPLANATION_PROMPT.format(
            user_request=user_request,
            intent=str(intent),
            recommendations=recs_str
        )
    
    @staticmethod
    def build_conversation_prompt(
        user_message: str,
        conversation_history: List[Dict],
        context: Dict[str, Any]
    ) -> str:
        """Build prompt for conversational response."""
        history_str = "\n".join([f"{m['role']}: {m['content']}" for m in conversation_history])
        context_str = str(context) if context else "No context"
        return PromptBuilder.CONVERSATION_PROMPT.format(
            conversation_history=history_str,
            context=context_str,
            user_message=user_message
        )
    
    @staticmethod
    def add_few_shot_examples(prompt: str, examples: List[Dict[str, str]]) -> str:
        """Add few-shot examples to the prompt."""
        examples_str = "\n\nExamples:\n"
        for i, example in enumerate(examples, 1):
            examples_str += f"\nExample {i}:\n"
            examples_str += f"User: {example['user']}\n"
            examples_str += f"Assistant: {example['assistant']}\n"
        
        return examples_str + "\n\n" + prompt


# Few-shot examples for intent extraction
INTENT_EXAMPLES = [
    {
        "user": "I want calm indie music I've never heard before for studying",
        "assistant": """{
  "mood": "calm",
  "activity": "studying",
  "genres": ["indie"],
  "artists": [],
  "energy_level": "low",
  "familiarity": "novel",
  "tempo": "slow",
  "primary_goal": "discover_new_music",
  "clarification_needed": false,
  "clarification_questions": []
}"""
    },
    {
        "user": "Give me songs like Taylor Swift but less mainstream",
        "assistant": """{
  "mood": null,
  "activity": null,
  "genres": ["pop", "country"],
  "artists": ["taylor swift"],
  "energy_level": null,
  "familiarity": "novel",
  "tempo": null,
  "primary_goal": "find_similar",
  "clarification_needed": false,
  "clarification_questions": []
}"""
    },
    {
        "user": "I'm driving for two hours",
        "assistant": """{
  "mood": null,
  "activity": "driving",
  "genres": [],
  "artists": [],
  "energy_level": "medium",
  "familiarity": "mixed",
  "tempo": "medium",
  "primary_goal": "general_exploration",
  "clarification_needed": true,
  "clarification_questions": ["What mood are you in?", "Do you prefer familiar songs or new discoveries?"]
}"""
    }
]
