from typing import Dict, Any, Optional, List
from loguru import logger

from sqlalchemy.ext.asyncio import AsyncSession

from app.services.session_manager import session_manager
from app.services.intent_analyzer import intent_analyzer
from app.services.recommendation_engine import recommendation_engine
from app.services.spotify_client import SpotifyClient
from app.services.reference_resolver import reference_resolver
from app.services.conversation_state import conversation_state_machine, ConversationState
from app.services.conversation_summarizer import conversation_summarizer
from app.llm.client import get_llm_client
from app.llm.prompts import PromptBuilder
from app.llm.parser import ResponseParser


class ConversationOrchestrator:
    """Orchestrate conversation flow between user and AI assistant."""
    
    def __init__(self):
        self.llm_client = get_llm_client()
        self.parser = ResponseParser()
        self.state_machine = conversation_state_machine
    
    async def process_message(
        self,
        user_message: str,
        session_id: Optional[str],
        user_id: str,
        user_access_token: Optional[str],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """
        Process a user message and generate a response.
        
        Args:
            user_message: User's message
            session_id: Existing session ID (or None for new session)
            user_id: User ID
            user_access_token: Spotify access token
            db: Database session
        
        Returns:
            Response with reply, recommendations, and context
        """
        try:
            # Get or create session
            if session_id:
                session = await session_manager.get_session(session_id, db)
                if not session:
                    session = await session_manager.create_session(user_id, db)
                    session_id = str(session.id)
            else:
                # Get active session or create new one
                session = await session_manager.get_active_session_for_user(user_id, db)
                if session:
                    session_id = str(session.id)
                else:
                    session = await session_manager.create_session(user_id, db)
                    session_id = str(session.id)
            
            # Get current context
            context_manager = session_manager.get_context_manager(session_id)
            if not context_manager:
                from app.llm.context import ContextManager
                context_manager = ContextManager()
            
            current_context = context_manager.get_context()
            
            # Get conversation history
            conversation_history = await session_manager.get_conversation_history(session_id, db)
            
            # Check for references to previous context
            reference_type = reference_resolver.detect_reference(user_message)
            if reference_type and conversation_history:
                # Get last recommendations from history
                last_recommendations = []
                for msg in reversed(conversation_history):
                    if msg.get("recommendations"):
                        last_recommendations = msg["recommendations"]
                        break
                
                # Resolve reference
                current_context = reference_resolver.resolve_reference(
                    reference_type,
                    last_recommendations,
                    current_context
                )
            
            # Add user message to conversation history
            await session_manager.add_conversation_message(
                session_id,
                "user",
                user_message,
                db=db
            )
            
            # Analyze intent
            intent = await intent_analyzer.analyze_intent(
                user_message,
                current_context
            )
            
            # Check if clarification is needed
            if intent.get("clarification_needed"):
                clarification_questions = intent_analyzer.get_clarification_questions(intent)
                reply = self._generate_clarification_response(clarification_questions)
                
                await session_manager.add_conversation_message(
                    session_id,
                    "assistant",
                    reply,
                    intent=intent,
                    db=db
                )
                
                return {
                    "reply": reply,
                    "recommendations": [],
                    "context": current_context,
                    "session_id": session_id,
                    "clarification_needed": True
                }
            
            # Update context with new intent
            updated_context = context_manager.update_context(intent)
            await session_manager.update_session_context(session_id, updated_context, db)
            
            # Generate recommendations
            spotify_client = SpotifyClient(user_access_token)
            recommendation_engine.set_spotify_client(spotify_client)
            
            recommendations = await recommendation_engine.generate_recommendations(
                intent,
                limit=10,
                user_access_token=user_access_token
            )
            
            # Generate explanation
            explanation = await recommendation_engine.generate_explanation(
                user_message,
                intent,
                recommendations
            )
            
            # Build conversational response
            conversation_history = await session_manager.get_conversation_history(session_id, db)
            
            # Condense history if too long
            if len(conversation_history) > 10:
                conversation_history = await conversation_summarizer.condense_history(conversation_history)
            
            reply = await self._generate_conversational_response(
                user_message,
                intent,
                recommendations,
                explanation,
                conversation_history,
                updated_context
            )
            
            # Add assistant message to conversation history
            await session_manager.add_conversation_message(
                session_id,
                "assistant",
                reply,
                intent=intent,
                recommendations=recommendations,
                db=db
            )
            
            return {
                "reply": reply,
                "recommendations": recommendations,
                "context": updated_context,
                "session_id": session_id,
                "clarification_needed": False
            }
            
        except Exception as e:
            logger.error(f"Conversation orchestration error: {e}")
            raise
    
    def _generate_clarification_response(self, questions: List[str]) -> str:
        """Generate a response asking for clarification."""
        if not questions:
            return "Could you tell me more about what kind of music you're looking for?"
        
        response = "I'd like to help you find the perfect music. "
        if len(questions) == 1:
            response += questions[0]
        else:
            response += " ".join(questions[:-1]) + " " + questions[-1]
        
        return response
    
    async def _generate_conversational_response(
        self,
        user_message: str,
        intent: Dict[str, Any],
        recommendations: List[Dict],
        explanation: str,
        conversation_history: List[Dict],
        context: Dict[str, Any]
    ) -> str:
        """
        Generate a conversational response using the LLM.
        
        Args:
            user_message: User's message
            intent: Extracted intent
            recommendations: Recommended tracks
            explanation: Generated explanation
            conversation_history: Conversation history
            context: Current context
        
        Returns:
            Conversational response
        """
        try:
            # Build prompt with context
            prompt = PromptBuilder.build_conversation_prompt(
                user_message,
                conversation_history[-10:],  # Last 10 messages
                context
            )
            
            # Add recommendation info to prompt
            if recommendations:
                rec_info = f"\n\nI found {len(recommendations)} tracks for you: {explanation}"
                prompt += rec_info
            
            # Generate response
            response = await self.llm_client.generate(prompt)
            
            return response
            
        except Exception as e:
            logger.error(f"Error generating conversational response: {e}")
            # Fallback to explanation
            return f"{explanation} Here are some tracks I think you'll enjoy!"
    
    async def handle_feedback(
        self,
        session_id: str,
        track_uri: str,
        feedback_type: str,
        reason: Optional[str],
        user_id: str,
        db: AsyncSession
    ) -> bool:
        """
        Handle user feedback on recommendations.
        
        Args:
            session_id: Session ID
            track_uri: Spotify track URI
            feedback_type: Type of feedback (positive, negative, skip)
            reason: User-provided reason
            user_id: User ID
            db: Database session
        
        Returns:
            Success status
        """
        try:
            from app.models.feedback import Feedback
            
            # Get current context
            context_manager = session_manager.get_context_manager(session_id)
            context_snapshot = context_manager.to_json() if context_manager else "{}"
            
            # Create feedback record
            feedback = Feedback(
                user_id=uuid.UUID(user_id),
                session_id=uuid.UUID(session_id),
                track_uri=track_uri,
                feedback_type=feedback_type,
                reason=reason,
                context_snapshot=context_snapshot
            )
            
            db.add(feedback)
            await db.commit()
            
            logger.info(f"Recorded {feedback_type} feedback for track {track_uri}")
            
            # Update context based on feedback (simple implementation)
            if feedback_type == "negative":
                # Could adjust context to avoid similar recommendations
                pass
            elif feedback_type == "positive":
                # Could reinforce current context
                pass
            
            return True
            
        except Exception as e:
            logger.error(f"Error handling feedback: {e}")
            await db.rollback()
            return False
    
    async def refine_recommendations(
        self,
        session_id: str,
        refinement_request: str,
        user_access_token: Optional[str],
        db: AsyncSession
    ) -> Dict[str, Any]:
        """
        Refine recommendations based on user feedback.
        
        Args:
            session_id: Session ID
            refinement_request: User's refinement request
            user_access_token: Spotify access token
            db: Database session
        
        Returns:
            Updated recommendations
        """
        try:
            # Get current context
            context_manager = session_manager.get_context_manager(session_id)
            current_context = context_manager.get_context()
            
            # Analyze refinement request
            refinement_intent = await intent_analyzer.analyze_intent(
                refinement_request,
                current_context
            )
            
            # Update context
            updated_context = context_manager.update_context(refinement_intent)
            await session_manager.update_session_context(session_id, updated_context, db)
            
            # Generate new recommendations
            spotify_client = SpotifyClient(user_access_token)
            recommendation_engine.set_spotify_client(spotify_client)
            
            recommendations = await recommendation_engine.generate_recommendations(
                updated_context,
                limit=10,
                user_access_token=user_access_token
            )
            
            explanation = await recommendation_engine.generate_explanation(
                refinement_request,
                updated_context,
                recommendations
            )
            
            return {
                "recommendations": recommendations,
                "explanation": explanation,
                "context": updated_context
            }
            
        except Exception as e:
            logger.error(f"Error refining recommendations: {e}")
            raise


# Global conversation orchestrator instance
conversation_orchestrator = ConversationOrchestrator()
