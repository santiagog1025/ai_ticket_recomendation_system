"""
SQLAlchemy ORM models.

Database models for PostgreSQL persistence.
"""

from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from src.infrastructure.database.connection import Base


class TicketModel(Base):
    """SQLAlchemy model for Ticket entity."""

    __tablename__ = "tickets"

    id = Column(String(36), primary_key=True)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String(100), nullable=False, index=True)
    priority = Column(String(20), nullable=False, index=True)
    status = Column(String(20), nullable=False, index=True)
    created_by = Column(String(255), nullable=False)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    sla_response_time_hours = Column(Integer, nullable=True)
    assigned_team = Column(String(100), nullable=True, index=True)
    assigned_to = Column(String(255), nullable=True, index=True)
    resolved_at = Column(DateTime, nullable=True)
    closed_at = Column(DateTime, nullable=True)

    notion_page_id = Column(String(255), nullable=True, unique=True, index=True)

    metadata = Column(JSON, nullable=False, default=dict)
    tags = Column(JSON, nullable=False, default=list)

    # Relationships
    recommendations = relationship(
        "RecommendationModel",
        back_populates="ticket",
        cascade="all, delete-orphan",
    )

    def __repr__(self):
        return f"<Ticket(id={self.id}, title={self.title}, status={self.status})>"


class RecommendationModel(Base):
    """SQLAlchemy model for Recommendation entity."""

    __tablename__ = "recommendations"

    id = Column(String(36), primary_key=True)
    ticket_id = Column(String(36), ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False, index=True)
    type = Column(String(50), nullable=False, index=True)
    current_value = Column(String(255), nullable=False)
    suggested_value = Column(String(255), nullable=False)
    reason = Column(Text, nullable=False)

    # Confidence breakdown
    confidence_final = Column(Float, nullable=False, index=True)
    confidence_rule = Column(Float, nullable=False)
    confidence_policy_match = Column(Float, nullable=True)
    confidence_llm = Column(Float, nullable=True)
    confidence_level = Column(String(20), nullable=False)
    confidence_calculation_method = Column(String(50), nullable=False)
    confidence_flags = Column(JSON, nullable=False, default=list)

    source_layer = Column(String(50), nullable=False, index=True)
    precedence_applied = Column(String(50), nullable=True)
    flags = Column(JSON, nullable=False, default=list)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)

    # Policy reference
    policy_reference = Column(String(500), nullable=True)
    policy_section = Column(String(255), nullable=True)
    policy_excerpt = Column(Text, nullable=True)

    # Application tracking
    applied = Column(Boolean, nullable=False, default=False, index=True)
    applied_by = Column(String(255), nullable=True)
    applied_at = Column(DateTime, nullable=True)

    # Rejection tracking
    rejected = Column(Boolean, nullable=False, default=False, index=True)
    rejected_by = Column(String(255), nullable=True)
    rejected_at = Column(DateTime, nullable=True)
    rejection_reason = Column(Text, nullable=True)

    # Context (stored as JSON)
    rule_results = Column(JSON, nullable=True)
    policy_matches = Column(JSON, nullable=True)
    llm_analysis = Column(JSON, nullable=True)

    # Relationships
    ticket = relationship("TicketModel", back_populates="recommendations")

    def __repr__(self):
        return f"<Recommendation(id={self.id}, ticket_id={self.ticket_id}, type={self.type})>"


class DocumentModel(Base):
    """SQLAlchemy model for PolicyDocument entity."""

    __tablename__ = "documents"

    id = Column(String(36), primary_key=True)
    title = Column(String(500), nullable=False, index=True)
    content = Column(Text, nullable=False)
    category = Column(String(100), nullable=False, index=True)
    version = Column(String(20), nullable=False, default="1.0")

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    effective_date = Column(DateTime, nullable=True, index=True)
    expiry_date = Column(DateTime, nullable=True, index=True)
    author = Column(String(255), nullable=True)
    approved_by = Column(String(255), nullable=True)

    notion_page_id = Column(String(255), nullable=True, unique=True, index=True)

    # Indexing metadata
    indexed = Column(Boolean, nullable=False, default=False, index=True)
    indexed_at = Column(DateTime, nullable=True)
    chunk_count = Column(Integer, nullable=False, default=0)

    metadata = Column(JSON, nullable=False, default=dict)
    tags = Column(JSON, nullable=False, default=list)

    def __repr__(self):
        return f"<Document(id={self.id}, title={self.title}, indexed={self.indexed})>"


class VectorEmbeddingModel(Base):
    """SQLAlchemy model for vector embeddings (pgvector)."""

    __tablename__ = "vector_embeddings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    chunk_id = Column(String(255), unique=True, nullable=False, index=True)
    document_id = Column(String(36), nullable=False, index=True)
    content = Column(Text, nullable=False)

    # Vector column will be added via Alembic migration
    # embedding = Column(Vector(1536), nullable=False)

    metadata = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<VectorEmbedding(id={self.id}, chunk_id={self.chunk_id})>"


class AuditEventModel(Base):
    """SQLAlchemy model for AuditEvent entity (PostgreSQL)."""

    __tablename__ = "audit_events"

    id = Column(String(36), primary_key=True)
    event_type = Column(String(50), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)

    # Resource identification
    resource_id = Column(String(255), nullable=False, index=True)
    resource_type = Column(String(100), nullable=False, index=True)

    # Action details
    action = Column(String(255), nullable=False, index=True)
    status = Column(String(20), nullable=False, index=True)
    severity = Column(String(20), nullable=False, index=True)

    # User context
    user_id = Column(String(255), nullable=True, index=True)

    # Event details
    changes = Column(JSON, nullable=False, default=dict)
    context = Column(JSON, nullable=False, default=dict)
    error_message = Column(Text, nullable=True)

    # Tracing
    trace_id = Column(String(255), nullable=True, index=True)
    parent_event_id = Column(String(36), nullable=True, index=True)

    # Metadata
    metadata = Column(JSON, nullable=False, default=dict)

    def __repr__(self):
        return f"<AuditEvent(id={self.id}, event_type={self.event_type}, resource_id={self.resource_id})>"
