"""Initial database schema

Revision ID: 001
Revises:
Create Date: 2024-01-01 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade database schema."""

    # Create tickets table
    op.create_table(
        'tickets',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('title', sa.String(500), nullable=False),
        sa.Column('description', sa.Text, nullable=False),
        sa.Column('category', sa.String(100), nullable=False, index=True),
        sa.Column('priority', sa.String(20), nullable=False, index=True),
        sa.Column('status', sa.String(20), nullable=False, index=True),
        sa.Column('created_by', sa.String(255), nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False, index=True),
        sa.Column('updated_at', sa.DateTime, nullable=False),
        sa.Column('sla_response_time_hours', sa.Integer, nullable=True),
        sa.Column('assigned_team', sa.String(255), nullable=True, index=True),
        sa.Column('assigned_to', sa.String(255), nullable=True, index=True),
        sa.Column('resolved_at', sa.DateTime, nullable=True),
        sa.Column('closed_at', sa.DateTime, nullable=True),
        sa.Column('notion_page_id', sa.String(255), nullable=True, unique=True, index=True),
        sa.Column('metadata', postgresql.JSON, nullable=False, server_default='{}'),
        sa.Column('tags', postgresql.JSON, nullable=False, server_default='[]'),
    )

    # Create recommendations table
    op.create_table(
        'recommendations',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('ticket_id', sa.String(36), sa.ForeignKey('tickets.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('type', sa.String(50), nullable=False, index=True),
        sa.Column('current_value', sa.String(500), nullable=False),
        sa.Column('suggested_value', sa.String(500), nullable=False),
        sa.Column('reason', sa.Text, nullable=False),
        sa.Column('confidence_final', sa.Float, nullable=False, index=True),
        sa.Column('confidence_rule', sa.Float, nullable=False),
        sa.Column('confidence_policy_match', sa.Float, nullable=True),
        sa.Column('confidence_llm', sa.Float, nullable=True),
        sa.Column('confidence_level', sa.String(20), nullable=False, index=True),
        sa.Column('confidence_calculation_method', sa.String(50), nullable=False),
        sa.Column('confidence_flags', postgresql.JSON, nullable=False, server_default='[]'),
        sa.Column('source_layer', sa.String(50), nullable=False, index=True),
        sa.Column('created_at', sa.DateTime, nullable=False, index=True),
        sa.Column('policy_reference', sa.String(255), nullable=True),
        sa.Column('policy_section', sa.String(255), nullable=True),
        sa.Column('policy_excerpt', sa.Text, nullable=True),
        sa.Column('precedence_applied', sa.String(50), nullable=True),
        sa.Column('flags', postgresql.JSON, nullable=False, server_default='[]'),
        sa.Column('applied', sa.Boolean, nullable=False, server_default='false', index=True),
        sa.Column('applied_by', sa.String(255), nullable=True),
        sa.Column('applied_at', sa.DateTime, nullable=True),
        sa.Column('rejected', sa.Boolean, nullable=False, server_default='false', index=True),
        sa.Column('rejected_by', sa.String(255), nullable=True),
        sa.Column('rejected_at', sa.DateTime, nullable=True),
        sa.Column('rejection_reason', sa.Text, nullable=True),
        sa.Column('rule_results', postgresql.JSON, nullable=True),
        sa.Column('policy_matches', postgresql.JSON, nullable=True),
        sa.Column('llm_analysis', postgresql.JSON, nullable=True),
    )

    # Create documents table
    op.create_table(
        'documents',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('title', sa.String(500), nullable=False, index=True),
        sa.Column('content', sa.Text, nullable=False),
        sa.Column('category', sa.String(100), nullable=False, index=True),
        sa.Column('version', sa.String(20), nullable=False),
        sa.Column('created_at', sa.DateTime, nullable=False, index=True),
        sa.Column('updated_at', sa.DateTime, nullable=False),
        sa.Column('effective_date', sa.DateTime, nullable=True),
        sa.Column('expiry_date', sa.DateTime, nullable=True),
        sa.Column('author', sa.String(255), nullable=True),
        sa.Column('approved_by', sa.String(255), nullable=True),
        sa.Column('notion_page_id', sa.String(255), nullable=True, unique=True, index=True),
        sa.Column('indexed', sa.Boolean, nullable=False, server_default='false', index=True),
        sa.Column('indexed_at', sa.DateTime, nullable=True),
        sa.Column('chunk_count', sa.Integer, nullable=False, server_default='0'),
        sa.Column('metadata', postgresql.JSON, nullable=False, server_default='{}'),
        sa.Column('tags', postgresql.JSON, nullable=False, server_default='[]'),
    )

    # Create vector_embeddings table
    # Note: pgvector extension must be installed first
    op.create_table(
        'vector_embeddings',
        sa.Column('id', sa.Integer, primary_key=True, autoincrement=True),
        sa.Column('chunk_id', sa.String(255), nullable=False, unique=True, index=True),
        sa.Column('document_id', sa.String(36), nullable=False, index=True),
        sa.Column('content', sa.Text, nullable=False),
        # Vector column will be added in a separate migration after pgvector extension is enabled
        # sa.Column('embedding', Vector(1536), nullable=False),
        sa.Column('metadata', postgresql.JSON, nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime, nullable=False, index=True),
        sa.Column('updated_at', sa.DateTime, nullable=False),
    )

    # Create audit_events table
    op.create_table(
        'audit_events',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('event_type', sa.String(50), nullable=False, index=True),
        sa.Column('timestamp', sa.DateTime, nullable=False, index=True),
        sa.Column('resource_id', sa.String(255), nullable=False, index=True),
        sa.Column('resource_type', sa.String(100), nullable=False, index=True),
        sa.Column('action', sa.String(255), nullable=False, index=True),
        sa.Column('status', sa.String(20), nullable=False, index=True),
        sa.Column('severity', sa.String(20), nullable=False, index=True),
        sa.Column('user_id', sa.String(255), nullable=True, index=True),
        sa.Column('changes', postgresql.JSON, nullable=False, server_default='{}'),
        sa.Column('context', postgresql.JSON, nullable=False, server_default='{}'),
        sa.Column('error_message', sa.Text, nullable=True),
        sa.Column('trace_id', sa.String(255), nullable=True, index=True),
        sa.Column('parent_event_id', sa.String(36), nullable=True, index=True),
        sa.Column('metadata', postgresql.JSON, nullable=False, server_default='{}'),
    )

    # Create indexes for better query performance
    op.create_index('ix_tickets_created_status', 'tickets', ['created_at', 'status'])
    op.create_index('ix_tickets_category_priority', 'tickets', ['category', 'priority'])
    op.create_index('ix_recommendations_ticket_confidence', 'recommendations', ['ticket_id', 'confidence_final'])
    op.create_index('ix_recommendations_applied_rejected', 'recommendations', ['applied', 'rejected'])
    op.create_index('ix_audit_timestamp_severity', 'audit_events', ['timestamp', 'severity'])
    op.create_index('ix_audit_resource_timestamp', 'audit_events', ['resource_id', 'resource_type', 'timestamp'])


def downgrade() -> None:
    """Downgrade database schema."""

    # Drop indexes
    op.drop_index('ix_audit_resource_timestamp', 'audit_events')
    op.drop_index('ix_audit_timestamp_severity', 'audit_events')
    op.drop_index('ix_recommendations_applied_rejected', 'recommendations')
    op.drop_index('ix_recommendations_ticket_confidence', 'recommendations')
    op.drop_index('ix_tickets_category_priority', 'tickets')
    op.drop_index('ix_tickets_created_status', 'tickets')

    # Drop tables in reverse order
    op.drop_table('audit_events')
    op.drop_table('vector_embeddings')
    op.drop_table('documents')
    op.drop_table('recommendations')
    op.drop_table('tickets')
