from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
from loguru import logger

from app.core.config import settings


class LLMClient(ABC):
    """Abstract base class for LLM clients."""
    
    @abstractmethod
    async def generate(self, prompt: str, **kwargs) -> str:
        """Generate a response from the LLM."""
        pass
    
    @abstractmethod
    async def generate_structured(self, prompt: str, schema: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """Generate a structured response from the LLM."""
        pass


class OpenAIClient(LLMClient):
    """OpenAI GPT client implementation."""
    
    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY
        self.model = settings.LLM_MODEL
        self.temperature = settings.LLM_TEMPERATURE
        self.max_tokens = settings.LLM_MAX_TOKENS
        
        if not self.api_key:
            logger.warning("OpenAI API key not configured")
    
    async def generate(self, prompt: str, **kwargs) -> str:
        """Generate a response using OpenAI API."""
        try:
            from openai import AsyncOpenAI
            
            client = AsyncOpenAI(api_key=self.api_key)
            
            response = await client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=kwargs.get("temperature", self.temperature),
                max_tokens=kwargs.get("max_tokens", self.max_tokens)
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"OpenAI generation error: {e}")
            raise
    
    async def generate_structured(self, prompt: str, schema: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """Generate a structured response using OpenAI API with JSON mode."""
        try:
            from openai import AsyncOpenAI
            
            client = AsyncOpenAI(api_key=self.api_key)
            
            # Add JSON formatting instruction to prompt
            json_prompt = f"{prompt}\n\nRespond with a JSON object matching this schema: {schema}"
            
            response = await client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": json_prompt}],
                temperature=kwargs.get("temperature", self.temperature),
                max_tokens=kwargs.get("max_tokens", self.max_tokens),
                response_format={"type": "json_object"}
            )
            
            import json
            return json.loads(response.choices[0].message.content)
            
        except Exception as e:
            logger.error(f"OpenAI structured generation error: {e}")
            raise


class AnthropicClient(LLMClient):
    """Anthropic Claude client implementation."""
    
    def __init__(self):
        self.api_key = settings.ANTHROPIC_API_KEY
        self.model = "claude-3-sonnet-20240229"
        self.temperature = settings.LLM_TEMPERATURE
        self.max_tokens = settings.LLM_MAX_TOKENS
        
        if not self.api_key:
            logger.warning("Anthropic API key not configured")
    
    async def generate(self, prompt: str, **kwargs) -> str:
        """Generate a response using Anthropic API."""
        try:
            import anthropic
            
            client = anthropic.AsyncAnthropic(api_key=self.api_key)
            
            response = await client.messages.create(
                model=self.model,
                max_tokens=kwargs.get("max_tokens", self.max_tokens),
                temperature=kwargs.get("temperature", self.temperature),
                messages=[{"role": "user", "content": prompt}]
            )
            
            return response.content[0].text
            
        except Exception as e:
            logger.error(f"Anthropic generation error: {e}")
            raise
    
    async def generate_structured(self, prompt: str, schema: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """Generate a structured response using Anthropic API."""
        try:
            import anthropic
            import json
            
            client = anthropic.AsyncAnthropic(api_key=self.api_key)
            
            # Add JSON formatting instruction to prompt
            json_prompt = f"{prompt}\n\nRespond with a JSON object matching this schema: {schema}"
            
            response = await client.messages.create(
                model=self.model,
                max_tokens=kwargs.get("max_tokens", self.max_tokens),
                temperature=kwargs.get("temperature", self.temperature),
                messages=[{"role": "user", "content": json_prompt}]
            )
            
            return json.loads(response.content[0].text)
            
        except Exception as e:
            logger.error(f"Anthropic structured generation error: {e}")
            raise


class GeminiClient(LLMClient):
    """Google Gemini client implementation."""
    
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.model = settings.LLM_MODEL or "gemini-1.5-pro"
        self.temperature = settings.LLM_TEMPERATURE
        self.max_tokens = settings.LLM_MAX_TOKENS
        
        if not self.api_key:
            logger.warning("Gemini API key not configured")
    
    async def generate(self, prompt: str, **kwargs) -> str:
        """Generate a response using Google Gemini API."""
        try:
            import google.generativeai as genai
            
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel(
                model_name=self.model,
                generation_config=genai.GenerationConfig(
                    temperature=kwargs.get("temperature", self.temperature),
                    max_output_tokens=kwargs.get("max_tokens", self.max_tokens)
                )
            )
            
            response = await model.generate_content_async(prompt)
            return response.text
            
        except Exception as e:
            logger.error(f"Gemini generation error: {e}")
            raise
    
    async def generate_structured(self, prompt: str, schema: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """Generate a structured response using Google Gemini API."""
        try:
            import google.generativeai as genai
            import json
            
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel(
                model_name=self.model,
                generation_config=genai.GenerationConfig(
                    temperature=kwargs.get("temperature", self.temperature),
                    max_output_tokens=kwargs.get("max_tokens", self.max_tokens),
                    response_mime_type="application/json"
                )
            )
            
            # Add JSON formatting instruction to prompt
            json_prompt = f"{prompt}\n\nRespond with a JSON object matching this schema: {schema}"
            
            response = await model.generate_content_async(json_prompt)
            return json.loads(response.text)
            
        except Exception as e:
            logger.error(f"Gemini structured generation error: {e}")
            raise


class FallbackLLMClient(LLMClient):
    """Local fallback used when no external LLM API key is configured."""

    async def generate(self, prompt: str, **kwargs) -> str:
        raise RuntimeError(
            "No LLM API key configured. Set GEMINI_API_KEY, OPENAI_API_KEY, or ANTHROPIC_API_KEY."
        )

    async def generate_structured(self, prompt: str, schema: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        raise RuntimeError(
            "No LLM API key configured. Set GEMINI_API_KEY, OPENAI_API_KEY, or ANTHROPIC_API_KEY."
        )


def get_llm_client() -> LLMClient:
    """Factory function to get the appropriate LLM client."""
    if settings.GEMINI_API_KEY:
        logger.info("Using Google Gemini client")
        return GeminiClient()
    elif settings.OPENAI_API_KEY:
        logger.info("Using OpenAI client")
        return OpenAIClient()
    elif settings.ANTHROPIC_API_KEY:
        logger.info("Using Anthropic client")
        return AnthropicClient()
    else:
        logger.warning("No LLM API key configured; using fallback LLM client")
        return FallbackLLMClient()
