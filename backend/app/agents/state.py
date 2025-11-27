"""
Conversation State Definition for LangGraph
"""

from typing import TypedDict, List, Dict, Any, Optional


class ConversationState(TypedDict, total=False):
    """State object passed through the conversation graph."""
    
    # User identification
    user_id: str
    session_id: str
    
    # Input
    query: str
    
    # Intent and entities
    intent: str
    topic: str
    entities: List[str]
    needs_memory: bool
    
    # Web search
    needs_web_search: bool
    web_search_results: Dict[str, Any]
    
    # Memory context
    short_term_memory: List[Dict[str, Any]]
    long_term_memory: List[Dict[str, Any]]
    conversation_history: List[Dict[str, str]]
    
    # Enriched context
    context: str
    enriched_prompt: str
    
    # Response
    response: str
    confidence_score: float
    sources_used: List[Dict[str, Any]]
    
    # Control flow
    needs_clarification: bool
    clarification_question: str
    
    # Memory updates
    memory_updates: List[Dict[str, Any]]
    facts_extracted: List[str]
    
    # Metadata
    error: Optional[str]
    processing_steps: List[str]
