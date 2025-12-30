"""
Custom exception definitions.

Define all custom exceptions used throughout the application.
"""

from typing import Any, Optional


class BaseAppException(Exception):
    """Base exception for all application exceptions."""

    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
    ):
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)


# === Configuration Exceptions ===


class ConfigurationError(BaseAppException):
    """Raised when there's a configuration issue."""

    pass


class InvalidEnvironmentError(ConfigurationError):
    """Raised when environment variables are invalid or missing."""

    pass


# === Database Exceptions ===


class DatabaseError(BaseAppException):
    """Base exception for database-related errors."""

    pass


class DatabaseConnectionError(DatabaseError):
    """Raised when database connection fails."""

    pass


class DatabaseQueryError(DatabaseError):
    """Raised when a database query fails."""

    pass


class RecordNotFoundError(DatabaseError):
    """Raised when a requested record is not found."""

    pass


class RecordAlreadyExistsError(DatabaseError):
    """Raised when attempting to create a duplicate record."""

    pass


# === Vector Store Exceptions ===


class VectorStoreError(BaseAppException):
    """Base exception for vector store operations."""

    pass


class VectorStoreConnectionError(VectorStoreError):
    """Raised when vector store connection fails."""

    pass


class EmbeddingGenerationError(VectorStoreError):
    """Raised when embedding generation fails."""

    pass


class VectorSearchError(VectorStoreError):
    """Raised when vector search fails."""

    pass


# === RAG Exceptions ===


class RAGError(BaseAppException):
    """Base exception for RAG pipeline errors."""

    pass


class PolicyRetrievalError(RAGError):
    """Raised when policy retrieval fails."""

    pass


class NoRelevantPoliciesError(RAGError):
    """Raised when no relevant policies are found."""

    pass


class PolicyConflictError(RAGError):
    """Raised when policies have conflicting recommendations."""

    pass


class DocumentChunkingError(RAGError):
    """Raised when document chunking fails."""

    pass


# === LLM Exceptions ===


class LLMError(BaseAppException):
    """Base exception for LLM-related errors."""

    pass


class LLMAPIError(LLMError):
    """Raised when LLM API call fails."""

    pass


class LLMTimeoutError(LLMError):
    """Raised when LLM API call times out."""

    pass


class LLMRateLimitError(LLMError):
    """Raised when LLM API rate limit is hit."""

    pass


class LLMLowConfidenceError(LLMError):
    """Raised when LLM returns low confidence results."""

    pass


class LLMNoConsensusError(LLMError):
    """Raised when LLM multi-sampling produces no consensus."""

    pass


# === Business Rules Exceptions ===


class BusinessRuleError(BaseAppException):
    """Base exception for business rule errors."""

    pass


class RuleEvaluationError(BusinessRuleError):
    """Raised when rule evaluation fails."""

    pass


class RuleNotFoundError(BusinessRuleError):
    """Raised when a referenced rule is not found."""

    pass


class InvalidRuleConfigurationError(BusinessRuleError):
    """Raised when rule configuration is invalid."""

    pass


# === Validation Exceptions ===


class ValidationError(BaseAppException):
    """Base exception for validation errors."""

    pass


class InvalidTicketDataError(ValidationError):
    """Raised when ticket data is invalid."""

    pass


class InvalidPriorityError(ValidationError):
    """Raised when priority value is invalid."""

    pass


class InvalidCategoryError(ValidationError):
    """Raised when category value is invalid."""

    pass


class InvalidConfidenceScoreError(ValidationError):
    """Raised when confidence score is invalid."""

    pass


# === Integration Exceptions ===


class IntegrationError(BaseAppException):
    """Base exception for integration errors."""

    pass


class NotionAPIError(IntegrationError):
    """Raised when Notion API call fails."""

    pass


class NotionSyncError(IntegrationError):
    """Raised when Notion sync operation fails."""

    pass


class NotionWebhookError(IntegrationError):
    """Raised when Notion webhook processing fails."""

    pass


# === Recommendation Exceptions ===


class RecommendationError(BaseAppException):
    """Base exception for recommendation errors."""

    pass


class RecommendationGenerationError(RecommendationError):
    """Raised when recommendation generation fails."""

    pass


class UnauthorizedRecommendationApplicationError(RecommendationError):
    """Raised when non-human user attempts to apply recommendation."""

    pass


class RecommendationNotFoundError(RecommendationError):
    """Raised when a recommendation is not found."""

    pass


# === Audit Exceptions ===


class AuditError(BaseAppException):
    """Base exception for audit logging errors."""

    pass


class AuditLogWriteError(AuditError):
    """Raised when writing to audit log fails."""

    pass


# === Cache Exceptions ===


class CacheError(BaseAppException):
    """Base exception for cache-related errors."""

    pass


class CacheConnectionError(CacheError):
    """Raised when cache connection fails."""

    pass


class CacheOperationError(CacheError):
    """Raised when cache operation fails."""

    pass


# === Authentication & Authorization Exceptions ===


class AuthenticationError(BaseAppException):
    """Raised when authentication fails."""

    pass


class AuthorizationError(BaseAppException):
    """Raised when user lacks required permissions."""

    pass


class InvalidTokenError(AuthenticationError):
    """Raised when authentication token is invalid."""

    pass


class TokenExpiredError(AuthenticationError):
    """Raised when authentication token has expired."""

    pass
