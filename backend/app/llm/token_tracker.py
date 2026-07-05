from typing import Dict, Any
from loguru import logger
from datetime import datetime
import redis.asyncio as redis

from app.core.config import settings


class TokenTracker:
    """Track LLM token usage for cost monitoring."""
    
    def __init__(self):
        self.redis_url = settings.REDIS_URL
        self._client = None
    
    async def get_client(self):
        """Get Redis client."""
        if self._client is None:
            self._client = redis.from_url(self.redis_url, decode_responses=True)
        return self._client
    
    async def track_usage(
        self,
        user_id: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        total_tokens: int
    ):
        """Track token usage for a request."""
        try:
            client = await self.get_client()
            
            # Track daily usage
            date_key = f"tokens:daily:{datetime.utcnow().strftime('%Y-%m-%d')}"
            await client.hincrby(date_key, "total_tokens", total_tokens)
            await client.hincrby(date_key, "prompt_tokens", prompt_tokens)
            await client.hincrby(date_key, "completion_tokens", completion_tokens)
            await client.hincrby(date_key, "requests", 1)
            
            # Track per-user usage
            user_key = f"tokens:user:{user_id}"
            await client.hincrby(user_key, "total_tokens", total_tokens)
            await client.hincrby(user_key, "requests", 1)
            
            # Track per-model usage
            model_key = f"tokens:model:{model}"
            await client.hincrby(model_key, "total_tokens", total_tokens)
            await client.hincrby(model_key, "requests", 1)
            
            logger.info(f"Token usage tracked: {total_tokens} tokens for user {user_id}")
            
        except Exception as e:
            logger.error(f"Token tracking error: {e}")
    
    async def get_daily_usage(self, date: str = None) -> Dict[str, int]:
        """Get token usage for a specific date."""
        try:
            client = await self.get_client()
            date_key = f"tokens:daily:{date or datetime.utcnow().strftime('%Y-%m-%d')}"
            data = await client.hgetall(date_key)
            
            return {k: int(v) for k, v in data.items()} if data else {}
            
        except Exception as e:
            logger.error(f"Error getting daily usage: {e}")
            return {}
    
    async def get_user_usage(self, user_id: str) -> Dict[str, int]:
        """Get token usage for a specific user."""
        try:
            client = await self.get_client()
            user_key = f"tokens:user:{user_id}"
            data = await client.hgetall(user_key)
            
            return {k: int(v) for k, v in data.items()} if data else {}
            
        except Exception as e:
            logger.error(f"Error getting user usage: {e}")
            return {}
    
    async def get_model_usage(self, model: str) -> Dict[str, int]:
        """Get token usage for a specific model."""
        try:
            client = await self.get_client()
            model_key = f"tokens:model:{model}"
            data = await client.hgetall(model_key)
            
            return {k: int(v) for k, v in data.items()} if data else {}
            
        except Exception as e:
            logger.error(f"Error getting model usage: {e}")
            return {}
    
    async def close(self):
        """Close Redis connection."""
        if self._client:
            await self._client.close()


# Global token tracker instance
token_tracker = TokenTracker()
