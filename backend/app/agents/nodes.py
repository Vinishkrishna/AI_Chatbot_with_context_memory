"""
LangGraph Node Implementations
Each node performs a specific step in the conversation workflow.
"""

from typing import Dict, Any, List
import logging
import re

from app.agents.state import ConversationState
from app.services.llm_service import LLMService
from app.services.memory_service import MemoryService
from app.services.search_service import get_search_service
from app.agents.prompts import (
    SYSTEM_PROMPT,
    CONTEXT_TEMPLATE,
    GROUNDING_INSTRUCTIONS
)

logger = logging.getLogger(__name__)


def extract_subject_from_context(conversation_history: list) -> str:
    """Extract the main subject/person being discussed from conversation history."""
    # Look through recent messages for named entities
    recent_messages = conversation_history[-6:] if len(conversation_history) > 6 else conversation_history
    
    # Common cricket players and entities (can be expanded)
    known_entities = {
        "ravindra jadeja": "Ravindra Jadeja",
        "jadeja": "Ravindra Jadeja",
        "virat kohli": "Virat Kohli", 
        "kohli": "Virat Kohli",
        "sachin tendulkar": "Sachin Tendulkar",
        "sachin": "Sachin Tendulkar",
        "rohit sharma": "Rohit Sharma",
        "rohit": "Rohit Sharma",
        "ms dhoni": "MS Dhoni",
        "dhoni": "MS Dhoni",
        "jasprit bumrah": "Jasprit Bumrah",
        "bumrah": "Jasprit Bumrah",
        "pat cummins": "Pat Cummins",
        "cummins": "Pat Cummins",
        "joe root": "Joe Root",
        "root": "Joe Root",
        "ben stokes": "Ben Stokes",
        "stokes": "Ben Stokes",
    }
    
    for msg in reversed(recent_messages):
        content = msg.get("content", "").lower()
        for key, full_name in known_entities.items():
            if key in content:
                return full_name
    
    # Try to find capitalized names (simple heuristic)
    for msg in reversed(recent_messages):
        content = msg.get("content", "")
        # Find capitalized words that might be names
        names = re.findall(r'\b([A-Z][a-z]+ [A-Z][a-z]+)\b', content)
        if names:
            return names[0]
    
    return ""


async def process_input(state: ConversationState) -> ConversationState:
    """
    Process and analyze user input.
    - Classify intent
    - Extract entities
    - Determine if memory retrieval is needed
    - Check if web search is needed for current information
    """
    logger.debug(f"Processing input: {state['query'][:50]}...")
    
    state["processing_steps"].append("process_input")
    
    try:
        llm_service = LLMService()
        search_service = get_search_service()
        
        # Classify intent and extract entities
        classification = await llm_service.classify_intent(state["query"])
        
        state["intent"] = classification.get("intent", "other")
        state["topic"] = classification.get("topic", "")
        state["entities"] = classification.get("entities", [])
        state["needs_memory"] = classification.get("needs_memory", True)
        
        # Check if we need web search for current/real-time information
        state["needs_web_search"] = search_service.needs_web_search(state["query"])
        
        logger.debug(f"Intent: {state['intent']}, Topic: {state['topic']}, Needs Web Search: {state.get('needs_web_search', False)}")
        
    except Exception as e:
        logger.error(f"Input processing failed: {e}")
        state["intent"] = "other"
        state["needs_memory"] = True
        state["needs_web_search"] = False
    
    return state


async def retrieve_memory(state: ConversationState) -> ConversationState:
    """
    Retrieve relevant memories from both short-term and long-term storage.
    """
    logger.debug("Retrieving memories...")
    
    state["processing_steps"].append("retrieve_memory")
    
    try:
        memory_service = MemoryService()
        
        # Retrieve short-term context
        short_term = await memory_service.retrieve_short_term_context(
            user_id=state["user_id"],
            session_id=state["session_id"],
            query=state["query"]
        )
        state["short_term_memory"] = short_term
        
        # Retrieve long-term memories
        long_term = await memory_service.retrieve_long_term_memories(
            user_id=state["user_id"],
            query=state["query"]
        )
        state["long_term_memory"] = long_term
        
        logger.debug(f"Retrieved {len(short_term)} short-term, {len(long_term)} long-term memories")
        
    except Exception as e:
        logger.error(f"Memory retrieval failed: {e}")
        state["short_term_memory"] = []
        state["long_term_memory"] = []
    
    return state


