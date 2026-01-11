"""
PostgreSQL pgvector implementation of vector store.

Provides vector similarity search using PostgreSQL with pgvector extension.
"""

from typing import List, Optional, Tuple

from pgvector.sqlalchemy import Vector
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import DatabaseError, VectorStoreError
from src.core.logging_config import get_logger
from src.domain.entities.document import DocumentChunk
from src.infrastructure.database.postgres.models import VectorEmbeddingModel

logger = get_logger(__name__)


class PgVectorStore:
    """
    PostgreSQL pgvector implementation of vector store.

    Uses pgvector extension for efficient vector similarity search.
    """

    def __init__(self, session: AsyncSession, embedding_dimension: int = 1536):
        """
        Initialize vector store.

        Args:
            session: SQLAlchemy async session
            embedding_dimension: Dimension of embedding vectors (default: 1536 for OpenAI)
        """
        self.session = session
        self.embedding_dimension = embedding_dimension

    async def add_embedding(
        self,
        chunk: DocumentChunk,
        embedding: List[float],
    ) -> str:
        """
        Add a document chunk with its embedding to the vector store.

        Args:
            chunk: Document chunk to store
            embedding: Vector embedding of the chunk

        Returns:
            ID of the stored embedding

        Raises:
            VectorStoreError: If storage fails
        """
        try:
            if len(embedding) != self.embedding_dimension:
                raise VectorStoreError(
                    f"Embedding dimension mismatch: expected {self.embedding_dimension}, "
                    f"got {len(embedding)}"
                )

            model = VectorEmbeddingModel(
                chunk_id=chunk.chunk_id,
                document_id=chunk.document_id,
                content=chunk.content,
                embedding=embedding,
                metadata=chunk.metadata,
            )

            self.session.add(model)
            await self.session.flush()
            await self.session.refresh(model)

            logger.debug("Embedding added", chunk_id=chunk.chunk_id, document_id=chunk.document_id)
            return str(model.id)

        except Exception as e:
            logger.error("Failed to add embedding", chunk_id=chunk.chunk_id, error=str(e))
            raise VectorStoreError(f"Failed to add embedding: {str(e)}") from e

    async def add_embeddings_batch(
        self,
        chunks: List[DocumentChunk],
        embeddings: List[List[float]],
    ) -> List[str]:
        """
        Add multiple document chunks with embeddings in batch.

        Args:
            chunks: List of document chunks
            embeddings: List of vector embeddings

        Returns:
            List of IDs of stored embeddings

        Raises:
            VectorStoreError: If storage fails
        """
        try:
            if len(chunks) != len(embeddings):
                raise VectorStoreError(
                    f"Chunks and embeddings count mismatch: {len(chunks)} vs {len(embeddings)}"
                )

            models = []
            for chunk, embedding in zip(chunks, embeddings):
                if len(embedding) != self.embedding_dimension:
                    raise VectorStoreError(
                        f"Embedding dimension mismatch for chunk {chunk.chunk_id}: "
                        f"expected {self.embedding_dimension}, got {len(embedding)}"
                    )

                model = VectorEmbeddingModel(
                    chunk_id=chunk.chunk_id,
                    document_id=chunk.document_id,
                    content=chunk.content,
                    embedding=embedding,
                    metadata=chunk.metadata,
                )
                models.append(model)

            self.session.add_all(models)
            await self.session.flush()

            ids = [str(model.id) for model in models]
            logger.info("Batch embeddings added", count=len(ids))
            return ids

        except Exception as e:
            logger.error("Failed to add batch embeddings", count=len(chunks), error=str(e))
            raise VectorStoreError(f"Failed to add batch embeddings: {str(e)}") from e

    async def similarity_search(
        self,
        query_embedding: List[float],
        k: int = 5,
        document_id: Optional[str] = None,
        metadata_filter: Optional[dict] = None,
    ) -> List[Tuple[DocumentChunk, float]]:
        """
        Search for similar document chunks using cosine similarity.

        Args:
            query_embedding: Query vector
            k: Number of results to return
            document_id: Optional filter by document ID
            metadata_filter: Optional metadata filters

        Returns:
            List of tuples (DocumentChunk, similarity_score)

        Raises:
            VectorStoreError: If search fails
        """
        try:
            if len(query_embedding) != self.embedding_dimension:
                raise VectorStoreError(
                    f"Query embedding dimension mismatch: expected {self.embedding_dimension}, "
                    f"got {len(query_embedding)}"
                )

            # Build query with cosine distance (1 - cosine similarity)
            # Lower distance = higher similarity
            stmt = select(
                VectorEmbeddingModel,
                VectorEmbeddingModel.embedding.cosine_distance(query_embedding).label('distance')
            )

            # Apply filters
            if document_id:
                stmt = stmt.where(VectorEmbeddingModel.document_id == document_id)

            # Order by similarity (ascending distance) and limit
            stmt = stmt.order_by(text('distance')).limit(k)

            result = await self.session.execute(stmt)
            rows = result.all()

            # Convert to DocumentChunk with similarity scores
            results = []
            for row in rows:
                model = row[0]
                distance = row[1]
                similarity = 1 - distance  # Convert distance to similarity

                chunk = DocumentChunk(
                    content=model.content,
                    chunk_id=model.chunk_id,
                    document_id=model.document_id,
                    chunk_index=model.metadata.get('chunk_index', 0),
                    metadata=model.metadata,
                )
                results.append((chunk, similarity))

            logger.debug(
                "Similarity search completed",
                results_count=len(results),
                k=k,
                document_id=document_id,
            )
            return results

        except Exception as e:
            logger.error("Similarity search failed", k=k, error=str(e))
            raise VectorStoreError(f"Similarity search failed: {str(e)}") from e

    async def delete_by_document_id(self, document_id: str) -> int:
        """
        Delete all embeddings for a document.

        Args:
            document_id: Document ID

        Returns:
            Number of embeddings deleted

        Raises:
            VectorStoreError: If deletion fails
        """
        try:
            from sqlalchemy import delete, func

            # Count embeddings to be deleted
            count_stmt = select(func.count(VectorEmbeddingModel.id)).where(
                VectorEmbeddingModel.document_id == document_id
            )
            count_result = await self.session.execute(count_stmt)
            count = count_result.scalar_one()

            # Delete embeddings
            delete_stmt = delete(VectorEmbeddingModel).where(
                VectorEmbeddingModel.document_id == document_id
            )
            await self.session.execute(delete_stmt)
            await self.session.flush()

            logger.info("Document embeddings deleted", document_id=document_id, count=count)
            return count

        except Exception as e:
            logger.error("Failed to delete document embeddings", document_id=document_id, error=str(e))
            raise VectorStoreError(f"Failed to delete embeddings: {str(e)}") from e

    async def delete_by_chunk_id(self, chunk_id: str) -> bool:
        """
        Delete a specific embedding by chunk ID.

        Args:
            chunk_id: Chunk ID

        Returns:
            True if deleted, False if not found

        Raises:
            VectorStoreError: If deletion fails
        """
        try:
            stmt = select(VectorEmbeddingModel).where(VectorEmbeddingModel.chunk_id == chunk_id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            if not model:
                return False

            await self.session.delete(model)
            await self.session.flush()

            logger.debug("Chunk embedding deleted", chunk_id=chunk_id)
            return True

        except Exception as e:
            logger.error("Failed to delete chunk embedding", chunk_id=chunk_id, error=str(e))
            raise VectorStoreError(f"Failed to delete embedding: {str(e)}") from e

    async def get_by_chunk_id(self, chunk_id: str) -> Optional[DocumentChunk]:
        """
        Get a document chunk by its ID.

        Args:
            chunk_id: Chunk ID

        Returns:
            DocumentChunk if found, None otherwise

        Raises:
            VectorStoreError: If retrieval fails
        """
        try:
            stmt = select(VectorEmbeddingModel).where(VectorEmbeddingModel.chunk_id == chunk_id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            if not model:
                return None

            chunk = DocumentChunk(
                content=model.content,
                chunk_id=model.chunk_id,
                document_id=model.document_id,
                chunk_index=model.metadata.get('chunk_index', 0),
                metadata=model.metadata,
            )
            return chunk

        except Exception as e:
            logger.error("Failed to get chunk", chunk_id=chunk_id, error=str(e))
            raise VectorStoreError(f"Failed to get chunk: {str(e)}") from e

    async def count_by_document_id(self, document_id: str) -> int:
        """
        Count embeddings for a document.

        Args:
            document_id: Document ID

        Returns:
            Number of embeddings

        Raises:
            VectorStoreError: If count fails
        """
        try:
            from sqlalchemy import func

            stmt = select(func.count(VectorEmbeddingModel.id)).where(
                VectorEmbeddingModel.document_id == document_id
            )
            result = await self.session.execute(stmt)
            count = result.scalar_one()

            return count

        except Exception as e:
            logger.error("Failed to count embeddings", document_id=document_id, error=str(e))
            raise VectorStoreError(f"Failed to count embeddings: {str(e)}") from e
