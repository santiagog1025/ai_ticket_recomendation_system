"""
Recommendation domain entity.

Represents an AI-generated recommendation for a ticket.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from uuid import uuid4

from src.core.constants import (
    ConfidenceLevel,
    DecisionLayerSource,
    RecommendationType,
    SystemFlag,
)


@dataclass
class ConfidenceBreakdown:
    """Detailed breakdown of confidence calculation."""

    rule_confidence: float
    policy_match_strength: Optional[float]
    llm_consistency: Optional[float]
    final_confidence: float
    level: ConfidenceLevel
    calculation_method: str  # "rule_override", "weighted_average", "llm_only"
    flags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "rule_confidence": self.rule_confidence,
            "policy_match_strength": self.policy_match_strength,
            "llm_consistency": self.llm_consistency,
            "final_confidence": self.final_confidence,
            "level": self.level.value,
            "calculation_method": self.calculation_method,
            "flags": self.flags,
        }


@dataclass
class Recommendation:
    """
    Recommendation domain entity.

    Represents a system-generated recommendation for ticket improvement.
    """

    # Core fields
    ticket_id: str
    type: RecommendationType
    current_value: any
    suggested_value: any
    reason: str
    confidence: ConfidenceBreakdown
    source_layer: DecisionLayerSource

    # Auto-generated
    id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=datetime.utcnow)

    # Policy reference
    policy_reference: Optional[str] = None
    policy_section: Optional[str] = None
    policy_excerpt: Optional[str] = None

    # Decision metadata
    precedence_applied: Optional[str] = None  # "rule_override", "policy_match", "ai_only"
    flags: list[SystemFlag] = field(default_factory=list)

    # Application tracking
    applied: bool = False
    applied_by: Optional[str] = None
    applied_at: Optional[datetime] = None

    # Rejection tracking
    rejected: bool = False
    rejected_by: Optional[str] = None
    rejected_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None

    # Context
    rule_results: Optional[dict] = None
    policy_matches: Optional[list] = None
    llm_analysis: Optional[dict] = None

    def __post_init__(self):
        """Validate recommendation after initialization."""
        self._validate()

    def _validate(self):
        """Validate recommendation fields."""
        if not self.reason or len(self.reason.strip()) == 0:
            raise ValueError("Recommendation reason cannot be empty")

        if len(self.reason) > 2000:
            raise ValueError("Recommendation reason cannot exceed 2000 characters")

        if self.confidence.final_confidence < 0 or self.confidence.final_confidence > 1:
            raise ValueError("Confidence score must be between 0 and 1")

    def apply(self, applied_by: str) -> None:
        """
        Mark recommendation as applied.

        Args:
            applied_by: User ID who applied the recommendation
        """
        if self.rejected:
            raise ValueError("Cannot apply a rejected recommendation")

        if self.applied:
            raise ValueError("Recommendation has already been applied")

        self.applied = True
        self.applied_by = applied_by
        self.applied_at = datetime.utcnow()

    def reject(self, rejected_by: str, reason: Optional[str] = None) -> None:
        """
        Mark recommendation as rejected.

        Args:
            rejected_by: User ID who rejected the recommendation
            reason: Optional reason for rejection
        """
        if self.applied:
            raise ValueError("Cannot reject an applied recommendation")

        if self.rejected:
            raise ValueError("Recommendation has already been rejected")

        self.rejected = True
        self.rejected_by = rejected_by
        self.rejected_at = datetime.utcnow()
        self.rejection_reason = reason

    def needs_human_review(self) -> bool:
        """
        Check if recommendation requires human review.

        Returns:
            True if human review is needed
        """
        return SystemFlag.NEEDS_HUMAN_REVIEW in self.flags

    def has_policy_support(self) -> bool:
        """
        Check if recommendation is backed by policy.

        Returns:
            True if policy reference exists
        """
        return self.policy_reference is not None

    def is_high_confidence(self) -> bool:
        """
        Check if recommendation has high confidence.

        Returns:
            True if confidence is high or very high
        """
        return self.confidence.level in [
            ConfidenceLevel.HIGH,
            ConfidenceLevel.VERY_HIGH,
        ]

    def to_dict(self) -> dict:
        """Convert recommendation to dictionary representation."""
        return {
            "id": self.id,
            "ticket_id": self.ticket_id,
            "type": self.type.value,
            "current_value": str(self.current_value),
            "suggested_value": str(self.suggested_value),
            "reason": self.reason,
            "confidence": self.confidence.to_dict(),
            "source_layer": self.source_layer.value,
            "policy_reference": self.policy_reference,
            "policy_section": self.policy_section,
            "policy_excerpt": self.policy_excerpt,
            "precedence_applied": self.precedence_applied,
            "flags": [flag.value for flag in self.flags],
            "created_at": self.created_at.isoformat(),
            "applied": self.applied,
            "applied_by": self.applied_by,
            "applied_at": self.applied_at.isoformat() if self.applied_at else None,
            "rejected": self.rejected,
            "rejected_by": self.rejected_by,
            "rejected_at": self.rejected_at.isoformat() if self.rejected_at else None,
            "rejection_reason": self.rejection_reason,
        }
