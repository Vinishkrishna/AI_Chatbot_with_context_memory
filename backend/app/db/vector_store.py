"""
ChromaDB Vector Store Configuration
"""

import chromadb
from chromadb.config import Settings as ChromaSettings
import logging
from typing import Optional

from app.core.config import settings

logger = logging.getLogger(__name__)

# Global ChromaDB client instance
_chroma_client: Optional[chromadb.Client] = None

# Collection names
SHORT_TERM_COLLECTION = "short_term_memory"
LONG_TERM_COLLECTION = "long_term_memory"
USER_PROFILE_COLLECTION = "user_profiles"


def get_chroma_client() -> chromadb.Client:
    """Get or create ChromaDB client."""
    global _chroma_client
    
    if _chroma_client is None:
        if settings.USE_CHROMA_SERVER:
            # Use ChromaDB server (Docker deployment)
            _chroma_client = chromadb.HttpClient(
                host=settings.CHROMA_HOST,
                port=settings.CHROMA_PORT
            )
            logger.info(f"Connected to ChromaDB server at {settings.CHROMA_HOST}:{settings.CHROMA_PORT}")
        else:
            # Use persistent local storage
            _chroma_client = chromadb.PersistentClient(
                path=settings.CHROMA_PERSIST_DIRECTORY
            )
            logger.info(f"Using persistent ChromaDB at {settings.CHROMA_PERSIST_DIRECTORY}")
    
    return _chroma_client


async def init_vector_store() -> None:
    """Initialize ChromaDB collections."""
    client = get_chroma_client()
    
    # Create or get short-term memory collection
    client.get_or_create_collection(
        name=SHORT_TERM_COLLECTION,
        metadata={"description": "Conversation context and recent messages"}
    )
    logger.info(f"Collection '{SHORT_TERM_COLLECTION}' ready")
    
    # Create or get long-term memory collection
    client.get_or_create_collection(
        name=LONG_TERM_COLLECTION,
        metadata={"description": "Persistent knowledge and facts"}
    )
    logger.info(f"Collection '{LONG_TERM_COLLECTION}' ready")
    
    # Create or get user profile collection
    client.get_or_create_collection(
        name=USER_PROFILE_COLLECTION,
        metadata={"description": "User preferences and metadata"}
    )
    logger.info(f"Collection '{USER_PROFILE_COLLECTION}' ready")


def get_collection(collection_name: str):
    """Get a specific ChromaDB collection."""
    client = get_chroma_client()
    return client.get_collection(name=collection_name)


def get_short_term_collection():
    """Get short-term memory collection."""
    return get_collection(SHORT_TERM_COLLECTION)


def get_long_term_collection():
    """Get long-term memory collection."""
    return get_collection(LONG_TERM_COLLECTION)


def get_user_profile_collection():
    """Get user profile collection."""
    return get_collection(USER_PROFILE_COLLECTION)