async def build_context(state: ConversationState) -> ConversationState:
    """
    Build enriched context from retrieved memories, web search, and conversation history.
    """
    logger.debug("Building context...")
    
    state["processing_steps"].append("build_context")
    
    # Build context string from memories
    context_parts = []
    sources_used = []
    
    # Check if we need web search - be more aggressive about searching
    search_service = get_search_service()
    needs_search = state.get("needs_web_search", False)
    
    # Also search if this looks like a factual question and we lack memory context
    has_memory_context = bool(state.get("long_term_memory")) or bool(state.get("short_term_memory"))
    if not needs_search and not has_memory_context:
        # Double-check with the search service
        needs_search = search_service.needs_web_search(state["query"], has_context=has_memory_context)
    
    logger.info(f"Web search needed: {needs_search} for query: {state['query'][:50]}...")
    
    if needs_search:
        try:
            # Build a contextual search query using conversation history
            search_query = state["query"]
            conversation_history = state.get("conversation_history", [])
            
            # If the query is short or uses pronouns, enhance it with context
            query_lower = state["query"].lower()
            needs_context_enhancement = (
                len(state["query"]) < 50 or
                any(pronoun in query_lower for pronoun in ["his", "her", "their", "its", "him", "them", "he", "she", "it"])
            )
            
            if needs_context_enhancement and conversation_history:
                # Extract subject from recent conversation
                subject = extract_subject_from_context(conversation_history)
                if subject and subject.lower() not in query_lower:
                    search_query = f"{subject} {state['query']}"
                    logger.info(f"Enhanced search query with context: {search_query}")
            
            logger.info(f"Performing web search for: {search_query}")
            search_results = await search_service.search(
                search_query, 
                conversation_context=conversation_history
            )
            
            logger.info(f"Search results: answer={bool(search_results.get('answer'))}, results_count={len(search_results.get('results', []))}")
            
            if search_results.get("results") or search_results.get("answer"):
                search_context = search_service.format_search_context(search_results)
                context_parts.append(search_context)
                
                # Add search results to sources
                for result in search_results.get("results", [])[:3]:
                    sources_used.append({
                        "type": "web_search",
                        "title": result.get("title", ""),
                        "url": result.get("url", ""),
                        "content": result.get("content", "")[:100],
                        "relevance": result.get("score", 0)
                    })
                
                state["web_search_results"] = search_results
                logger.info(f"Added web search results to context")
        except Exception as e:
            logger.error(f"Web search failed: {e}")
    
    # Add long-term memories
    if state.get("long_term_memory"):
        context_parts.append("\n## Long-term Knowledge:")
        for mem in state["long_term_memory"]:
            context_parts.append(f"- {mem['content']} (relevance: {mem.get('relevance', 0):.2f})")
            sources_used.append({
                "type": "long_term",
                "id": mem.get("id"),
                "content": mem["content"][:100],
                "relevance": mem.get("relevance", 0)
            })
    
    # Add short-term context
    if state.get("short_term_memory"):
        context_parts.append("\n## Recent Context:")
        for mem in state["short_term_memory"][:5]:
            context_parts.append(f"- {mem['content']}")
            sources_used.append({
                "type": "short_term",
                "id": mem.get("id"),
                "content": mem["content"][:100],
                "relevance": mem.get("relevance", 0)
            })
    
    # Add conversation history
    if state.get("conversation_history"):
        context_parts.append("\n## Recent Conversation:")
        for msg in state["conversation_history"][-6:]:
            role = msg["role"].upper()
            context_parts.append(f"{role}: {msg['content'][:200]}")
    
    state["context"] = "\n".join(context_parts) if context_parts else "No relevant context available."
    state["sources_used"] = sources_used
    
    # Check if we need clarification (insufficient context for certain queries)
    if state["intent"] == "question" and not state.get("long_term_memory") and not state.get("short_term_memory"):
        # Check if it's a factual question that needs context
        factual_indicators = ["who", "what", "when", "where", "how", "why", "remember", "last time", "you said"]
        query_lower = state["query"].lower()
        
        if any(indicator in query_lower for indicator in factual_indicators):
            # Check if this seems to be asking about prior conversation
            if any(phrase in query_lower for phrase in ["did i", "did we", "have i", "you mentioned", "you said"]):
                state["needs_clarification"] = False  # We can say we don't have that info
    
    # Build enriched prompt
    state["enriched_prompt"] = CONTEXT_TEMPLATE.format(
        context=state["context"],
        query=state["query"]
    )
    
    return state


