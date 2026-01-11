"""
Embedding generation service.

Generates vector embeddings using OpenAI's embedding models.
"""

from typing import List

import openai
from tenacity import retry, stop_after_attempt, wait_exponential

from src.core.config import get_settings
from src.core.exceptions import EmbeddingGenerationError
from src.core.logging_config import get_logger
from src.domain.entities.document import DocumentChunk

logger = get_logger(__name__)


class EmbeddingService:
    """
    Service for generating text embeddings.

    Uses OpenAI's text-embedding-3-small model for efficient vector generation.
    """

    def __init__(self, api_key: str = None, model: str = "text-embedding-3-small"):
        """
        Initialize embedding service.

        Args:
            api_key: OpenAI API key (if None, uses settings)
            model: Embedding model to use
        """
        settings = get_settings()
        self.api_key = api_key or settings.OPENAI_API_KEY
        self.model = model
        self.dimension = 1536  # text-embedding-3-small dimension

        # Initialize OpenAI client
        self.client = openai.AsyncOpenAI(api_key=self.api_key)

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.

        Args:
            text: Text to embed

        Returns:
            Embedding vector (1536 dimensions)

        Raises:
            EmbeddingGenerationError: If embedding generation fails
        """
        try:
            # Clean and prepare text
            cleaned_text = self._prepare_text(text)

            # Generate embedding
            response = await self.client.embeddings.create(
                input=cleaned_text,
                model=self.model,
            )

            embedding = response.data[0].embedding

            logger.debug(
                "Embedding generated",
                text_length=len(text),
                embedding_dimension=len(embedding),
            )

            return embedding

        except openai.APIError as e:
            logger.error("OpenAI API error during embedding generation", error=str(e))
            raise EmbeddingGenerationError(f"OpenAI API error: {str(e)}") from e
        except Exception as e:
            logger.error("Failed to generate embedding", error=str(e))
            raise EmbeddingGenerationError(f"Embedding generation failed: {str(e)}") from e

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def generate_embeddings_batch(
        self,
        texts: List[str],
        batch_size: int = 100,
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple texts in batches.

        Args:
            texts: List of texts to embed
            batch_size: Number of texts to process per API call

        Returns:
            List of embedding vectors

        Raises:
            EmbeddingGenerationError: If embedding generation fails
        """
        try:
            all_embeddings = []

            # Process in batches to avoid rate limits
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]

                # Clean texts
                cleaned_batch = [self._prepare_text(text) for text in batch]

                # Generate embeddings for batch
                response = await self.client.embeddings.create(
                    input=cleaned_batch,
                    model=self.model,
                )

                # Extract embeddings in correct order
                batch_embeddings = [item.embedding for item in response.data]
                all_embeddings.extend(batch_embeddings)

                logger.debug(
                    "Batch embeddings generated",
                    batch_size=len(batch),
                    total_processed=len(all_embeddings),
                )

            logger.info(
                "All embeddings generated",
                total_count=len(all_embeddings),
            )

            return all_embeddings

        except openai.APIError as e:
            logger.error("OpenAI API error during batch embedding generation", error=str(e))
            raise EmbeddingGenerationError(f"OpenAI API error: {str(e)}") from e
        except Exception as e:
            logger.error("Failed to generate batch embeddings", error=str(e))
            raise EmbeddingGenerationError(f"Batch embedding generation failed: {str(e)}") from e

    async def embed_chunks(self, chunks: List[DocumentChunk]) -> List[List[float]]:
        """
        Generate embeddings for document chunks.

        Args:
            chunks: List of DocumentChunk objects

        Returns:
            List of embedding vectors (same order as chunks)

        Raises:
            EmbeddingGenerationError: If embedding generation fails
        """
        try:
            # Extract text content from chunks
            texts = [chunk.content for chunk in chunks]

            # Generate embeddings
            embeddings = await self.generate_embeddings_batch(texts)

            logger.info(
                "Chunk embeddings generated",
                chunk_count=len(chunks),
            )

            return embeddings

        except Exception as e:
            logger.error("Failed to embed chunks", chunk_count=len(chunks), error=str(e))
            raise

    def _prepare_text(self, text: str) -> str:
        """
        Prepare text for embedding generation.

        Args:
            text: Raw text

        Returns:
            Cleaned text
        """
        # Remove excessive whitespace
        cleaned = " ".join(text.split())

        # Truncate if too long (OpenAI has a token limit)
        # text-embedding-3-small supports up to 8191 tokens
        max_chars = 8191 * 4  # Rough estimate: 1 token ≈ 4 chars
        if len(cleaned) > max_chars:
            cleaned = cleaned[:max_chars]
            logger.warning(
                "Text truncated for embedding",
                original_length=len(text),
                truncated_length=len(cleaned),
            )

        return cleaned

    async def get_embedding_dimension(self) -> int:
        """
        Get the dimension of embeddings produced by this service.

        Returns:
            Embedding dimension
        """
        return self.dimension

    async def test_connection(self) -> bool:
        """
        Test the connection to OpenAI API.

        Returns:
            True if connection is successful

        Raises:
            EmbeddingGenerationError: If connection test fails
        """
        try:
            await self.generate_embedding("test")
            logger.info("OpenAI embedding service connection test successful")
            return True

        except Exception as e:
            logger.error("OpenAI embedding service connection test failed", error=str(e))
            raise EmbeddingGenerationError(f"Connection test failed: {str(e)}") from e
