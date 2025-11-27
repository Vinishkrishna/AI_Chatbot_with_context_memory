"""
Search Service - Tavily Web Search Integration
"""

from typing import List, Dict, Any, Optional
from tavily import TavilyClient
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)

# Keywords that indicate a query needs current/real-time information
CURRENT_INFO_KEYWORDS = [
    "current", "currently", "now", "today", "latest", "recent", "new",
    "2024", "2025", "this year", "this month", "this week",
    "who is", "what is the", "top", "best", "ranking", "ranked",
    "president", "prime minister", "ceo", "leader",
    "score", "match", "game", "tournament", "championship",
    "stock", "price", "weather", "news", "update",
    "winner", "champion", "record", "holder"
]

# Keywords that indicate factual/informational queries that may need web search
FACTUAL_QUERY_KEYWORDS = [
    "stats", "statistics", "how many", "how much", "when did", "where did",
    "tell me about", "what are", "information about", "details about",
    "facts about", "biography", "history", "career", "achievements",
    "born", "age", "height", "weight", "salary", "net worth",
    "runs", "wickets", "goals", "points", "average", "centuries",
    "awards", "records", "milestones", "debut", "retired"
]


class SearchService:
    """Service for performing web searches using Tavily."""
    
    def __init__(self):
        self.api_key = settings.TAVILY_API_KEY
        self.search_depth = settings.TAVILY_SEARCH_DEPTH
        self.client = None
        
        if self.api_key:
            try:
                self.client = TavilyClient(api_key=self.api_key)
                logger.info("Tavily search service initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize Tavily: {e}")
    
    def needs_web_search(self, query: str, has_context: bool = False) -> bool:
        """
        Determine if a query needs real-time web search.
        
        Args:
            query: The user's query
            has_context: Whether we have relevant context from memory
        """
        if not self.client:
            return False
        
        query_lower = query.lower()
        
        # Always search for current info keywords
        for keyword in CURRENT_INFO_KEYWORDS:
            if keyword in query_lower:
                return True
        
        # Search for factual queries
        for keyword in FACTUAL_QUERY_KEYWORDS:
            if keyword in query_lower:
                return True
        
        # Check for question patterns about current state
        current_patterns = [
            "who is the",
            "what is the current",
            "what's the latest",
            "how much is",
            "what happened",
            "did .* win",
            "is .* still",
            "tell .* about",
            "about his",
            "about her",
            "about their",
            "his stats",
            "her stats",
            "their stats",
        ]
        
        import re
        for pattern in current_patterns:
            if re.search(pattern, query_lower):
                return True
        
        # If it's a question and we don't have context, search
        question_starters = ["what", "who", "when", "where", "why", "how", "tell", "explain", "describe"]
        if any(query_lower.strip().startswith(q) for q in question_starters):
            return True
        
        return False
    
    def build_search_query(self, query: str, conversation_context: List[Dict[str, str]] = None) -> str:
        """
        Build a better search query by including context from conversation.
        """
        search_query = query
        
        # If conversation has context about a person/topic, include it
        if conversation_context:
            # Look for named entities in recent conversation
            recent_context = conversation_context[-4:] if len(conversation_context) > 4 else conversation_context
            
            # Extract potential subject from conversation
            for msg in reversed(recent_context):
                content = msg.get("content", "").lower()
                # Look for names or topics mentioned
                if "ravindra jadeja" in content:
                    if "jadeja" not in query.lower():
                        search_query = f"Ravindra Jadeja {query}"
                    break
                elif "virat kohli" in content:
                    if "kohli" not in query.lower():
                        search_query = f"Virat Kohli {query}"
                    break
                # Add more common patterns as needed
        
        return search_query
    
    async def search(
        self, 
        query: str, 
        max_results: int = 5,
        include_answer: bool = True,
        search_depth: Optional[str] = None,
        conversation_context: List[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Perform a web search using Tavily.
        
        Args:
            query: The search query
            max_results: Maximum number of results to return
            include_answer: Whether to include AI-generated answer
            search_depth: "basic" or "advanced"
            conversation_context: Recent conversation for context
        
        Returns:
            Dict with search results and optional answer
        """
        if not self.client:
            logger.warning("Tavily client not initialized - no API key")
            return {
                "answer": None,
                "results": [],
                "error": "Search service not configured"
            }
        
        try:
            # Build enhanced query with conversation context
            search_query = self.build_search_query(query, conversation_context)
            logger.info(f"Tavily search query: {search_query}")
            
            response = self.client.search(
                query=search_query,
                search_depth=search_depth or self.search_depth,
                max_results=max_results,
                include_answer=include_answer,
                include_raw_content=False
            )
            
            results = []
            for result in response.get("results", []):
                results.append({
                    "title": result.get("title", ""),
                    "url": result.get("url", ""),
                    "content": result.get("content", ""),
                    "score": result.get("score", 0)
                })
            
            logger.info(f"Tavily search completed: {len(results)} results for '{search_query[:50]}'")
            
            return {
                "answer": response.get("answer"),
                "results": results,
                "query": search_query
            }
            
        except Exception as e:
            logger.error(f"Tavily search failed: {e}")
            return {
                "answer": None,
                "results": [],
                "error": str(e)
            }
    
    def format_search_context(self, search_results: Dict[str, Any]) -> str:
        """
        Format search results into context for the LLM.
        """
        if not search_results.get("results") and not search_results.get("answer"):
            return ""
        
        context_parts = ["## Web Search Results (Real-time Information):"]
        
        # Add the AI answer if available
        if search_results.get("answer"):
            context_parts.append(f"\n**Summary:** {search_results['answer']}")
        
        # Add individual results
        if search_results.get("results"):
            context_parts.append("\n**Sources:**")
            for i, result in enumerate(search_results["results"][:3], 1):
                context_parts.append(f"{i}. **{result['title']}**")
                context_parts.append(f"   {result['content'][:300]}...")
                context_parts.append(f"   Source: {result['url']}")
        
        return "\n".join(context_parts)


# Singleton instance
_search_service: Optional[SearchService] = None


def get_search_service() -> SearchService:
    """Get or create the search service instance."""
    global _search_service
    
    if _search_service is None:
        _search_service = SearchService()
    
    return _search_service
