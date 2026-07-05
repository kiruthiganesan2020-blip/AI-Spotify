from typing import Dict, Any, List, Optional
from loguru import logger
from enum import Enum


class ConversationState(Enum):
    """States for conversation state machine."""
    INITIALIZING = "initializing"
    GATHERING_CONTEXT = "gathering_context"
    GENERATING_RECOMMENDATIONS = "generating_recommendations"
    WAITING_FEEDBACK = "waiting_feedback"
    REFINING = "refining"
    CLARIFYING = "clarifying"
    COMPLETED = "completed"


class ConversationStateMachine:
    """Manage conversation state transitions."""
    
    def __init__(self):
        self.current_state = ConversationState.INITIALIZING
        self.state_history = []
        self.context_requirements = {
            ConversationState.GATHERING_CONTEXT: ["mood", "activity"],
            ConversationState.GENERATING_RECOMMENDATIONS: ["genres", "artists"],
        }
    
    def transition_to(self, new_state: ConversationState, context: Dict[str, Any] = None) -> bool:
        """
        Transition to a new state.
        
        Args:
            new_state: Target state
            context: Current context for validation
        
        Returns:
            True if transition was successful
        """
        if not self._can_transition(new_state, context):
            logger.warning(f"Cannot transition from {self.current_state} to {new_state}")
            return False
        
        self.state_history.append(self.current_state)
        self.current_state = new_state
        logger.info(f"Transitioned to state: {new_state}")
        return True
    
    def _can_transition(self, new_state: ConversationState, context: Dict[str, Any] = None) -> bool:
        """Check if transition is valid."""
        # Define valid transitions
        valid_transitions = {
            ConversationState.INITIALIZING: [
                ConversationState.GATHERING_CONTEXT,
                ConversationState.GENERATING_RECOMMENDATIONS
            ],
            ConversationState.GATHERING_CONTEXT: [
                ConversationState.GENERATING_RECOMMENDATIONS,
                ConversationState.CLARIFYING
            ],
            ConversationState.GENERATING_RECOMMENDATIONS: [
                ConversationState.WAITING_FEEDBACK,
                ConversationState.REFINING,
                ConversationState.COMPLETED
            ],
            ConversationState.WAITING_FEEDBACK: [
                ConversationState.REFINING,
                ConversationState.GENERATING_RECOMMENDATIONS,
                ConversationState.COMPLETED
            ],
            ConversationState.REFINING: [
                ConversationState.GENERATING_RECOMMENDATIONS,
                ConversationState.WAITING_FEEDBACK,
                ConversationState.COMPLETED
            ],
            ConversationState.CLARIFYING: [
                ConversationState.GATHERING_CONTEXT,
                ConversationState.GENERATING_RECOMMENDATIONS
            ],
            ConversationState.COMPLETED: [
                ConversationState.GATHERING_CONTEXT,
                ConversationState.GENERATING_RECOMMENDATIONS
            ]
        }
        
        return new_state in valid_transitions.get(self.current_state, [])
    
    def get_current_state(self) -> ConversationState:
        """Get current conversation state."""
        return self.current_state
    
    def get_state_history(self) -> List[ConversationState]:
        """Get history of states."""
        return self.state_history
    
    def reset(self):
        """Reset the state machine to initial state."""
        self.current_state = ConversationState.INITIALIZING
        self.state_history = []
        logger.info("Conversation state machine reset")
    
    def get_missing_context(self, context: Dict[str, Any]) -> List[str]:
        """
        Get missing context requirements for current state.
        
        Args:
            context: Current context
        
        Returns:
            List of missing context keys
        """
        required = self.context_requirements.get(self.current_state, [])
        missing = [key for key in required if not context.get(key)]
        return missing
    
    def should_ask_clarification(self, context: Dict[str, Any]) -> bool:
        """
        Determine if clarification is needed.
        
        Args:
            context: Current context
        
        Returns:
            True if clarification needed
        """
        missing = self.get_missing_context(context)
        return len(missing) > 0
    
    def get_clarification_questions(self, context: Dict[str, Any]) -> List[str]:
        """
        Get clarification questions based on missing context.
        
        Args:
            context: Current context
        
        Returns:
            List of clarification questions
        """
        missing = self.get_missing_context(context)
        questions = []
        
        question_map = {
            "mood": "What mood are you in right now?",
            "activity": "What are you doing while listening?",
            "genres": "Do you have any favorite genres?",
            "artists": "Are there any specific artists you like?"
        }
        
        for key in missing:
            if key in question_map:
                questions.append(question_map[key])
        
        return questions[:3]  # Limit to 3 questions


# Global conversation state machine instance
conversation_state_machine = ConversationStateMachine()
