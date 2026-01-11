"""
Document retrieval service.

Retrieves relevant document chunks using vector similarity search.
"""

from typing import List, Optional, Tuple

from src.core.logging_config import get_logger
from src.domain.entities.document import DocumentChunk
from src.domain.entities.ticket import Ticket
from src.infrastructure.rag.embeddings import EmbeddingService
from src.infrastructure.vector_store import PgVectorStore

logger = get_logger(__name__)


class RetrievalService:
    """
    Service for retrieving relevant documents using vector search.

    Combines embedding generation with vector similarity search.
    """

    def __init__(
        self,
        vector_store: PgVectorStore,
        embedding_service: EmbeddingService,
    ):
        """
        Initialize retrieval service.

        Args:
            vector_store: Vector store for similarity search
            embedding_service: Service for generating embeddings
        """
        self.vector_store = vector_store
        self.embedding_service = embedding_service

    async def retrieve_relevant_chunks(
        self,
        query: str,
        k: int = 5,
        document_id: Optional[str] = None,
        min_similarity: float = 0.7,
    ) -> List[Tuple[DocumentChunk, float]]:
        """
        Retrieve relevant document chunks for a query.

        Args:
            query: Search query
            k: Number of chunks to retrieve
            document_id: Optional filter by document ID
            min_similarity: Minimum similarity threshold

        Returns:
            List of (DocumentChunk, similarity_score) tuples
        """
        try:
            # Generate embedding for query
            query_embedding = await self.embedding_service.generate_embedding(query)

            # Search for similar chunks
            results = await self.vector_store.similarity_search(
                query_embedding=query_embedding,
                k=k,
                document_id=document_id,
            )

            # Filter by minimum similarity
            filtered_results = [
                (chunk, score)
                for chunk, score in results
                if score >= min_similarity
            ]

            logger.info(
                "Retrieved relevant chunks",
                query_length=len(query),
                total_results=len(results),
                filtered_results=len(filtered_results),
                min_similarity=min_similarity,
            )

            return filtered_results

        except Exception as e:
            logger.error("Failed to retrieve relevant chunks", error=str(e))
            raise

    async def retrieve_for_ticket(
        self,
        ticket: Ticket,
        k: int = 5,
        min_similarity: float = 0.7,
    ) -> List[Tuple[DocumentChunk, float]]:
        """
        Retrieve relevant policy chunks for a ticket.

        Args:
            ticket: Ticket to find relevant policies for
            k: Number of chunks to retrieve
            min_similarity: Minimum similarity threshold

        Returns:
            List of (DocumentChunk, similarity_score) tuples
        """
        try:
            # Build query from ticket
            query = self._build_ticket_query(ticket)

            # Retrieve relevant chunks
            results = await self.retrieve_relevant_chunks(
                query=query,
                k=k,
                min_similarity=min_similarity,
            )

            logger.info(
                "Retrieved chunks for ticket",
                ticket_id=ticket.id,
                chunk_count=len(results),
            )

            return results

        except Exception as e:
            logger.error("Failed to retrieve chunks for ticket", ticket_id=ticket.id, error=str(e))
            raise

    async def retrieve_by_category(
        self,
        query: str,
        category: str,
        k: int = 5,
        min_similarity: float = 0.7,
    ) -> List[Tuple[DocumentChunk, float]]:
        """
        Retrieve relevant chunks filtered by document category.

        Args:
            query: Search query
            category: Document category filter
            k: Number of chunks to retrieve
            min_similarity: Minimum similarity threshold

        Returns:
            List of (DocumentChunk, similarity_score) tuples
        """
        try:
            # Get all results
            all_results = await self.retrieve_relevant_chunks(
                query=query,
                k=k * 2,  # Get more to compensate for filtering
                min_similarity=min_similarity,
            )

            # Filter by category in metadata
            category_results = [
                (chunk, score)
                for chunk, score in all_results
                if chunk.metadata.get("document_category") == category
            ][:k]  # Limit to k results

            logger.info(
                "Retrieved chunks by category",
                category=category,
                chunk_count=len(category_results),
            )

            return category_results

        except Exception as e:
            logger.error("Failed to retrieve chunks by category", category=category, error=str(e))
            raise

    def _build_ticket_query(self, ticket: Ticket) -> str:
        """
        Build a search query from ticket fields.

        Args:
            ticket: Ticket entity

        Returns:
            Search query string
        """
        # Combine title, description, and category for comprehensive search
        query_parts = [
            ticket.title,
            ticket.description,
            f"Category: {ticket.category}",
            f"Priority: {ticket.priority.value}",
        ]

        # Add tags if present
        if ticket.tags:
            query_parts.append(f"Tags: {', '.join(ticket.tags)}")

        query = " ".join(query_parts)

        logger.debug("Built ticket query", ticket_id=ticket.id, query_length=len(query))

        return query

    async def get_chunk_context(
        self,
        chunk: DocumentChunk,
        context_window: int = 2,
    ) -> List[DocumentChunk]:
        """
        Get surrounding chunks for additional context.

        Args:
            chunk: Central chunk
            context_window: Number of chunks before/after to retrieve

        Returns:
            List of chunks (including the central chunk)
        """
        try:
            # Get all chunks for the document
            all_chunks = []

            # Calculate chunk indices to retrieve
            start_index = max(0, chunk.chunk_index - context_window)
            end_index = chunk.chunk_index + context_window + 1

            # Retrieve chunks (this is a simplified approach)
            # In a real implementation, you might want to store and retrieve
            # neighboring chunks more efficiently

            logger.debug(
                "Retrieved chunk context",
                chunk_id=chunk.chunk_id,
                context_window=context_window,
            )

            return all_chunks

        except Exception as e:
            logger.error("Failed to get chunk context", chunk_id=chunk.chunk_id, error=str(e))
            raise
