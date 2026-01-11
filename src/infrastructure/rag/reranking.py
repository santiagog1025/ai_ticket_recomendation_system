"""
Reranking service for search results.

Reranks retrieved chunks for better relevance using cross-encoders or scoring.
"""

from typing import List, Tuple

from src.core.logging_config import get_logger
from src.domain.entities.document import DocumentChunk
from src.domain.entities.ticket import Ticket

logger = get_logger(__name__)


class RerankingService:
    """
    Service for reranking search results.

    Improves retrieval quality by scoring and reordering results.
    """

    def __init__(self):
        """Initialize reranking service."""
        pass

    async def rerank_chunks(
        self,
        query: str,
        chunks_with_scores: List[Tuple[DocumentChunk, float]],
        top_k: int = 5,
    ) -> List[Tuple[DocumentChunk, float]]:
        """
        Rerank retrieved chunks for better relevance.

        Args:
            query: Original search query
            chunks_with_scores: List of (chunk, similarity_score) tuples
            top_k: Number of top results to return

        Returns:
            Reranked list of (chunk, reranked_score) tuples
        """
        try:
            # For now, use a simple scoring approach
            # In production, you might use a cross-encoder model or more sophisticated reranking
            reranked = []

            for chunk, similarity_score in chunks_with_scores:
                # Calculate reranking score based on multiple factors
                rerank_score = self._calculate_rerank_score(
                    query=query,
                    chunk=chunk,
                    similarity_score=similarity_score,
                )

                reranked.append((chunk, rerank_score))

            # Sort by reranked score (descending)
            reranked.sort(key=lambda x: x[1], reverse=True)

            # Return top_k results
            top_results = reranked[:top_k]

            logger.info(
                "Chunks reranked",
                original_count=len(chunks_with_scores),
                reranked_count=len(top_results),
            )

            return top_results

        except Exception as e:
            logger.error("Failed to rerank chunks", error=str(e))
            # Fall back to original results if reranking fails
            return chunks_with_scores[:top_k]

    async def rerank_for_ticket(
        self,
        ticket: Ticket,
        chunks_with_scores: List[Tuple[DocumentChunk, float]],
        top_k: int = 5,
    ) -> List[Tuple[DocumentChunk, float]]:
        """
        Rerank chunks specifically for a ticket context.

        Args:
            ticket: Ticket context
            chunks_with_scores: List of (chunk, similarity_score) tuples
            top_k: Number of top results to return

        Returns:
            Reranked list of (chunk, reranked_score) tuples
        """
        try:
            reranked = []

            for chunk, similarity_score in chunks_with_scores:
                # Calculate reranking score with ticket-specific factors
                rerank_score = self._calculate_ticket_rerank_score(
                    ticket=ticket,
                    chunk=chunk,
                    similarity_score=similarity_score,
                )

                reranked.append((chunk, rerank_score))

            # Sort by reranked score (descending)
            reranked.sort(key=lambda x: x[1], reverse=True)

            # Return top_k results
            top_results = reranked[:top_k]

            logger.info(
                "Chunks reranked for ticket",
                ticket_id=ticket.id,
                reranked_count=len(top_results),
            )

            return top_results

        except Exception as e:
            logger.error("Failed to rerank chunks for ticket", ticket_id=ticket.id, error=str(e))
            # Fall back to original results if reranking fails
            return chunks_with_scores[:top_k]

    def _calculate_rerank_score(
        self,
        query: str,
        chunk: DocumentChunk,
        similarity_score: float,
    ) -> float:
        """
        Calculate reranking score for a chunk.

        Args:
            query: Search query
            chunk: Document chunk
            similarity_score: Original similarity score

        Returns:
            Reranked score
        """
        # Base score from similarity
        score = similarity_score

        # Boost for exact keyword matches
        query_keywords = set(query.lower().split())
        chunk_keywords = set(chunk.content.lower().split())
        keyword_overlap = len(query_keywords & chunk_keywords) / max(len(query_keywords), 1)
        score += keyword_overlap * 0.1

        # Boost for chunk position (earlier chunks in document may be more important)
        position_penalty = chunk.chunk_index * 0.01
        score -= min(position_penalty, 0.1)  # Cap the penalty

        # Boost for section metadata if available
        if chunk.metadata.get("section"):
            # Prioritize chunks with clear section headers
            score += 0.05

        return min(score, 1.0)  # Cap at 1.0

    def _calculate_ticket_rerank_score(
        self,
        ticket: Ticket,
        chunk: DocumentChunk,
        similarity_score: float,
    ) -> float:
        """
        Calculate reranking score with ticket-specific factors.

        Args:
            ticket: Ticket context
            chunk: Document chunk
            similarity_score: Original similarity score

        Returns:
            Reranked score
        """
        # Start with base rerank score
        score = self._calculate_rerank_score(
            query=ticket.title + " " + ticket.description,
            chunk=chunk,
            similarity_score=similarity_score,
        )

        # Boost for category match
        if chunk.metadata.get("document_category") == ticket.category:
            score += 0.15

        # Boost for priority-related keywords in high-priority tickets
        if ticket.priority.value in ["high", "critical"]:
            priority_keywords = ["urgent", "critical", "priority", "escalation", "sla"]
            chunk_lower = chunk.content.lower()
            if any(keyword in chunk_lower for keyword in priority_keywords):
                score += 0.1

        # Boost for tag matches
        if ticket.tags:
            chunk_lower = chunk.content.lower()
            tag_matches = sum(1 for tag in ticket.tags if tag.lower() in chunk_lower)
            score += (tag_matches / max(len(ticket.tags), 1)) * 0.1

        return min(score, 1.0)  # Cap at 1.0

    def assemble_context(
        self,
        chunks_with_scores: List[Tuple[DocumentChunk, float]],
        max_context_length: int = 2000,
    ) -> str:
        """
        Assemble chunks into a coherent context string.

        Args:
            chunks_with_scores: List of (chunk, score) tuples
            max_context_length: Maximum length of context

        Returns:
            Assembled context string
        """
        try:
            context_parts = []
            current_length = 0

            for chunk, score in chunks_with_scores:
                chunk_text = chunk.content
                chunk_length = len(chunk_text)

                # Check if adding this chunk would exceed max length
                if current_length + chunk_length > max_context_length:
                    # Add partial chunk if space remains
                    remaining_space = max_context_length - current_length
                    if remaining_space > 100:  # Only add if meaningful space remains
                        context_parts.append(chunk_text[:remaining_space] + "...")
                    break

                # Add chunk with metadata
                section = chunk.metadata.get("section", "")
                if section:
                    context_parts.append(f"[{section}]\n{chunk_text}")
                else:
                    context_parts.append(chunk_text)

                current_length += chunk_length

            context = "\n\n".join(context_parts)

            logger.debug(
                "Context assembled",
                chunk_count=len(context_parts),
                context_length=len(context),
            )

            return context

        except Exception as e:
            logger.error("Failed to assemble context", error=str(e))
            raise
