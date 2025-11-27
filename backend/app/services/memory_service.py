"""
Memory Service - Business logic for memory management
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid
import logging

from app.db.vector_store import (
    get_short_term_collection,
    get_long_term_collection,
    get_user_profile_collection
)
from app.services.embedding_service import EmbeddingService
from app.core.config import settings

logger = logging.getLogger(__name__)


class MemoryService:
    """Service class for memory operations."""
    
    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.short_term = get_short_term_collection()
        self.long_term = get_long_term_collection()
        self.user_profiles = get_user_profile_collection()
    
    async def store_short_term_memory(
        self,
        user_id: str,
        session_id: str,
        content: str,
        metadata: Dict[str, Any] = None
    ) -> str:
        """Store a short-term memory (conversation context)."""
        memory_id = str(uuid.uuid4())
        
        # Generate embedding
        embedding = await self.embedding_service.generate_embedding(content)
        
        # Prepare metadata
        mem_metadata = {
            "user_id": user_id,
            "session_id": session_id,
            "memory_type": "short_term",
            "created_at": datetime.utcnow().isoformat(),
            "importance": 0.5,
            "access_count": 0,
            **(metadata or {})
        }
        
        # Store in ChromaDB
        self.short_term.add(
            ids=[memory_id],
            embeddings=[embedding],
            documents=[content],
            metadatas=[mem_metadata]
        )
        
        logger.debug(f"Stored short-term memory: {memory_id}")
        return memory_id
    
    async def store_long_term_memory(
        self,
        user_id: str,
        content: str,
        importance: float = 0.5,
        confidence: float = 0.8,
        metadata: Dict[str, Any] = None
    ) -> str:
        """Store a long-term memory (persistent knowledge)."""
        memory_id = str(uuid.uuid4())
        
        # Generate embedding
        embedding = await self.embedding_service.generate_embedding(content)
        
        # Prepare metadata
        mem_metadata = {
            "user_id": user_id,
            "memory_type": "long_term",
            "importance": importance,
            "confidence": confidence,
            "created_at": datetime.utcnow().isoformat(),
            "last_accessed": None,
            "access_count": 0,
            **(metadata or {})
        }
        
        # Store in ChromaDB
        self.long_term.add(
            ids=[memory_id],
            embeddings=[embedding],
            documents=[content],
            metadatas=[mem_metadata]
        )
        
        logger.info(f"Stored long-term memory: {memory_id}")
        return memory_id
    
    async def retrieve_short_term_context(
        self,
        user_id: str,
        session_id: str,
        query: str,
        limit: int = None
    ) -> List[Dict[str, Any]]:
        """Retrieve relevant short-term memories for a session."""
        limit = limit or settings.SHORT_TERM_MEMORY_SIZE
        
        # Generate query embedding
        query_embedding = await self.embedding_service.generate_embedding(query)
        
        # Search in short-term collection
        results = self.short_term.query(
            query_embeddings=[query_embedding],
            n_results=limit,
            where={
                "$and": [
                    {"user_id": user_id},
                    {"session_id": session_id}
                ]
            }
        )
        
        return self._format_results(results)
    
    async def retrieve_long_term_memories(
        self,
        user_id: str,
        query: str,
        limit: int = None,
        min_relevance: float = None
    ) -> List[Dict[str, Any]]:
        """Retrieve relevant long-term memories."""
        limit = limit or settings.LONG_TERM_MEMORY_TOP_K
        min_relevance = min_relevance or settings.MEMORY_RELEVANCE_THRESHOLD
        
        # Generate query embedding
        query_embedding = await self.embedding_service.generate_embedding(query)
        
        # Search in long-term collection
        results = self.long_term.query(
            query_embeddings=[query_embedding],
            n_results=limit,
            where={"user_id": user_id}
        )
        
        # Filter by relevance and update access counts
        memories = self._format_results(results)
        relevant_memories = []
        
        for memory in memories:
            if memory.get("relevance", 0) >= min_relevance:
                relevant_memories.append(memory)
                # Update access count
                await self._update_access_count(memory["id"], "long_term")
        
        return relevant_memories
    
    async def search_memories(
        self,
        user_id: str,
        query: str,
        memory_type: Optional[str] = None,
        limit: int = 10,
        min_relevance: float = 0.0
    ) -> List[Dict[str, Any]]:
        """Search across all memory types."""
        all_memories = []
        
        # Generate query embedding
        query_embedding = await self.embedding_service.generate_embedding(query)
        
        if memory_type is None or memory_type == "short_term":
            results = self.short_term.query(
                query_embeddings=[query_embedding],
                n_results=limit,
                where={"user_id": user_id}
            )
            all_memories.extend(self._format_results(results))
        
        if memory_type is None or memory_type == "long_term":
            results = self.long_term.query(
                query_embeddings=[query_embedding],
                n_results=limit,
                where={"user_id": user_id}
            )
            all_memories.extend(self._format_results(results))
        
        # Sort by relevance and filter
        all_memories = [m for m in all_memories if m.get("relevance", 0) >= min_relevance]
        all_memories.sort(key=lambda x: x.get("relevance", 0), reverse=True)
        
        return all_memories[:limit]
    
    async def update_memory(
        self,
        memory_id: str,
        memory_type: str,
        content: Optional[str] = None,
        metadata_updates: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Update an existing memory."""
        collection = self.long_term if memory_type == "long_term" else self.short_term
        
        try:
            updates = {}
            
            if content:
                embedding = await self.embedding_service.generate_embedding(content)
                updates["documents"] = [content]
                updates["embeddings"] = [embedding]
            
            if metadata_updates:
                # Get current metadata
                result = collection.get(ids=[memory_id])
                if result["metadatas"]:
                    current_metadata = result["metadatas"][0]
                    current_metadata.update(metadata_updates)
                    updates["metadatas"] = [current_metadata]
            
            if updates:
                collection.update(ids=[memory_id], **updates)
            
            logger.info(f"Updated memory: {memory_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to update memory {memory_id}: {e}")
            return False
    
    async def delete_memory(self, memory_id: str, memory_type: str) -> bool:
        """Delete a memory."""
        collection = self.long_term if memory_type == "long_term" else self.short_term
        
        try:
            collection.delete(ids=[memory_id])
            logger.info(f"Deleted memory: {memory_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete memory {memory_id}: {e}")
            return False
    
    async def get_user_long_term_memories(
        self,
        user_id: str,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get all long-term memories for a user."""
        results = self.long_term.get(
            where={"user_id": user_id},
            limit=limit
        )
        return self._format_get_results(results)
    
    async def clear_session_memories(self, session_id: str) -> bool:
        """Clear all short-term memories for a session."""
        try:
            # Get all memories for this session
            results = self.short_term.get(
                where={"session_id": session_id}
            )
            
            if results["ids"]:
                self.short_term.delete(ids=results["ids"])
            
            logger.info(f"Cleared memories for session: {session_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to clear session memories: {e}")
            return False
    
    async def _update_access_count(self, memory_id: str, memory_type: str) -> None:
        """Update memory access count and timestamp."""
        collection = self.long_term if memory_type == "long_term" else self.short_term
        
        try:
            result = collection.get(ids=[memory_id])
            if result["metadatas"]:
                metadata = result["metadatas"][0]
                metadata["access_count"] = metadata.get("access_count", 0) + 1
                metadata["last_accessed"] = datetime.utcnow().isoformat()
                collection.update(ids=[memory_id], metadatas=[metadata])
        except Exception as e:
            logger.warning(f"Failed to update access count for {memory_id}: {e}")
    
    def _format_results(self, results: dict) -> List[Dict[str, Any]]:
        """Format ChromaDB query results."""
        memories = []
        
        if not results["ids"] or not results["ids"][0]:
            return memories
        
        for i, memory_id in enumerate(results["ids"][0]):
            # Calculate relevance from distance (ChromaDB uses L2 distance)
            distance = results["distances"][0][i] if results.get("distances") else 0
            relevance = 1 / (1 + distance)  # Convert distance to similarity
            
            memory = {
                "id": memory_id,
                "content": results["documents"][0][i] if results.get("documents") else "",
                "relevance": relevance,
                **(results["metadatas"][0][i] if results.get("metadatas") else {})
            }
            memories.append(memory)
        
        return memories
    
    def _format_get_results(self, results: dict) -> List[Dict[str, Any]]:
        """Format ChromaDB get results."""
        memories = []
        
        if not results["ids"]:
            return memories
        
        for i, memory_id in enumerate(results["ids"]):
            memory = {
                "id": memory_id,
                "content": results["documents"][i] if results.get("documents") else "",
                **(results["metadatas"][i] if results.get("metadatas") else {})
            }
            memories.append(memory)
        
        return memories