async def generate_response(state: ConversationState) -> ConversationState:
    """
    Generate response using the LLM with enriched context.
    """
    logger.debug("Generating response...")
    
    state["processing_steps"].append("generate_response")
    
    try:
        llm_service = LLMService()
        
        # Build messages for the LLM
        messages = []
        
        # Add conversation history
        for msg in state.get("conversation_history", [])[-6:]:
            messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })
        
        # Add current query with context
        messages.append({
            "role": "user",
            "content": state["enriched_prompt"]
        })
        
        # Generate response
        result = await llm_service.generate_response(
            messages=messages,
            system_prompt=SYSTEM_PROMPT + "\n\n" + GROUNDING_INSTRUCTIONS,
            temperature=0.7
        )
        
        state["response"] = result["content"]
        
        # Calculate initial confidence based on context availability
        context_score = min(1.0, (len(state.get("long_term_memory", [])) * 0.1 + 
                                  len(state.get("short_term_memory", [])) * 0.05 + 0.5))
        state["confidence_score"] = context_score
        
    except Exception as e:
        logger.error(f"Response generation failed: {e}")
        state["response"] = "I apologize, but I'm having trouble generating a response right now. Please try again."
        state["confidence_score"] = 0.0
        state["error"] = str(e)
    
    return state


async def validate_response(state: ConversationState) -> ConversationState:
    """
    Validate the generated response for hallucinations and consistency.
    """
    logger.debug("Validating response...")
    
    state["processing_steps"].append("validate_response")
    
    response = state.get("response", "")
    
    # Basic validation checks
    validation_issues = []
    
    # Check for potential hallucination indicators
    hallucination_phrases = [
        "as I mentioned earlier",
        "you told me",
        "we discussed",
        "from our previous conversation"
    ]
    
    response_lower = response.lower()
    
    for phrase in hallucination_phrases:
        if phrase in response_lower and not state.get("long_term_memory") and not state.get("short_term_memory"):
            validation_issues.append(f"Potential unsupported claim: '{phrase}'")
    
    # Adjust confidence based on validation
    if validation_issues:
        state["confidence_score"] = max(0.0, state["confidence_score"] - 0.2 * len(validation_issues))
        logger.warning(f"Validation issues: {validation_issues}")
    
    # If confidence is too low, add disclaimer
    if state["confidence_score"] < 0.3 and "I don't have" not in response:
        state["response"] += "\n\n*Note: This response may not be based on our conversation history.*"
    
    return state


async def update_memory(state: ConversationState) -> ConversationState:
    """
    Update memories based on the conversation.
    - Store user message in short-term memory
    - Extract and store facts in long-term memory
    """
    logger.debug("Updating memories...")
    
    state["processing_steps"].append("update_memory")
    
    try:
        memory_service = MemoryService()
        llm_service = LLMService()
        
        # Store user message in short-term memory
        await memory_service.store_short_term_memory(
            user_id=state["user_id"],
            session_id=state["session_id"],
            content=f"User: {state['query']}",
            metadata={
                "intent": state.get("intent"),
                "topic": state.get("topic"),
                "entities": state.get("entities", [])
            }
        )
        
        # Store assistant response in short-term memory
        await memory_service.store_short_term_memory(
            user_id=state["user_id"],
            session_id=state["session_id"],
            content=f"Assistant: {state['response'][:500]}",
            metadata={"confidence": state["confidence_score"]}
        )
        
        # Extract facts for long-term memory (if conversation is substantial)
        if len(state["query"]) > 50 or state["intent"] in ["statement", "request"]:
            conversation_text = f"User: {state['query']}\nAssistant: {state['response']}"
            facts = await llm_service.extract_facts(conversation_text)
            
            # Store important facts
            for fact in facts:
                if len(fact) > 10:  # Skip trivial facts
                    await memory_service.store_long_term_memory(
                        user_id=state["user_id"],
                        content=fact,
                        importance=0.6,
                        confidence=state["confidence_score"],
                        metadata={
                            "session_id": state["session_id"],
                            "topic": state.get("topic")
                        }
                    )
            
            state["facts_extracted"] = facts
        
        state["memory_updates"].append({
            "short_term_added": 2,
            "long_term_added": len(state.get("facts_extracted", []))
        })
        
    except Exception as e:
        logger.error(f"Memory update failed: {e}")
    
    return state
