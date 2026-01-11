"""
RAG (Retrieval-Augmented Generation) pipeline.

Orchestrates the complete RAG workflow: retrieval, reranking, and generation.
"""

from typing import List, Optional, Tuple

from src.core.logging_config import get_logger
from src.domain.entities.document import DocumentChunk
from src.domain.entities.ticket import Ticket
from src.infrastructure.llm import OpenAIClient
from src.infrastructure.rag.embeddings import EmbeddingService
from src.infrastructure.rag.reranking import RerankingService
from src.infrastructure.rag.retrieval import RetrievalService
from src.infrastructure.vector_store import PgVectorStore

logger = get_logger(__name__)


class RAGPipeline:
    """
    Complete RAG pipeline for ticket analysis.

    Combines retrieval, reranking, and LLM generation.
    """

    def __init__(
        self,
        vector_store: PgVectorStore,
        embedding_service: EmbeddingService,
        llm_client: OpenAIClient,
    ):
        """
        Initialize RAG pipeline.

        Args:
            vector_store: Vector store for similarity search
            embedding_service: Service for generating embeddings
            llm_client: LLM client for generation
        """
        self.vector_store = vector_store
        self.embedding_service = embedding_service
        self.llm_client = llm_client

        # Initialize sub-services
        self.retrieval_service = RetrievalService(vector_store, embedding_service)
        self.reranking_service = RerankingService()

    async def analyze_ticket(
        self,
        ticket: Ticket,
        k: int = 5,
        min_similarity: float = 0.7,
    ) -> dict:
        """
        Analyze a ticket using RAG pipeline.

        Args:
            ticket: Ticket to analyze
            k: Number of relevant chunks to retrieve
            min_similarity: Minimum similarity threshold

        Returns:
            Analysis result with recommendations and context
        """
        try:
            logger.info("Starting RAG analysis for ticket", ticket_id=ticket.id)

            # Step 1: Retrieve relevant policy chunks
            chunks_with_scores = await self.retrieval_service.retrieve_for_ticket(
                ticket=ticket,
                k=k * 2,  # Retrieve more for reranking
                min_similarity=min_similarity,
            )

            if not chunks_with_scores:
                logger.warning("No relevant chunks found for ticket", ticket_id=ticket.id)
                return {
                    "recommendations": [],
                    "context_chunks": [],
                    "analysis": "No relevant policy documents found for this ticket.",
                }

            # Step 2: Rerank chunks for better relevance
            reranked_chunks = await self.reranking_service.rerank_for_ticket(
                ticket=ticket,
                chunks_with_scores=chunks_with_scores,
                top_k=k,
            )

            # Step 3: Assemble context
            context = self.reranking_service.assemble_context(
                chunks_with_scores=reranked_chunks,
                max_context_length=2000,
            )

            # Step 4: Generate LLM analysis with context
            analysis = await self._generate_ticket_analysis(
                ticket=ticket,
                context=context,
            )

            result = {
                "recommendations": analysis.get("recommendations", []),
                "context_chunks": [
                    {
                        "chunk_id": chunk.chunk_id,
                        "content": chunk.content,
                        "score": score,
                        "metadata": chunk.metadata,
                    }
                    for chunk, score in reranked_chunks
                ],
                "analysis": analysis.get("analysis", ""),
                "confidence": analysis.get("confidence", 0.0),
            }

            logger.info(
                "RAG analysis completed",
                ticket_id=ticket.id,
                recommendations_count=len(result["recommendations"]),
            )

            return result

        except Exception as e:
            logger.error("RAG analysis failed", ticket_id=ticket.id, error=str(e))
            raise

    async def get_policy_answer(
        self,
        question: str,
        k: int = 5,
        min_similarity: float = 0.7,
    ) -> dict:
        """
        Answer a question using policy documents.

        Args:
            question: Question to answer
            k: Number of relevant chunks to retrieve
            min_similarity: Minimum similarity threshold

        Returns:
            Answer with supporting context
        """
        try:
            logger.info("Answering policy question", question_length=len(question))

            # Step 1: Retrieve relevant chunks
            chunks_with_scores = await self.retrieval_service.retrieve_relevant_chunks(
                query=question,
                k=k * 2,
                min_similarity=min_similarity,
            )

            if not chunks_with_scores:
                return {
                    "answer": "No relevant policy information found for this question.",
                    "sources": [],
                    "confidence": 0.0,
                }

            # Step 2: Rerank chunks
            reranked_chunks = await self.reranking_service.rerank_chunks(
                query=question,
                chunks_with_scores=chunks_with_scores,
                top_k=k,
            )

            # Step 3: Assemble context
            context = self.reranking_service.assemble_context(
                chunks_with_scores=reranked_chunks,
                max_context_length=2000,
            )

            # Step 4: Generate answer
            answer = await self._generate_policy_answer(
                question=question,
                context=context,
            )

            result = {
                "answer": answer.get("answer", ""),
                "sources": [
                    {
                        "chunk_id": chunk.chunk_id,
                        "content": chunk.content[:200] + "...",  # Truncate for brevity
                        "score": score,
                        "section": chunk.metadata.get("section"),
                    }
                    for chunk, score in reranked_chunks
                ],
                "confidence": answer.get("confidence", 0.0),
            }

            logger.info("Policy question answered", sources_count=len(result["sources"]))

            return result

        except Exception as e:
            logger.error("Failed to answer policy question", error=str(e))
            raise

    async def _generate_ticket_analysis(
        self,
        ticket: Ticket,
        context: str,
    ) -> dict:
        """
        Generate LLM-based ticket analysis with RAG context.

        Args:
            ticket: Ticket to analyze
            context: Retrieved context from policies

        Returns:
            Analysis with recommendations
        """
        system_prompt = """You are an expert IT support ticket analyst.
Your job is to analyze tickets and provide recommendations based on company policies.

When analyzing a ticket, consider:
1. Priority level based on SLA policies
2. Appropriate team/person for assignment
3. Category classification
4. Any policy violations or compliance issues

Provide your response in JSON format with the following structure:
{
    "recommendations": [
        {
            "type": "priority" | "category" | "assignment" | "routing",
            "current_value": "...",
            "suggested_value": "...",
            "reason": "...",
            "confidence": 0.0-1.0
        }
    ],
    "analysis": "Overall analysis summary",
    "confidence": 0.0-1.0
}
"""

        user_prompt = f"""Analyze this ticket based on the provided policy context:

**Ticket Information:**
- Title: {ticket.title}
- Description: {ticket.description}
- Category: {ticket.category}
- Priority: {ticket.priority.value}
- Status: {ticket.status.value}
- Created by: {ticket.created_by}

**Relevant Policy Context:**
{context}

Provide detailed recommendations for improving this ticket's classification and routing.
"""

        try:
            response = await self.llm_client.generate_structured_completion(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_format={"type": "json_object"},
            )

            return response

        except Exception as e:
            logger.error("Failed to generate ticket analysis", error=str(e))
            # Return fallback response
            return {
                "recommendations": [],
                "analysis": "Failed to generate analysis.",
                "confidence": 0.0,
            }

    async def _generate_policy_answer(
        self,
        question: str,
        context: str,
    ) -> dict:
        """
        Generate answer to policy question with RAG context.

        Args:
            question: Question to answer
            context: Retrieved context from policies

        Returns:
            Answer with confidence
        """
        system_prompt = """You are a helpful assistant that answers questions about company policies.
Use the provided context to answer questions accurately. If the context doesn't contain
enough information to answer the question, say so clearly.

Provide your response in JSON format:
{
    "answer": "Detailed answer to the question",
    "confidence": 0.0-1.0
}
"""

        user_prompt = f"""Context from policies:
{context}

Question: {question}

Answer the question based on the context provided.
"""

        try:
            response = await self.llm_client.generate_structured_completion(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_format={"type": "json_object"},
            )

            return response

        except Exception as e:
            logger.error("Failed to generate policy answer", error=str(e))
            # Return fallback response
            return {
                "answer": "Failed to generate answer.",
                "confidence": 0.0,
            }
