"""
LangGraph Conversation Workflow
"""

from typing import Dict, Any, List
from langgraph.graph import StateGraph, END
import logging

from app.agents.state import ConversationState
from app.agents.nodes import (
    process_input,
    retrieve_memory,
    build_context,
    generate_response,
    validate_response,
    update_memory
)

logger = logging.getLogger(__name__)


def should_retrieve_memory(state: ConversationState) -> str:
    """Determine if memory retrieval is needed."""
    if state.get("needs_memory", True):
        return "retrieve_memory"
    return "build_context"


def should_clarify(state: ConversationState) -> str:
    """Determine if clarification is needed."""
    if state.get("needs_clarification", False):
        return "end_with_clarification"
    return "generate_response"


def has_error(state: ConversationState) -> str:
    """Check if there's an error in the state."""
    if state.get("error"):
        return "end_with_error"
    return "continue"


class ConversationGraph:
    """LangGraph-based conversation orchestration."""
    
    def __init__(self):
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """Build the conversation workflow graph."""
        
        # Create the graph with state schema
        workflow = StateGraph(ConversationState)
        
        # Add nodes
        workflow.add_node("process_input", process_input)
        workflow.add_node("retrieve_memory", retrieve_memory)
        workflow.add_node("build_context", build_context)
        workflow.add_node("generate_response", generate_response)
        workflow.add_node("validate_response", validate_response)
        workflow.add_node("update_memory", update_memory)
        
        # Define the flow
        workflow.set_entry_point("process_input")
        
        # Add conditional edges
        workflow.add_conditional_edges(
            "process_input",
            should_retrieve_memory,
            {
                "retrieve_memory": "retrieve_memory",
                "build_context": "build_context"
            }
        )
        
        workflow.add_edge("retrieve_memory", "build_context")
        
        workflow.add_conditional_edges(
            "build_context",
            should_clarify,
            {
                "end_with_clarification": END,
                "generate_response": "generate_response"
            }
        )
        
        workflow.add_edge("generate_response", "validate_response")
        workflow.add_edge("validate_response", "update_memory")
        workflow.add_edge("update_memory", END)
        
        return workflow.compile()
    
    async def process_message(
        self,
        user_id: str,
        session_id: str,
        query: str,
        conversation_history: List[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """Process a user message through the conversation graph."""
        
        # Initialize state
        initial_state: ConversationState = {
            "user_id": user_id,
            "session_id": session_id,
            "query": query,
            "conversation_history": conversation_history or [],
            "short_term_memory": [],
            "long_term_memory": [],
            "processing_steps": [],
            "needs_memory": True,
            "needs_clarification": False,
            "needs_web_search": False,
            "web_search_results": {},
            "confidence_score": 0.0,
            "sources_used": [],
            "memory_updates": [],
            "facts_extracted": []
        }
        
        try:
            # Run the graph
            logger.info(f"Processing message for user {user_id}, session {session_id}")
            final_state = await self.graph.ainvoke(initial_state)
            
            return {
                "response": final_state.get("response", ""),
                "confidence_score": final_state.get("confidence_score", 0.0),
                "sources_used": final_state.get("sources_used", []),
                "needs_clarification": final_state.get("needs_clarification", False),
                "clarification_question": final_state.get("clarification_question", ""),
                "processing_steps": final_state.get("processing_steps", []),
                "error": final_state.get("error")
            }
            
        except Exception as e:
            logger.error(f"Graph execution failed: {e}")
            return {
                "response": "I apologize, but I encountered an error processing your message. Please try again.",
                "confidence_score": 0.0,
                "sources_used": [],
                "needs_clarification": False,
                "error": str(e)
            }


# Global instance
_conversation_graph: ConversationGraph = None


def get_conversation_graph() -> ConversationGraph:
    """Get or create the conversation graph instance."""
    global _conversation_graph
    
    if _conversation_graph is None:
        _conversation_graph = ConversationGraph()
    
    return _conversation_graph
