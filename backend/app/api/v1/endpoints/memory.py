"""
Memory Endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import List, Optional
import logging

from app.core.security import get_current_user_id
from app.services.memory_service import MemoryService
from app.schemas.memory import (
    MemoryCreate,
    MemoryResponse,
    MemoryUpdate,
    MemorySearch,
    MemorySearchResult,
    ShortTermContext,
    LongTermKnowledge
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/short-term/{session_id}", response_model=ShortTermContext)
async def get_short_term_context(
    session_id: str,
    query: Optional[str] = None,
    limit: int = Query(default=10, ge=1, le=50),
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Get short-term memory context for a specific session.
    """
    memory_service = MemoryService()
    
    if query:
        memories = await memory_service.retrieve_short_term_context(
            user_id=current_user_id,
            session_id=session_id,
            query=query,
            limit=limit
        )
    else:
        # Get all short-term memories for this session
        memories = await memory_service.search_memories(
            user_id=current_user_id,
            query="",
            memory_type="short_term",
            limit=limit
        )
        memories = [m for m in memories if m.get("session_id") == session_id]
    
    return ShortTermContext(
        session_id=session_id,
        messages=memories,
        current_topic=None,
        entities=[],
        summary=None
    )


@router.get("/long-term", response_model=LongTermKnowledge)
async def get_long_term_memories(
    limit: int = Query(default=50, ge=1, le=100),
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Get all long-term memories for the current user.
    """
    memory_service = MemoryService()
    
    memories = await memory_service.get_user_long_term_memories(
        user_id=current_user_id,
        limit=limit
    )
    
    # Convert to MemoryResponse format
    memory_responses = []
    for mem in memories:
        memory_responses.append(MemoryResponse(
            id=mem["id"],
            user_id=mem.get("user_id", current_user_id),
            session_id=mem.get("session_id"),
            content=mem["content"],
            memory_type="long_term",
            importance=mem.get("importance", 0.5),
            confidence=mem.get("confidence", 0.0),
            created_at=mem.get("created_at"),
            last_accessed=mem.get("last_accessed"),
            access_count=mem.get("access_count", 0),
            metadata=mem.get("metadata", {})
        ))
    
    return LongTermKnowledge(
        user_id=current_user_id,
        facts=memory_responses,
        preferences={},
        total_memories=len(memory_responses)
    )


@router.post("/long-term", response_model=MemoryResponse, status_code=status.HTTP_201_CREATED)
async def create_long_term_memory(
    memory_data: MemoryCreate,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Manually add a long-term memory.
    """
    memory_service = MemoryService()
    
    memory_id = await memory_service.store_long_term_memory(
        user_id=current_user_id,
        content=memory_data.content,
        importance=memory_data.importance,
        metadata=memory_data.metadata
    )
    
    return MemoryResponse(
        id=memory_id,
        user_id=current_user_id,
        content=memory_data.content,
        memory_type="long_term",
        importance=memory_data.importance,
        confidence=0.8,
        created_at=None,
        metadata=memory_data.metadata
    )


@router.put("/long-term/{memory_id}", response_model=dict)
async def update_long_term_memory(
    memory_id: str,
    memory_data: MemoryUpdate,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Update a long-term memory.
    """
    memory_service = MemoryService()
    
    metadata_updates = {}
    if memory_data.importance is not None:
        metadata_updates["importance"] = memory_data.importance
    if memory_data.metadata:
        metadata_updates.update(memory_data.metadata)
    
    success = await memory_service.update_memory(
        memory_id=memory_id,
        memory_type="long_term",
        content=memory_data.content,
        metadata_updates=metadata_updates if metadata_updates else None
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Memory not found"
        )
    
    return {"message": "Memory updated successfully"}


@router.delete("/long-term/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_long_term_memory(
    memory_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Delete a long-term memory.
    """
    memory_service = MemoryService()
    
    success = await memory_service.delete_memory(
        memory_id=memory_id,
        memory_type="long_term"
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Memory not found"
        )


@router.get("/search", response_model=MemorySearchResult)
async def search_memories(
    query: str = Query(..., min_length=1),
    memory_type: Optional[str] = Query(None, pattern="^(short_term|long_term)$"),
    limit: int = Query(default=10, ge=1, le=50),
    min_relevance: float = Query(default=0.0, ge=0.0, le=1.0),
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Search across all memories.
    
    - **query**: Search query text
    - **memory_type**: Filter by type (short_term or long_term)
    - **limit**: Maximum results to return
    - **min_relevance**: Minimum relevance score (0-1)
    """
    memory_service = MemoryService()
    
    memories = await memory_service.search_memories(
        user_id=current_user_id,
        query=query,
        memory_type=memory_type,
        limit=limit,
        min_relevance=min_relevance
    )
    
    # Convert to MemoryResponse format
    memory_responses = []
    for mem in memories:
        memory_responses.append(MemoryResponse(
            id=mem["id"],
            user_id=mem.get("user_id", current_user_id),
            session_id=mem.get("session_id"),
            content=mem["content"],
            memory_type=mem.get("memory_type", "unknown"),
            importance=mem.get("importance", 0.5),
            confidence=mem.get("relevance", 0.0),
            created_at=mem.get("created_at"),
            last_accessed=mem.get("last_accessed"),
            access_count=mem.get("access_count", 0),
            metadata=mem.get("metadata", {})
        ))
    
    return MemorySearchResult(
        memories=memory_responses,
        query=query,
        total_found=len(memory_responses)
    )
