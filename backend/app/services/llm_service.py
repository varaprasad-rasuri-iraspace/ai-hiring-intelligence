"""LLM Service for AI agent interactions with metrics tracking."""

import json
import logging
import asyncio
import time
from typing import Any, Type, TypeVar
from openai import AsyncOpenAI, OpenAIError
from pydantic import BaseModel

from app.config import get_settings
from app.services.metrics_service import record_llm_call

settings = get_settings()
logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class LLMService:
    """Service for interacting with OpenAI-compatible LLMs with metrics tracking."""

    def __init__(self):
        # Validate API key
        if not settings.openai_api_key or settings.openai_api_key == "your-openai-api-key-here":
            logger.error("OPENAI_API_KEY is not configured! AI features will not work.")
            self.client = None
        else:
            self.client = AsyncOpenAI(
                api_key=settings.openai_api_key,
                base_url=settings.openai_api_base,
                timeout=30.0,
                max_retries=0,
            )
        self.model = settings.openai_model
        self.max_tokens = settings.openai_max_tokens
        self.temperature = settings.openai_temperature
    
    async def chat(
        self,
        messages: list[dict[str, str]],
        system_prompt: str | None = None,
        response_format: Type[T] | None = None,
    ) -> str | T:
        """
        Send a chat completion request to the LLM.

        Args:
            messages: List of message dictionaries with 'role' and 'content'
            system_prompt: Optional system prompt to prepend
            response_format: Optional Pydantic model for structured output

        Returns:
            Response text or parsed Pydantic model
        """
        # Check if client is initialized (API key was valid)
        if self.client is None:
            logger.error("LLM client not initialized - OPENAI_API_KEY may be missing")
            raise LLMError("OpenAI API key not configured. AI features are disabled.")

        # Prepare messages
        formatted_messages = []

        if system_prompt:
            formatted_messages.append({
                "role": "system",
                "content": system_prompt
            })

        formatted_messages.extend(messages)

        # Build request kwargs
        request_kwargs = {
            "model": self.model,
            "messages": formatted_messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }

        # Add response format if specified
        if response_format:
            # Convert Pydantic model to JSON schema for OpenAI API
            try:
                json_schema = response_format.model_json_schema()
                request_kwargs["response_format"] = {
                    "type": "json_schema",
                    "json_schema": {
                        "name": response_format.__name__,
                        "schema": json_schema,
                        "strict": True
                    }
                }
            except Exception as e:
                logger.warning(f"Failed to convert response_format to JSON schema: {e}")
                # Fallback to json_object mode
                request_kwargs["response_format"] = {"type": "json_object"}

        # Retry logic for connection errors with metrics tracking
        max_retries = 3
        retry_delay = 1.5  # seconds
        last_error: Exception | None = None
        start_time = time.time()
        
        for attempt in range(max_retries):
            attempt_start = time.time()
            try:
                response = await self.client.chat.completions.create(**request_kwargs)
                latency_ms = (time.time() - attempt_start) * 1000

                # Extract usage metrics
                prompt_tokens = response.usage.prompt_tokens if response.usage else 0
                completion_tokens = response.usage.completion_tokens if response.usage else 0

                # Record successful call metrics
                record_llm_call(
                    model=self.model,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    latency_ms=latency_ms,
                    success=True,
                    agent_name=None,  # Agent name can be set by caller
                    task_type=response_format.__name__ if response_format else None,
                )

                content = response.choices[0].message.content

                if response_format and content:
                    # Parse into Pydantic model with validation
                    try:
                        result = response_format.model_validate_json(content)
                        # Validate structured output
                        self._validate_structured_output(result, response_format)
                        return result
                    except Exception as parse_error:
                        logger.error(f"Failed to parse structured output: {parse_error}")
                        raise LLMError(f"Failed to parse LLM response: {parse_error}")

                return content or ""

            except OpenAIError as e:
                latency_ms = (time.time() - attempt_start) * 1000
                last_error = e
                error_msg = str(e)
                
                # Record failed call metrics
                record_llm_call(
                    model=self.model,
                    prompt_tokens=0,
                    completion_tokens=0,
                    latency_ms=latency_ms,
                    success=False,
                    error_message=error_msg,
                    agent_name=None,
                    task_type=response_format.__name__ if response_format else None,
                )
                
                if "Connection error" in error_msg or "timeout" in error_msg.lower():
                    if attempt < max_retries - 1:
                        logger.debug(
                            "OpenAI transient error, retrying (%s/%s): %s",
                            attempt + 1,
                            max_retries,
                            type(e).__name__,
                        )
                        await asyncio.sleep(retry_delay)
                        continue
                logger.error("OpenAI API error: %s", error_msg)
                raise LLMError(f"LLM request failed: {error_msg}") from e
            except Exception as e:
                latency_ms = (time.time() - attempt_start) * 1000
                last_error = e
                error_msg = str(e)
                
                # Record failed call metrics
                record_llm_call(
                    model=self.model,
                    prompt_tokens=0,
                    completion_tokens=0,
                    latency_ms=latency_ms,
                    success=False,
                    error_message=error_msg,
                    agent_name=None,
                    task_type=response_format.__name__ if response_format else None,
                )
                
                if "Connection error" in error_msg or "timeout" in error_msg.lower():
                    if attempt < max_retries - 1:
                        logger.debug(
                            "Transient connection error, retrying (%s/%s): %s",
                            attempt + 1,
                            max_retries,
                            type(e).__name__,
                        )
                        await asyncio.sleep(retry_delay)
                        continue
                logger.error("Unexpected error in LLM chat: %s", error_msg)
                raise LLMError(f"Unexpected error: {error_msg}") from e

        logger.warning(
            "OpenAI request failed after %s attempts due to transient connectivity issues: %s",
            max_retries,
            type(last_error).__name__ if last_error else "UnknownError",
        )
        raise LLMError("LLM request failed: Connection error.")
    
    def _validate_structured_output(self, result: Any, expected_format: Type[BaseModel]) -> bool:
        """
        Validate structured output from LLM.
        
        Args:
            result: The parsed result to validate
            expected_format: The expected Pydantic model type
            
        Returns:
            True if valid, raises LLMError if invalid
        """
        try:
            # Check if result is instance of expected type
            if not isinstance(result, expected_format):
                raise ValueError(f"Result type mismatch: expected {expected_format.__name__}, got {type(result).__name__}")
            
            # For Pydantic models, we can validate field constraints
            if hasattr(result, 'model_validate'):
                # Additional field validation can be added here
                pass
            
            return True
        except Exception as e:
            logger.error(f"Structured output validation failed: {e}")
            raise LLMError(f"Invalid structured output: {e}")
    
    async def chat_with_prompt(
        self,
        prompt: str,
        system_prompt: str | None = None,
        response_format: Type[T] | None = None,
    ) -> str | T:
        """
        Send a simple prompt to the LLM.
        
        Args:
            prompt: User prompt text
            system_prompt: Optional system prompt
            response_format: Optional Pydantic model for structured output
            
        Returns:
            Response text or parsed Pydantic model
        """
        messages = [{"role": "user", "content": prompt}]
        return await self.chat(messages, system_prompt, response_format)
    
    async def extract_structured(
        self,
        text: str,
        system_prompt: str,
        response_format: Type[T],
    ) -> T:
        """
        Extract structured data from text using the LLM.
        
        Args:
            text: Input text to analyze
            system_prompt: System prompt with extraction instructions
            response_format: Pydantic model for output
            
        Returns:
            Parsed Pydantic model with extracted data
        """
        messages = [{
            "role": "user",
            "content": f"Please analyze the following text and extract the requested information:\n\n{text}"
        }]
        
        return await self.chat(messages, system_prompt, response_format)
    
    async def batch_chat(
        self,
        prompts: list[str],
        system_prompt: str | None = None,
    ) -> list[str]:
        """
        Process multiple prompts in batch.
        
        Args:
            prompts: List of user prompts
            system_prompt: Optional system prompt
            
        Returns:
            List of response texts
        """
        results = []
        for prompt in prompts:
            try:
                response = await self.chat_with_prompt(prompt, system_prompt)
                results.append(response if isinstance(response, str) else "")
            except Exception as e:
                results.append(f"Error: {str(e)}")
        
        return results


class LLMError(Exception):
    """Custom exception for LLM-related errors"""
    pass


# Singleton instance
_llm_service: LLMService | None = None


def get_llm_service() -> LLMService:
    """Get or create the singleton LLM service instance"""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
