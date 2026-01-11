"""
OpenAI LLM client.

Client for interacting with OpenAI's language models.
"""

from typing import Dict, List, Optional

import openai
from tenacity import retry, stop_after_attempt, wait_exponential

from src.core.config import get_settings
from src.core.exceptions import LLMError
from src.core.logging_config import get_logger

logger = get_logger(__name__)


class OpenAIClient:
    """
    Client for OpenAI language models.

    Handles completion requests with retry logic and error handling.
    """

    def __init__(
        self,
        api_key: str = None,
        model: str = "gpt-4o",
        temperature: float = 0.3,
        max_tokens: int = 1500,
    ):
        """
        Initialize OpenAI client.

        Args:
            api_key: OpenAI API key (if None, uses settings)
            model: Model to use (default: gpt-4o)
            temperature: Sampling temperature (0-2)
            max_tokens: Maximum tokens in response
        """
        settings = get_settings()
        self.api_key = api_key or settings.OPENAI_API_KEY
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens

        # Initialize OpenAI client
        self.client = openai.AsyncOpenAI(api_key=self.api_key)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def generate_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """
        Generate a completion from OpenAI.

        Args:
            system_prompt: System message/instructions
            user_prompt: User message/query
            temperature: Override default temperature
            max_tokens: Override default max_tokens

        Returns:
            Generated text completion

        Raises:
            LLMError: If completion generation fails
        """
        try:
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature or self.temperature,
                max_tokens=max_tokens or self.max_tokens,
            )

            completion = response.choices[0].message.content

            logger.debug(
                "LLM completion generated",
                model=self.model,
                prompt_length=len(system_prompt) + len(user_prompt),
                completion_length=len(completion),
                tokens_used=response.usage.total_tokens,
            )

            return completion

        except openai.APIError as e:
            logger.error("OpenAI API error during completion", error=str(e))
            raise LLMError(f"OpenAI API error: {str(e)}") from e
        except Exception as e:
            logger.error("Failed to generate completion", error=str(e))
            raise LLMError(f"Completion generation failed: {str(e)}") from e

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def generate_structured_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        response_format: Dict,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Dict:
        """
        Generate a structured JSON completion from OpenAI.

        Args:
            system_prompt: System message/instructions
            user_prompt: User message/query
            response_format: JSON schema for structured output
            temperature: Override default temperature
            max_tokens: Override default max_tokens

        Returns:
            Parsed JSON response

        Raises:
            LLMError: If completion generation fails
        """
        try:
            import json

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature or self.temperature,
                max_tokens=max_tokens or self.max_tokens,
                response_format={"type": "json_object"},
            )

            completion_text = response.choices[0].message.content
            completion_json = json.loads(completion_text)

            logger.debug(
                "Structured LLM completion generated",
                model=self.model,
                tokens_used=response.usage.total_tokens,
            )

            return completion_json

        except json.JSONDecodeError as e:
            logger.error("Failed to parse JSON response", error=str(e))
            raise LLMError(f"Invalid JSON response: {str(e)}") from e
        except openai.APIError as e:
            logger.error("OpenAI API error during structured completion", error=str(e))
            raise LLMError(f"OpenAI API error: {str(e)}") from e
        except Exception as e:
            logger.error("Failed to generate structured completion", error=str(e))
            raise LLMError(f"Structured completion generation failed: {str(e)}") from e

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def generate_with_context(
        self,
        system_prompt: str,
        user_prompt: str,
        context: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """
        Generate completion with additional context.

        Args:
            system_prompt: System message/instructions
            user_prompt: User message/query
            context: Additional context (e.g., from RAG retrieval)
            temperature: Override default temperature
            max_tokens: Override default max_tokens

        Returns:
            Generated text completion

        Raises:
            LLMError: If completion generation fails
        """
        try:
            # Build enhanced user prompt with context
            enhanced_user_prompt = f"""Context:
{context}

Query:
{user_prompt}
"""

            return await self.generate_completion(
                system_prompt=system_prompt,
                user_prompt=enhanced_user_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            )

        except Exception as e:
            logger.error("Failed to generate completion with context", error=str(e))
            raise

    async def test_connection(self) -> bool:
        """
        Test the connection to OpenAI API.

        Returns:
            True if connection is successful

        Raises:
            LLMError: If connection test fails
        """
        try:
            await self.generate_completion(
                system_prompt="You are a helpful assistant.",
                user_prompt="Say 'test successful'",
            )
            logger.info("OpenAI LLM client connection test successful")
            return True

        except Exception as e:
            logger.error("OpenAI LLM client connection test failed", error=str(e))
            raise LLMError(f"Connection test failed: {str(e)}") from e

    def estimate_tokens(self, text: str) -> int:
        """
        Estimate token count for text.

        Uses a rough approximation: 1 token ≈ 4 characters.

        Args:
            text: Text to estimate

        Returns:
            Estimated token count
        """
        return len(text) // 4
