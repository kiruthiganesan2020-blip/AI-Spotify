from typing import Optional, Dict, Any
from loguru import logger
import hashlib
import json

import redis.asyncio as redis
from app.core.config import settings


class LLMCache:
    """Cache LLM responses to reduce API calls and costs."""
    
    def __init__(self):
        self.redis_url = settings.REDIS_URL
        self.ttl = 3600  # 1 hour default TTL
        self._client: Optional[redis.Redis] = None
    
    async def get_client(self) -> redis.Redis:
        """Get Redis client (lazy initialization)."""
        if self._client is None:
            self._client = redis.from_url(self.redis_url, decode_responses=True)
        return self._client
    
    def _generate_key(self, prompt: str, **kwargs) -> str:
        """Generate cache key from prompt and parameters."""
        # Create a hash of the prompt and parameters
        key_data = {
            "prompt": prompt,
            "kwargs": kwargs
        }
        key_str = json.dumps(key_data, sort_keys=True)
        return f"llm:cache:{hashlib.md5(key_str.encode()).hexdigest()}"
    
    async def get(self, prompt: str, **kwargs) -> Optional[str]:
        """Get cached response if available."""
        try:
            client = await self.get_client()
            key = self._generate_key(prompt, **kwargs)
            cached = await client.get(key)
            
            if cached:
                logger.info("Cache hit for LLM request")
                return cached
            else:
                logger.info("Cache miss for LLM request")
                return None
                
        except Exception as e:
            logger.error(f"Cache get error: {e}")
            return None
    
    async def set(self, prompt: str, response: str, ttl: Optional[int] = None, **kwargs) -> bool:
        """Cache a response."""
        try:
            client = await self.get_client()
            key = self._generate_key(prompt, **kwargs)
            cache_ttl = ttl or self.ttl
            
            await client.setex(key, cache_ttl, response)
            logger.info(f"Cached LLM response with TTL {cache_ttl}")
            return True
            
        except Exception as e:
            logger.error(f"Cache set error: {e}")
            return False
    
    async def delete(self, prompt: str, **kwargs) -> bool:
        """Delete a cached response."""
        try:
            client = await self.get_client()
            key = self._generate_key(prompt, **kwargs)
            await client.delete(key)
            logger.info("Deleted cached LLM response")
            return True
            
        except Exception as e:
            logger.error(f"Cache delete error: {e}")
            return False
    
    async def clear_all(self) -> bool:
        """Clear all LLM cache entries."""
        try:
            client = await self.get_client()
            keys = await client.keys("llm:cache:*")
            if keys:
                await client.delete(*keys)
                logger.info(f"Cleared {len(keys)} cache entries")
            return True
            
        except Exception as e:
            logger.error(f"Cache clear error: {e}")
            return False
    
    async def close(self):
        """Close Redis connection."""
        if self._client:
            await self._client.close()
            logger.info("LLM cache connection closed")


# Global cache instance
llm_cache = LLMCache()
