"""
Base rule architecture for business rules engine.

Defines interfaces and base classes for deterministic rule evaluation.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from src.core.constants import RuleResult
from src.core.logging_config import get_logger
from src.domain.entities.ticket import Ticket

logger = get_logger(__name__)


@dataclass
class EvaluationContext:
    """
    Context for rule evaluation.

    Contains all information needed for rules to make decisions.
    """

    # Core entities
    ticket: Ticket

    # Analysis inputs
    semantic_signals: Optional[Dict[str, Any]] = None
    policy_context: Optional[Dict[str, Any]] = None

    # Rule outputs
    suggested_changes: Dict[str, Any] = field(default_factory=dict)
    audit_trail: List[str] = field(default_factory=list)

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)

    def add_suggestion(self, key: str, value: Any, reason: str) -> None:
        """
        Add a suggested change.

        Args:
            key: Field to change
            value: Suggested value
            reason: Reason for suggestion
        """
        self.suggested_changes[key] = value
        self.audit_trail.append(f"Suggested {key} = {value}: {reason}")

    def add_audit_entry(self, entry: str) -> None:
        """
        Add an audit trail entry.

        Args:
            entry: Audit message
        """
        self.audit_trail.append(entry)


@dataclass
class RuleEvaluationResult:
    """
    Result of a rule evaluation.

    Contains the outcome and all supporting information.
    """

    rule_name: str
    status: RuleResult
    suggested_changes: Dict[str, Any]
    reason: str
    confidence: float  # 1.0 for APPLIED, 0.0 for NOT_APPLICABLE
    audit_trail: List[str]
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "rule_name": self.rule_name,
            "status": self.status.value,
            "suggested_changes": self.suggested_changes,
            "reason": self.reason,
            "confidence": self.confidence,
            "audit_trail": self.audit_trail,
            "metadata": self.metadata,
        }


class Rule(ABC):
    """
    Abstract base class for business rules.

    All business rules must inherit from this class and implement evaluate().
    """

    def __init__(self, name: str, description: str, priority: int = 100):
        """
        Initialize rule.

        Args:
            name: Rule name
            description: Rule description
            priority: Rule priority (lower = higher priority)
        """
        self.name = name
        self.description = description
        self.priority = priority

    @abstractmethod
    async def evaluate(self, context: EvaluationContext) -> RuleEvaluationResult:
        """
        Evaluate the rule against the context.

        Args:
            context: Evaluation context with ticket and analysis data

        Returns:
            RuleEvaluationResult with status and suggested changes

        Note:
            This method must be deterministic - same input always produces same output.
        """
        pass

    def _create_result(
        self,
        status: RuleResult,
        context: EvaluationContext,
        reason: str = "",
        metadata: Dict[str, Any] = None,
    ) -> RuleEvaluationResult:
        """
        Create a rule evaluation result.

        Args:
            status: Rule status (APPLIED, NOT_APPLICABLE, etc.)
            context: Evaluation context
            reason: Reason for the result
            metadata: Additional metadata

        Returns:
            RuleEvaluationResult
        """
        confidence = 1.0 if status == RuleResult.APPLIED else 0.0

        return RuleEvaluationResult(
            rule_name=self.name,
            status=status,
            suggested_changes=context.suggested_changes.copy(),
            reason=reason or self.description,
            confidence=confidence,
            audit_trail=context.audit_trail.copy(),
            metadata=metadata or {},
        )

    def __repr__(self) -> str:
        return f"<Rule: {self.name} (priority={self.priority})>"

    def __lt__(self, other: "Rule") -> bool:
        """Compare rules by priority for sorting."""
        return self.priority < other.priority


class ConditionalRule(Rule):
    """
    Base class for rules with simple condition checking.

    Provides helper methods for common condition patterns.
    """

    def _check_keywords(
        self,
        text: str,
        keywords: List[str],
        case_sensitive: bool = False,
    ) -> List[str]:
        """
        Check for keyword presence in text.

        Args:
            text: Text to search
            keywords: Keywords to look for
            case_sensitive: Whether to use case-sensitive matching

        Returns:
            List of matched keywords
        """
        if not case_sensitive:
            text = text.lower()
            keywords = [k.lower() for k in keywords]

        matched = [kw for kw in keywords if kw in text]
        return matched

    def _check_category_match(
        self,
        ticket_category: str,
        target_categories: List[str],
    ) -> bool:
        """
        Check if ticket category matches target categories.

        Args:
            ticket_category: Ticket's category
            target_categories: List of categories to match

        Returns:
            True if match found
        """
        return ticket_category.lower() in [c.lower() for c in target_categories]

    def _extract_semantic_signal(
        self,
        context: EvaluationContext,
        signal_key: str,
        default: Any = None,
    ) -> Any:
        """
        Extract a semantic signal from context.

        Args:
            context: Evaluation context
            signal_key: Key to extract
            default: Default value if not found

        Returns:
            Signal value or default
        """
        if context.semantic_signals:
            return context.semantic_signals.get(signal_key, default)
        return default

    def _extract_policy_match(
        self,
        context: EvaluationContext,
        policy_key: str,
        default: Any = None,
    ) -> Any:
        """
        Extract a policy match from context.

        Args:
            context: Evaluation context
            policy_key: Key to extract
            default: Default value if not found

        Returns:
            Policy value or default
        """
        if context.policy_context:
            return context.policy_context.get(policy_key, default)
        return default
