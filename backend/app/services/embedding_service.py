"""
Embedding Service - Generate embeddings using OpenAI
"""

from typing import List, Optional
from openai import AsyncOpenAI
import logging
import hashlib
from functools import lru_cache

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmbeddingCache:
    """Simple in-memory cache for embeddings."""
    
    def __init__(self, max_size: int = 1000):
        self.cache = {}
        self.max_size = max_size
    
    def _hash_text(self, text: str) -> str:
        return hashlib.md5(text.encode()).hexdigest()
    
    def get(self, text: str) -> Optional[List[float]]:
        key = self._hash_text(text)
        return self.cache.get(key)
    
    def set(self, text: str, embedding: List[float]) -> None:
        if len(self.cache) >= self.max_size:
            # Remove oldest entry (simple FIFO)
            oldest_key = next(iter(self.cache))
            del self.cache[oldest_key]
        
        key = self._hash_text(text)
        self.cache[key] = embedding


class EmbeddingService:
    """Service for generating text embeddings."""
    
    _instance = None
    _cache = EmbeddingCache()
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_EMBEDDING_MODEL
        self._initialized = True
    
    async def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text."""
        # Check cache first
        cached = self._cache.get(text)
        if cached:
            logger.debug("Embedding cache hit")
            return cached
        
        try:
            response = await self.client.embeddings.create(
                model=self.model,
                input=text
            )
            embedding = response.data[0].embedding
            
            # Cache the result
            self._cache.set(text, embedding)
            
            return embedding
        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            raise
    
    async def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts (batch)."""
        # Check cache for each text
        embeddings = []
        texts_to_embed = []
        indices_to_embed = []
        
        for i, text in enumerate(texts):
            cached = self._cache.get(text)
            if cached:
                embeddings.append(cached)
            else:
                texts_to_embed.append(text)
                indices_to_embed.append(i)
                embeddings.append(None)  # Placeholder
        
        # Generate embeddings for uncached texts
        if texts_to_embed:
            try:
                response = await self.client.embeddings.create(
                    model=self.model,
                    input=texts_to_embed
                )
                
                for i, data in enumerate(response.data):
                    original_index = indices_to_embed[i]
                    embedding = data.embedding
                    embeddings[original_index] = embedding
                    self._cache.set(texts_to_embed[i], embedding)
                    
            except Exception as e:
                logger.error(f"Failed to generate batch embeddings: {e}")
                raise
        
        return embeddings
    
    def clear_cache(self) -> None:
        """Clear the embedding cache."""
        self._cache.cache.clear()
        logger.info("Embedding cache cleared")
