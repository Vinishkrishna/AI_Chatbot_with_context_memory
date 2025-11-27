"""
LLM Service - OpenAI and Groq Integration
"""

from typing import List, Dict, Any, Optional, AsyncGenerator
import logging
import json

from app.core.config import settings

logger = logging.getLogger(__name__)

# Initialize client at module level
_client = None
_model = None
_provider = None

def _get_client():
    """Get or create the LLM client."""
    global _client, _model, _provider
    
    if _client is None:
        _provider = settings.LLM_PROVIDER.lower()
        
        if _provider == "groq":
            from groq import AsyncGroq
            _client = AsyncGroq(api_key=settings.GROQ_API_KEY)
            _model = settings.GROQ_MODEL
            logger.info(f"Initialized Groq with model: {_model}")
        else:
            from openai import AsyncOpenAI
            _client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
            _model = settings.OPENAI_MODEL
            logger.info(f"Initialized OpenAI with model: {_model}")
    
    return _client, _model


class LLMService:
    """Service for interacting with LLM providers (OpenAI or Groq)."""
    
    def __init__(self):
        self.client, self.model = _get_client()
        self.max_tokens = settings.OPENAI_MAX_TOKENS
        self.temperature = settings.OPENAI_TEMPERATURE
        self.total_tokens_used = 0
    
    async def generate_response(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        system_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generate a response from the LLM."""
        
        # Prepare messages with system prompt
        full_messages = []
        
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        
        full_messages.extend(messages)
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=full_messages,
                temperature=temperature or self.temperature,
                max_tokens=max_tokens or self.max_tokens
            )
            
            # Track token usage
            if response.usage:
                self.total_tokens_used += response.usage.total_tokens
            
            return {
                "content": response.choices[0].message.content,
                "finish_reason": response.choices[0].finish_reason,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                    "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                    "total_tokens": response.usage.total_tokens if response.usage else 0
                }
            }
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            raise
    
    async def generate_response_stream(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        system_prompt: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        """Generate a streaming response from the LLM."""
        
        # Prepare messages
        full_messages = []
        
        if system_prompt:
            full_messages.append({"role": "system", "content": system_prompt})
        
        full_messages.extend(messages)
        
        try:
            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=full_messages,
                temperature=temperature or self.temperature,
                max_tokens=max_tokens or self.max_tokens,
                stream=True
            )
            
            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
                    
        except Exception as e:
            logger.error(f"LLM streaming failed: {e}")
            raise
    
    async def extract_facts(self, conversation: str) -> List[str]:
        """Extract factual information from a conversation."""
        
        system_prompt = """You are a fact extraction system. Extract key facts and information from the conversation.
        Return the facts as a JSON array of strings.
        Focus on:
        - User preferences
        - Personal information (with privacy consideration)
        - Important decisions or statements
        - Key topics discussed
        
        Return ONLY the JSON array, no other text."""
        
        try:
            response = await self.generate_response(
                messages=[{"role": "user", "content": conversation}],
                system_prompt=system_prompt,
                temperature=0.3
            )
            
            # Parse JSON response
            facts = json.loads(response["content"])
            return facts if isinstance(facts, list) else []
            
        except json.JSONDecodeError:
            logger.warning("Failed to parse facts as JSON")
            return []
        except Exception as e:
            logger.error(f"Fact extraction failed: {e}")
            return []
    
    async def summarize_conversation(self, messages: List[Dict[str, str]]) -> str:
        """Summarize a conversation."""
        
        system_prompt = """Summarize the key points of this conversation concisely.
        Focus on:
        - Main topics discussed
        - Key decisions or conclusions
        - Important user preferences or information
        
        Keep the summary under 200 words."""
        
        conversation_text = "\n".join([
            f"{m['role'].upper()}: {m['content']}" for m in messages
        ])
        
        try:
            response = await self.generate_response(
                messages=[{"role": "user", "content": conversation_text}],
                system_prompt=system_prompt,
                temperature=0.3
            )
            
            return response["content"]
            
        except Exception as e:
            logger.error(f"Conversation summarization failed: {e}")
            return ""
    
    async def classify_intent(self, message: str) -> Dict[str, Any]:
        """Classify the intent of a user message."""
        
        system_prompt = """Classify the user's message intent.
        Return a JSON object with:
        {
            "intent": "question|request|statement|greeting|farewell|clarification|other",
            "topic": "brief topic description",
            "entities": ["list", "of", "key", "entities"],
            "needs_memory": true/false (whether this needs to retrieve past context)
        }
        
        Return ONLY the JSON object."""
        
        try:
            response = await self.generate_response(
                messages=[{"role": "user", "content": message}],
                system_prompt=system_prompt,
                temperature=0.2
            )
            
            return json.loads(response["content"])
            
        except json.JSONDecodeError:
            return {
                "intent": "other",
                "topic": "",
                "entities": [],
                "needs_memory": True
            }
        except Exception as e:
            logger.error(f"Intent classification failed: {e}")
            return {
                "intent": "other",
                "topic": "",
                "entities": [],
                "needs_memory": True
            }
    
    def get_token_usage(self) -> int:
        """Get total tokens used."""
        return self.total_tokens_used
    
    def reset_token_usage(self) -> None:
        """Reset token usage counter."""
        self.total_tokens_used = 0
