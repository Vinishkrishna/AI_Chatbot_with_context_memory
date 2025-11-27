"""
Conversation Schemas
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime


class SessionCreate(BaseModel):
    """Schema for creating a conversation session."""
    title: Optional[str] = "New Conversation"


class SessionUpdate(BaseModel):
    """Schema for updating a session."""
    title: Optional[str] = None
    is_active: Optional[bool] = None


class SessionResponse(BaseModel):
    """Schema for session response."""
    id: str
    user_id: str
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int
    is_active: bool
    metadata: Dict[str, Any] = {}
    
    class Config:
        from_attributes = True
    
    @classmethod
    def from_orm_model(cls, session):
        """Create from ORM model with proper field mapping."""
        return cls(
            id=session.id,
            user_id=session.user_id,
            title=session.title,
            created_at=session.created_at,
            updated_at=session.updated_at,
            message_count=session.message_count,
            is_active=session.is_active,
            metadata=session.session_metadata or {}
        )


class MessageCreate(BaseModel):
    """Schema for creating a message."""
    content: str = Field(..., min_length=1, description="Message content")


class MessageResponse(BaseModel):
    """Schema for message response."""
    id: str
    session_id: str
    role: str
    content: str
    timestamp: datetime
    metadata: Dict[str, Any] = {}
    
    class Config:
        from_attributes = True
    
    @classmethod
    def from_orm_model(cls, message):
        """Create from ORM model with proper field mapping."""
        return cls(
            id=message.id,
            session_id=message.session_id,
            role=message.role,
            content=message.content,
            timestamp=message.timestamp,
            metadata=message.message_metadata or {}
        )


class ChatRequest(BaseModel):
    """Schema for chat request."""
    message: str = Field(..., min_length=1, description="User message")
    session_id: Optional[str] = None  # If None, creates new session


class ChatResponse(BaseModel):
    """Schema for chat response."""
    session_id: str
    message: MessageResponse
    response: MessageResponse
    memories_used: List[Dict[str, Any]] = []
    confidence_score: float = 0.0
    
    class Config:
        from_attributes = True


class ConversationHistory(BaseModel):
    """Schema for conversation history."""
    session: SessionResponse
    messages: List[MessageResponse]
