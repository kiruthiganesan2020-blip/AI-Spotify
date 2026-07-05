from typing import Dict, Any, Optional
from loguru import logger
import uuid
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.session import Session
from app.models.conversation import Conversation
from app.models.user import User
from app.llm.context import ContextManager


class SessionManager:
    """Manage user sessions and conversation state."""
    
    def __init__(self):
        self.context_managers: Dict[str, ContextManager] = {}
    
    async def create_session(
        self,
        user_id: str,
        db: AsyncSession
    ) -> Session:
        """
        Create a new session for a user.
        
        Args:
            user_id: User ID
            db: Database session
        
        Returns:
            Created session object
        """
        try:
            session = Session(
                user_id=user_id,
                current_context={},
                is_active="active"
            )
            
            db.add(session)
            await db.commit()
            await db.refresh(session)
            
            # Initialize context manager for this session
            self.context_managers[str(session.id)] = ContextManager()
            
            logger.info(f"Created session {session.id} for user {user_id}")
            return session
            
        except Exception as e:
            logger.error(f"Error creating session: {e}")
            await db.rollback()
            raise
    
    async def get_session(
        self,
        session_id: str,
        db: AsyncSession
    ) -> Optional[Session]:
        """
        Get a session by ID.
        
        Args:
            session_id: Session ID
            db: Database session
        
        Returns:
            Session object or None
        """
        try:
            result = await db.execute(
                select(Session).where(Session.id == uuid.UUID(session_id))
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting session: {e}")
            return None
    
    async def update_session_context(
        self,
        session_id: str,
        context: Dict[str, Any],
        db: AsyncSession
    ) -> Session:
        """
        Update session context.
        
        Args:
            session_id: Session ID
            context: New context data
            db: Database session
        
        Returns:
            Updated session object
        """
        try:
            session = await self.get_session(session_id, db)
            if not session:
                raise ValueError(f"Session {session_id} not found")
            
            # Update in-memory context manager
            if session_id in self.context_managers:
                self.context_managers[session_id].update_context(context)
            
            # Update database
            session.current_context = context
            session.last_activity_at = datetime.utcnow()
            
            await db.commit()
            await db.refresh(session)
            
            logger.info(f"Updated context for session {session_id}")
            return session
            
        except Exception as e:
            logger.error(f"Error updating session context: {e}")
            await db.rollback()
            raise
    
    async def end_session(
        self,
        session_id: str,
        db: AsyncSession
    ) -> Session:
        """
        End a session.
        
        Args:
            session_id: Session ID
            db: Database session
        
        Returns:
            Updated session object
        """
        try:
            session = await self.get_session(session_id, db)
            if not session:
                raise ValueError(f"Session {session_id} not found")
            
            session.is_active = "ended"
            session.ended_at = datetime.utcnow()
            
            await db.commit()
            await db.refresh(session)
            
            # Remove context manager
            if session_id in self.context_managers:
                del self.context_managers[session_id]
            
            logger.info(f"Ended session {session_id}")
            return session
            
        except Exception as e:
            logger.error(f"Error ending session: {e}")
            await db.rollback()
            raise
    
    def get_context_manager(self, session_id: str) -> Optional[ContextManager]:
        """Get the context manager for a session."""
        return self.context_managers.get(session_id)
    
    async def add_conversation_message(
        self,
        session_id: str,
        role: str,
        content: str,
        intent: Optional[Dict[str, Any]] = None,
        recommendations: Optional[list] = None,
        db: AsyncSession = None
    ) -> Conversation:
        """
        Add a message to the conversation history.
        
        Args:
            session_id: Session ID
            role: Message role (user, assistant, system)
            content: Message content
            intent: Extracted intent (for user messages)
            recommendations: Recommended tracks (for assistant messages)
            db: Database session
        
        Returns:
            Created conversation object
        """
        try:
            conversation = Conversation(
                session_id=uuid.UUID(session_id),
                role=role,
                content=content,
                intent=intent,
                recommendations=recommendations
            )
            
            db.add(conversation)
            await db.commit()
            await db.refresh(conversation)
            
            logger.info(f"Added {role} message to session {session_id}")
            return conversation
            
        except Exception as e:
            logger.error(f"Error adding conversation message: {e}")
            await db.rollback()
            raise
    
    async def get_conversation_history(
        self,
        session_id: str,
        db: AsyncSession,
        limit: int = 50
    ) -> list:
        """
        Get conversation history for a session.
        
        Args:
            session_id: Session ID
            db: Database session
            limit: Maximum number of messages
        
        Returns:
            List of conversation messages
        """
        try:
            result = await db.execute(
                select(Conversation)
                .where(Conversation.session_id == uuid.UUID(session_id))
                .order_by(Conversation.created_at)
                .limit(limit)
            )
            conversations = result.scalars().all()
            
            return [
                {
                    "role": conv.role,
                    "content": conv.content,
                    "intent": conv.intent,
                    "recommendations": conv.recommendations,
                    "created_at": conv.created_at.isoformat()
                }
                for conv in conversations
            ]
            
        except Exception as e:
            logger.error(f"Error getting conversation history: {e}")
            return []
    
    async def get_active_session_for_user(
        self,
        user_id: str,
        db: AsyncSession
    ) -> Optional[Session]:
        """
        Get the active session for a user.
        
        Args:
            user_id: User ID
            db: Database session
        
        Returns:
            Active session or None
        """
        try:
            result = await db.execute(
                select(Session)
                .where(Session.user_id == uuid.UUID(user_id))
                .where(Session.is_active == "active")
                .order_by(Session.last_activity_at.desc())
                .limit(1)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"Error getting active session: {e}")
            return None


# Global session manager instance
session_manager = SessionManager()
