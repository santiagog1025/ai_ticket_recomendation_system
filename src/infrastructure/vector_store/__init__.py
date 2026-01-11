"""
Vector store infrastructure.

Exports vector store implementations.
"""

from src.infrastructure.vector_store.pgvector_store import PgVectorStore

__all__ = [
    "PgVectorStore",
]
