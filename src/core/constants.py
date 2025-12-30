"""
Application-wide constants.

Define enums, fixed values, and configuration constants.
"""

from enum import Enum


# Ticket Priority Levels
class Priority(str, Enum):
    """Ticket priority levels."""

    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


# Ticket Status
class TicketStatus(str, Enum):
    """Ticket status values."""

    OPEN = "Open"
    IN_PROGRESS = "In Progress"
    WAITING = "Waiting"
    RESOLVED = "Resolved"
    CLOSED = "Closed"


# Ticket Categories
class TicketCategory(str, Enum):
    """Common ticket categories."""

    IT = "IT"
    HR = "HR"
    FINANCE = "Finance"
    SECURITY = "Security"
    OPERATIONS = "Operations"
    GENERAL = "General"


# Recommendation Types
class RecommendationType(str, Enum):
    """Types of recommendations the system can make."""

    PRIORITY = "priority"
    CATEGORY = "category"
    SLA = "sla"
    ROUTING = "routing"


# Confidence Levels
class ConfidenceLevel(str, Enum):
    """Confidence level classifications."""

    VERY_HIGH = "very_high"  # 0.90+
    HIGH = "high"  # 0.75-0.89
    MEDIUM = "medium"  # 0.60-0.74
    LOW = "low"  # 0.40-0.59
    VERY_LOW = "very_low"  # <0.40


# Feedback Actions
class FeedbackAction(str, Enum):
    """User feedback actions on recommendations."""

    ACCEPTED = "accepted"
    MODIFIED = "modified"
    REJECTED = "rejected"
    IGNORED = "ignored"


# Rule Evaluation Results
class RuleResult(str, Enum):
    """Business rule evaluation results."""

    APPLIED = "applied"
    NOT_APPLICABLE = "not_applicable"
    CONDITIONAL = "conditional"
    ERROR = "error"


# Audit Event Types
class AuditEventType(str, Enum):
    """Audit event types."""

    TICKET_CREATED = "ticket_created"
    TICKET_UPDATED = "ticket_updated"
    TICKET_PROCESSED = "ticket_processed"
    RULE_EVALUATED = "rule_evaluated"
    AI_RECOMMENDATION = "ai_recommendation"
    RECOMMENDATION_APPLIED = "recommendation_applied"
    RECOMMENDATION_REJECTED = "recommendation_rejected"
    NOTION_SYNC = "notion_sync"
    DOCUMENT_INDEXED = "document_indexed"
    USER_ACTION = "user_action"
    SYSTEM_ERROR = "system_error"


# Audit Severity
class AuditSeverity(str, Enum):
    """Audit event severity levels."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


# Decision Layer Sources
class DecisionLayerSource(str, Enum):
    """Source layer that generated the recommendation."""

    BUSINESS_RULE = "business_rule"
    RAG_CONTEXT = "rag_context"
    LLM_INFERENCE = "llm_inference"
    HYBRID = "hybrid"


# Error Codes
class ErrorCode(str, Enum):
    """System error codes."""

    # RAG Errors
    RAG_NO_RESULTS = "RAG_NO_RESULTS"
    RAG_RETRIEVAL_ERROR = "RAG_RETRIEVAL_ERROR"
    POLICY_CONFLICT = "POLICY_CONFLICT"

    # LLM Errors
    LLM_API_ERROR = "LLM_API_ERROR"
    LLM_TIMEOUT = "LLM_TIMEOUT"
    LLM_RATE_LIMIT = "LLM_RATE_LIMIT"
    LLM_LOW_CONFIDENCE = "LLM_LOW_CONFIDENCE"
    LLM_NO_CONSENSUS = "LLM_NO_CONSENSUS"

    # Database Errors
    DATABASE_CONNECTION_ERROR = "DATABASE_CONNECTION_ERROR"
    DATABASE_QUERY_ERROR = "DATABASE_QUERY_ERROR"
    VECTOR_STORE_ERROR = "VECTOR_STORE_ERROR"

    # Business Logic Errors
    INVALID_TICKET_DATA = "INVALID_TICKET_DATA"
    RULE_EVALUATION_ERROR = "RULE_EVALUATION_ERROR"
    VALIDATION_ERROR = "VALIDATION_ERROR"

    # Integration Errors
    NOTION_API_ERROR = "NOTION_API_ERROR"
    NOTION_SYNC_ERROR = "NOTION_SYNC_ERROR"

    # General Errors
    INTERNAL_ERROR = "INTERNAL_ERROR"
    CONFIGURATION_ERROR = "CONFIGURATION_ERROR"


# System Flags
class SystemFlag(str, Enum):
    """Flags that indicate special conditions."""

    NEEDS_HUMAN_REVIEW = "NEEDS_HUMAN_REVIEW"
    WEAK_POLICY_SUPPORT = "WEAK_POLICY_SUPPORT"
    CONFLICTING_SIGNALS = "CONFLICTING_SIGNALS"
    NO_POLICY_MATCH = "NO_POLICY_MATCH"
    RULES_ONLY = "RULES_ONLY"
    FALLBACK_MODE = "FALLBACK_MODE"
    CACHE_HIT = "CACHE_HIT"
    PARTIAL_RESULT = "PARTIAL_RESULT"


# SLA Time Limits (in hours)
SLA_CRITICAL_ENTERPRISE = 1
SLA_CRITICAL_PREMIUM = 2
SLA_CRITICAL_STANDARD = 4
SLA_HIGH_ENTERPRISE = 4
SLA_HIGH_PREMIUM = 8
SLA_HIGH_STANDARD = 24
SLA_MEDIUM = 24
SLA_LOW = 72

# Customer Tiers
class CustomerTier(str, Enum):
    """Customer service tier levels."""

    ENTERPRISE = "Enterprise"
    PREMIUM = "Premium"
    STANDARD = "Standard"


# Team Assignments
class Team(str, Enum):
    """Team routing options."""

    IT_INFRASTRUCTURE = "IT_Infrastructure"
    IT_LEADERSHIP = "IT_Leadership"
    SECURITY_OPERATIONS = "Security_Operations"
    CISO_OFFICE = "CISO_Office"
    HR_OPERATIONS = "HR_Operations"
    HR_MANAGEMENT = "HR_Management"
    FINANCE_TEAM = "Finance_Team"
    CFO_OFFICE = "CFO_Office"
    SUPPORT_TEAM = "Support_Team"
    OPERATIONS = "Operations"


# Default Values
DEFAULT_CHUNK_SIZE = 512
DEFAULT_CHUNK_OVERLAP = 128
DEFAULT_TOP_K = 5
DEFAULT_TEMPERATURE = 0.3
DEFAULT_MAX_TOKENS = 2000

# Limits
MAX_TICKET_TITLE_LENGTH = 500
MAX_TICKET_DESCRIPTION_LENGTH = 10000
MAX_RECOMMENDATION_REASON_LENGTH = 2000
MAX_POLICY_CHUNKS_PER_REQUEST = 10
MAX_RETRY_ATTEMPTS = 3
MAX_CONCURRENT_REQUESTS = 10

# Cache Keys
CACHE_KEY_PREFIX_POLICY = "policy:"
CACHE_KEY_PREFIX_EMBEDDING = "embedding:"
CACHE_KEY_PREFIX_RECOMMENDATION = "recommendation:"
CACHE_KEY_PREFIX_TICKET = "ticket:"
