"""
Conversation Service - Business logic for conversation management
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import Optional, List
from datetime import datetime
import logging

from app.models.conversation import ConversationSession, Message
from app.schemas.conversation import SessionCreate, SessionUpdate, MessageCreate

logger = logging.getLogger(__name__)


class ConversationService:
    """Service class for conversation operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_session(self, user_id: str, session_data: SessionCreate) -> ConversationSession:
        """Create a new conversation session."""
        session = ConversationSession(
            user_id=user_id,
            title=session_data.title or "New Conversation"
        )
        
        self.db.add(session)
        await self.db.commit()
        await self.db.refresh(session)
        
        logger.info(f"Created session {session.id} for user {user_id}")
        return session
    
    async def get_session(self, session_id: str, user_id: str) -> Optional[ConversationSession]:
        """Get a session by ID."""
        result = await self.db.execute(
            select(ConversationSession).where(
                ConversationSession.id == session_id,
                ConversationSession.user_id == user_id
            )
        )
        return result.scalar_one_or_none()
    
    async def get_user_sessions(
        self, 
        user_id: str, 
        skip: int = 0, 
        limit: int = 20,
        active_only: bool = True
    ) -> List[ConversationSession]:
        """Get all sessions for a user."""
        query = select(ConversationSession).where(
            ConversationSession.user_id == user_id
        )
        
        if active_only:
            query = query.where(ConversationSession.is_active == True)
        
        query = query.order_by(desc(ConversationSession.updated_at)).offset(skip).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def update_session(
        self, 
        session_id: str, 
        user_id: str, 
        session_data: SessionUpdate
    ) -> Optional[ConversationSession]:
        """Update a session."""
        session = await self.get_session(session_id, user_id)
        
        if not session:
            return None
        
        update_data = session_data.model_dump(exclude_unset=True)
        
        for field, value in update_data.items():
            setattr(session, field, value)
        
        session.updated_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(session)
        
        return session
    
    async def delete_session(self, session_id: str, user_id: str) -> bool:
        """Delete a session and its messages."""
        session = await self.get_session(session_id, user_id)
        
        if not session:
            return False
        
        await self.db.delete(session)
        await self.db.commit()
        
        logger.info(f"Deleted session {session_id}")
        return True
    
    async def add_message(
        self, 
        session_id: str, 
        role: str, 
        content: str,
        metadata: dict = None
    ) -> Message:
        """Add a message to a session."""
        message = Message(
            session_id=session_id,
            role=role,
            content=content,
            message_metadata=metadata or {}
        )
        
        self.db.add(message)
        
        # Update session
        result = await self.db.execute(
            select(ConversationSession).where(ConversationSession.id == session_id)
        )
        session = result.scalar_one_or_none()
        
        if session:
            session.message_count += 1
            session.updated_at = datetime.utcnow()
            
            # Auto-generate title from first user message
            if session.message_count == 1 and role == "user":
                session.title = content[:50] + ("..." if len(content) > 50 else "")
        
        await self.db.commit()
        await self.db.refresh(message)
        
        return message
    
    async def get_session_messages(
        self, 
        session_id: str, 
        limit: int = 50
    ) -> List[Message]:
        """Get messages for a session."""
        result = await self.db.execute(
            select(Message)
            .where(Message.session_id == session_id)
            .order_by(Message.timestamp)
            .limit(limit)
        )
        return result.scalars().all()
    
    async def get_recent_messages(
        self, 
        session_id: str, 
        limit: int = 10
    ) -> List[Message]:
        """Get recent messages for context (sliding window)."""
        result = await self.db.execute(
            select(Message)
            .where(Message.session_id == session_id)
            .order_by(desc(Message.timestamp))
            .limit(limit)
        )
        messages = result.scalars().all()
        return list(reversed(messages))  # Return in chronological order
