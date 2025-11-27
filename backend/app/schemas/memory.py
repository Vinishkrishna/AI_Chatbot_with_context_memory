"""
Memory Schemas
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime


class MemoryBase(BaseModel):
    """Base memory schema."""
    content: str = Field(..., min_length=1, description="Memory content")
    memory_type: str = Field(default="long_term", description="Type: 'short_term' or 'long_term'")
    importance: float = Field(default=0.5, ge=0.0, le=1.0, description="Importance score")
    metadata: Dict[str, Any] = {}


class MemoryCreate(MemoryBase):
    """Schema for creating a memory."""
    pass


class MemoryUpdate(BaseModel):
    """Schema for updating a memory."""
    content: Optional[str] = None
    importance: Optional[float] = Field(None, ge=0.0, le=1.0)
    metadata: Optional[Dict[str, Any]] = None


class MemoryResponse(MemoryBase):
    """Schema for memory response."""
    id: str
    user_id: str
    session_id: Optional[str] = None
    confidence: float = 0.0
    created_at: datetime
    last_accessed: Optional[datetime] = None
    access_count: int = 0
    
    class Config:
        from_attributes = True


class MemorySearch(BaseModel):
    """Schema for memory search."""
    query: str = Field(..., min_length=1, description="Search query")
    memory_type: Optional[str] = None  # Filter by type
    limit: int = Field(default=10, ge=1, le=50)
    min_relevance: float = Field(default=0.0, ge=0.0, le=1.0)


class MemorySearchResult(BaseModel):
    """Schema for memory search results."""
    memories: List[MemoryResponse]
    query: str
    total_found: int


class ShortTermContext(BaseModel):
    """Schema for short-term context."""
    session_id: str
    messages: List[Dict[str, Any]]
    current_topic: Optional[str] = None
    entities: List[str] = []
    summary: Optional[str] = None


class LongTermKnowledge(BaseModel):
    """Schema for long-term knowledge."""
    user_id: str
    facts: List[MemoryResponse]
    preferences: Dict[str, Any] = {}
    total_memories: int
