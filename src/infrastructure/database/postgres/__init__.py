"""
PostgreSQL database infrastructure.

Exports all PostgreSQL repository implementations and models.
"""

from src.infrastructure.database.postgres.audit_repository_impl import (
    PostgresAuditRepository,
)
from src.infrastructure.database.postgres.document_repository_impl import (
    PostgresDocumentRepository,
)
from src.infrastructure.database.postgres.models import (
    AuditEventModel,
    Base,
    DocumentModel,
    RecommendationModel,
    TicketModel,
    VectorEmbeddingModel,
)
from src.infrastructure.database.postgres.recommendation_repository_impl import (
    PostgresRecommendationRepository,
)
from src.infrastructure.database.postgres.ticket_repository_impl import (
    PostgresTicketRepository,
)

__all__ = [
    # Models
    "Base",
    "TicketModel",
    "RecommendationModel",
    "DocumentModel",
    "VectorEmbeddingModel",
    "AuditEventModel",
    # Repository implementations
    "PostgresTicketRepository",
    "PostgresRecommendationRepository",
    "PostgresDocumentRepository",
    "PostgresAuditRepository",
]
