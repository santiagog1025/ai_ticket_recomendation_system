"""Add pgvector extension and embedding column

Revision ID: 002
Revises: 001
Create Date: 2024-01-01 00:01:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

# revision identifiers, used by Alembic.
revision: str = '002'
down_revision: Union[str, None] = '001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade database schema."""

    # Enable pgvector extension
    op.execute('CREATE EXTENSION IF NOT EXISTS vector')

    # Add embedding column to vector_embeddings table
    # OpenAI text-embedding-3-small uses 1536 dimensions
    op.add_column(
        'vector_embeddings',
        sa.Column('embedding', Vector(1536), nullable=True)
    )

    # Create index for vector similarity search using HNSW (Hierarchical Navigable Small World)
    # This provides fast approximate nearest neighbor search
    op.execute(
        """
        CREATE INDEX ix_vector_embeddings_embedding_hnsw
        ON vector_embeddings
        USING hnsw (embedding vector_cosine_ops)
        WITH (m = 16, ef_construction = 64)
        """
    )

    # Also create an IVFFlat index for comparison (optional)
    # op.execute(
    #     """
    #     CREATE INDEX ix_vector_embeddings_embedding_ivfflat
    #     ON vector_embeddings
    #     USING ivfflat (embedding vector_cosine_ops)
    #     WITH (lists = 100)
    #     """
    # )


def downgrade() -> None:
    """Downgrade database schema."""

    # Drop indexes
    op.execute('DROP INDEX IF EXISTS ix_vector_embeddings_embedding_hnsw')
    # op.execute('DROP INDEX IF EXISTS ix_vector_embeddings_embedding_ivfflat')

    # Drop embedding column
    op.drop_column('vector_embeddings', 'embedding')

    # Drop pgvector extension
    op.execute('DROP EXTENSION IF EXISTS vector')
