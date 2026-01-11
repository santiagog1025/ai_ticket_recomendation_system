"""
Integration tests for PgVectorStore.

Tests the full database integration for vector similarity search.
"""

import pytest
from typing import List

from src.domain.entities.document import DocumentChunk
from src.infrastructure.vector_store import PgVectorStore
from src.infrastructure.database.connection import get_db_session


@pytest.mark.asyncio
class TestPgVectorStore:
    """Integration tests for PostgreSQL pgvector store."""

    @pytest.fixture
    async def vector_store(self):
        """Create vector store instance with test database session."""
        async for session in get_db_session():
            store = PgVectorStore(session)
            yield store
            await session.rollback()  # Clean up after each test

    @pytest.fixture
    def sample_chunk(self):
        """Create a sample document chunk."""
        return DocumentChunk(
            content="This is a sample policy document about security protocols.",
            chunk_id="chunk_001",
            document_id="doc_001",
            chunk_index=0,
            metadata={"section": "Security", "page": 1},
        )

    @pytest.fixture
    def sample_embedding(self) -> List[float]:
        """Create a sample embedding vector (1536 dimensions)."""
        # Simple mock embedding - in real usage, this would come from OpenAI
        return [0.1] * 1536

    async def test_add_embedding(self, vector_store, sample_chunk, sample_embedding):
        """Test adding a document chunk with embedding."""
        embedding_id = await vector_store.add_embedding(sample_chunk, sample_embedding)

        assert embedding_id is not None
        assert isinstance(embedding_id, str)

    async def test_add_embeddings_batch(self, vector_store, sample_embedding):
        """Test adding multiple embeddings in batch."""
        chunks = [
            DocumentChunk(
                content=f"Sample content {i}",
                chunk_id=f"chunk_{i}",
                document_id="doc_001",
                chunk_index=i,
                metadata={},
            )
            for i in range(3)
        ]
        embeddings = [sample_embedding] * 3

        ids = await vector_store.add_embeddings_batch(chunks, embeddings)

        assert len(ids) == 3
        assert all(isinstance(id, str) for id in ids)

    async def test_similarity_search(self, vector_store, sample_chunk, sample_embedding):
        """Test similarity search."""
        # Add a chunk
        await vector_store.add_embedding(sample_chunk, sample_embedding)

        # Search for similar chunks
        results = await vector_store.similarity_search(sample_embedding, k=5)

        assert len(results) > 0
        assert all(isinstance(result, tuple) for result in results)
        assert all(isinstance(result[0], DocumentChunk) for result in results)
        assert all(isinstance(result[1], float) for result in results)

    async def test_similarity_search_with_filter(self, vector_store, sample_chunk, sample_embedding):
        """Test similarity search with document ID filter."""
        await vector_store.add_embedding(sample_chunk, sample_embedding)

        # Search with document filter
        results = await vector_store.similarity_search(
            sample_embedding,
            k=5,
            document_id="doc_001"
        )

        assert all(result[0].document_id == "doc_001" for result in results)

    async def test_get_by_chunk_id(self, vector_store, sample_chunk, sample_embedding):
        """Test retrieving a chunk by its ID."""
        await vector_store.add_embedding(sample_chunk, sample_embedding)

        retrieved_chunk = await vector_store.get_by_chunk_id(sample_chunk.chunk_id)

        assert retrieved_chunk is not None
        assert retrieved_chunk.chunk_id == sample_chunk.chunk_id
        assert retrieved_chunk.content == sample_chunk.content

    async def test_delete_by_chunk_id(self, vector_store, sample_chunk, sample_embedding):
        """Test deleting an embedding by chunk ID."""
        await vector_store.add_embedding(sample_chunk, sample_embedding)

        deleted = await vector_store.delete_by_chunk_id(sample_chunk.chunk_id)

        assert deleted is True

        # Verify deletion
        chunk = await vector_store.get_by_chunk_id(sample_chunk.chunk_id)
        assert chunk is None

    async def test_delete_by_document_id(self, vector_store, sample_embedding):
        """Test deleting all embeddings for a document."""
        # Add multiple chunks for the same document
        chunks = [
            DocumentChunk(
                content=f"Content {i}",
                chunk_id=f"chunk_{i}",
                document_id="doc_001",
                chunk_index=i,
                metadata={},
            )
            for i in range(3)
        ]

        for chunk in chunks:
            await vector_store.add_embedding(chunk, sample_embedding)

        # Delete all chunks for document
        deleted_count = await vector_store.delete_by_document_id("doc_001")

        assert deleted_count == 3

    async def test_count_by_document_id(self, vector_store, sample_embedding):
        """Test counting embeddings for a document."""
        chunks = [
            DocumentChunk(
                content=f"Content {i}",
                chunk_id=f"chunk_{i}",
                document_id="doc_001",
                chunk_index=i,
                metadata={},
            )
            for i in range(5)
        ]

        for chunk in chunks:
            await vector_store.add_embedding(chunk, sample_embedding)

        count = await vector_store.count_by_document_id("doc_001")

        assert count == 5

    async def test_embedding_dimension_validation(self, vector_store, sample_chunk):
        """Test that embeddings with wrong dimensions are rejected."""
        wrong_dimension_embedding = [0.1] * 512  # Wrong dimension

        with pytest.raises(Exception):  # Should raise VectorStoreError
            await vector_store.add_embedding(sample_chunk, wrong_dimension_embedding)
