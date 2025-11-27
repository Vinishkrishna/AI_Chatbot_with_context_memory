"""
Chat Endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
import logging
import json

from app.db.database import get_db
from app.core.security import get_current_user_id
from app.services.conversation_service import ConversationService
from app.agents.graph import get_conversation_graph
from app.schemas.conversation import (
    SessionCreate,
    SessionResponse,
    SessionUpdate,
    ChatRequest,
    ChatResponse,
    MessageResponse,
    ConversationHistory
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/message", response_model=ChatResponse)
async def send_message(
    request: ChatRequest,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Send a message to the chatbot and receive a response.
    
    - **message**: The user's message
    - **session_id**: Optional session ID. If not provided, creates a new session.
    """
    conversation_service = ConversationService(db)
    
    # Get or create session
    if request.session_id:
        session = await conversation_service.get_session(request.session_id, current_user_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found"
            )
    else:
        session = await conversation_service.create_session(
            current_user_id,
            SessionCreate(title="New Conversation")
        )
    
    # Get recent messages for context
    recent_messages = await conversation_service.get_recent_messages(session.id, limit=10)
    conversation_history = [
        {"role": msg.role, "content": msg.content}
        for msg in recent_messages
    ]
    
    # Store user message
    user_message = await conversation_service.add_message(
        session_id=session.id,
        role="user",
        content=request.message
    )
    
    # Process through LangGraph
    graph = get_conversation_graph()
    result = await graph.process_message(
        user_id=current_user_id,
        session_id=session.id,
        query=request.message,
        conversation_history=conversation_history
    )
    
    # Store assistant response
    assistant_message = await conversation_service.add_message(
        session_id=session.id,
        role="assistant",
        content=result["response"],
        metadata={
            "confidence_score": result["confidence_score"],
            "sources_used": result["sources_used"]
        }
    )
    
    return ChatResponse(
        session_id=session.id,
        message=MessageResponse(
            id=user_message.id,
            session_id=user_message.session_id,
            role=user_message.role,
            content=user_message.content,
            timestamp=user_message.timestamp,
            metadata=user_message.message_metadata or {}
        ),
        response=MessageResponse(
            id=assistant_message.id,
            session_id=assistant_message.session_id,
            role=assistant_message.role,
            content=assistant_message.content,
            timestamp=assistant_message.timestamp,
            metadata=assistant_message.message_metadata or {}
        ),
        memories_used=result.get("sources_used", []),
        confidence_score=result.get("confidence_score", 0.0)
    )


@router.post("/message/stream")
async def send_message_stream(
    request: ChatRequest,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Send a message and receive a streaming response.
    """
    # For now, redirect to non-streaming endpoint
    # Full streaming implementation would use WebSocket or SSE
    response = await send_message(request, current_user_id, db)
    
    async def generate():
        # Simulate streaming by chunking the response
        content = response.response.content
        chunk_size = 10
        for i in range(0, len(content), chunk_size):
            chunk = content[i:i+chunk_size]
            yield f"data: {json.dumps({'content': chunk})}\n\n"
        yield f"data: {json.dumps({'done': True, 'session_id': response.session_id})}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream"
    )


@router.post("/sessions", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(
    session_data: SessionCreate,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new conversation session.
    """
    conversation_service = ConversationService(db)
    session = await conversation_service.create_session(current_user_id, session_data)
    return SessionResponse(
        id=session.id,
        user_id=session.user_id,
        title=session.title,
        created_at=session.created_at,
        updated_at=session.updated_at,
        message_count=session.message_count,
        is_active=session.is_active,
        metadata=session.session_metadata or {}
    )


@router.get("/sessions", response_model=List[SessionResponse])
async def get_sessions(
    skip: int = 0,
    limit: int = 20,
    active_only: bool = True,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all conversation sessions for the current user.
    """
    conversation_service = ConversationService(db)
    sessions = await conversation_service.get_user_sessions(
        current_user_id,
        skip=skip,
        limit=limit,
        active_only=active_only
    )
    # Map to response schema with proper field names
    return [
        SessionResponse(
            id=session.id,
            user_id=session.user_id,
            title=session.title,
            created_at=session.created_at,
            updated_at=session.updated_at,
            message_count=session.message_count,
            is_active=session.is_active,
            metadata=session.session_metadata or {}
        )
        for session in sessions
    ]


@router.get("/sessions/{session_id}", response_model=ConversationHistory)
async def get_session(
    session_id: str,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a specific session with its messages.
    """
    conversation_service = ConversationService(db)
    
    session = await conversation_service.get_session(session_id, current_user_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    messages = await conversation_service.get_session_messages(session_id)
    
    return ConversationHistory(
        session=SessionResponse(
            id=session.id,
            user_id=session.user_id,
            title=session.title,
            created_at=session.created_at,
            updated_at=session.updated_at,
            message_count=session.message_count,
            is_active=session.is_active,
            metadata=session.session_metadata or {}
        ),
        messages=[
            MessageResponse(
                id=msg.id,
                session_id=msg.session_id,
                role=msg.role,
                content=msg.content,
                timestamp=msg.timestamp,
                metadata=msg.message_metadata or {}
            )
            for msg in messages
        ]
    )


@router.put("/sessions/{session_id}", response_model=SessionResponse)
async def update_session(
    session_id: str,
    session_data: SessionUpdate,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Update a session (e.g., rename or archive).
    """
    conversation_service = ConversationService(db)
    
    session = await conversation_service.update_session(
        session_id,
        current_user_id,
        session_data
    )
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    return SessionResponse(
        id=session.id,
        user_id=session.user_id,
        title=session.title,
        created_at=session.created_at,
        updated_at=session.updated_at,
        message_count=session.message_count,
        is_active=session.is_active,
        metadata=session.session_metadata or {}
    )


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(
    session_id: str,
    current_user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a conversation session and its messages.
    """
    conversation_service = ConversationService(db)
    
    success = await conversation_service.delete_session(session_id, current_user_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    # Also clear short-term memories for this session
    from app.services.memory_service import MemoryService
    memory_service = MemoryService()
    await memory_service.clear_session_memories(session_id)
