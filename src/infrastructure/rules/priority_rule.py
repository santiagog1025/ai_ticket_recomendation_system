"""
Priority Assignment Rule.

Determines appropriate priority level based on ticket content and context.
"""

from typing import Dict, List

from src.core.constants import Priority, RuleResult
from src.core.logging_config import get_logger
from src.infrastructure.rules.base import ConditionalRule, EvaluationContext, RuleEvaluationResult

logger = get_logger(__name__)


class PriorityAssignmentRule(ConditionalRule):
    """
    Rule for assigning ticket priority based on keywords and patterns.

    Priority escalation criteria:
    - Critical: Production outages, security breaches, system-wide failures
    - High: Significant impact, multiple users affected, business-critical functions
    - Medium: Standard issues, single user impact
    - Low: Minor issues, feature requests, cosmetic problems
    """

    # Keyword patterns for each priority level
    CRITICAL_KEYWORDS = [
        "production down",
        "outage",
        "critical system",
        "data breach",
        "security incident",
        "system failure",
        "complete failure",
        "all users affected",
        "business stopped",
        "emergency",
    ]

    HIGH_KEYWORDS = [
        "urgent",
        "high priority",
        "multiple users",
        "critical function",
        "business impact",
        "escalate",
        "asap",
        "time sensitive",
        "deadline",
        "blocking",
    ]

    LOW_KEYWORDS = [
        "feature request",
        "enhancement",
        "cosmetic",
        "nice to have",
        "when possible",
        "low priority",
        "minor issue",
        "typo",
        "suggestion",
    ]

    def __init__(self):
        """Initialize Priority Assignment Rule."""
        super().__init__(
            name="PriorityAssignmentRule",
            description="Assigns priority based on ticket content analysis",
            priority=10,  # High priority rule - runs early
        )

    async def evaluate(self, context: EvaluationContext) -> RuleEvaluationResult:
        """
        Evaluate priority assignment rule.

        Args:
            context: Evaluation context

        Returns:
            RuleEvaluationResult with suggested priority
        """
        ticket = context.ticket
        current_priority = ticket.priority

        # Combine ticket text for analysis
        full_text = f"{ticket.title} {ticket.description}"

        # Check for critical keywords
        critical_matches = self._check_keywords(full_text, self.CRITICAL_KEYWORDS)
        if critical_matches:
            suggested_priority = Priority.CRITICAL
            reason = f"Critical keywords detected: {', '.join(critical_matches[:3])}"
            context.add_suggestion("priority", suggested_priority.value, reason)
            context.add_audit_entry(f"Matched critical keywords: {critical_matches}")

            return self._create_result(
                status=RuleResult.APPLIED,
                context=context,
                reason=reason,
                metadata={"matched_keywords": critical_matches},
            )

        # Check for high priority keywords
        high_matches = self._check_keywords(full_text, self.HIGH_KEYWORDS)
        if high_matches and current_priority in [Priority.LOW, Priority.MEDIUM]:
            suggested_priority = Priority.HIGH
            reason = f"High-priority keywords detected: {', '.join(high_matches[:3])}"
            context.add_suggestion("priority", suggested_priority.value, reason)
            context.add_audit_entry(f"Matched high-priority keywords: {high_matches}")

            return self._create_result(
                status=RuleResult.APPLIED,
                context=context,
                reason=reason,
                metadata={"matched_keywords": high_matches},
            )

        # Check for low priority keywords
        low_matches = self._check_keywords(full_text, self.LOW_KEYWORDS)
        if low_matches and current_priority == Priority.MEDIUM:
            suggested_priority = Priority.LOW
            reason = f"Low-priority indicators detected: {', '.join(low_matches[:3])}"
            context.add_suggestion("priority", suggested_priority.value, reason)
            context.add_audit_entry(f"Matched low-priority keywords: {low_matches}")

            return self._create_result(
                status=RuleResult.APPLIED,
                context=context,
                reason=reason,
                metadata={"matched_keywords": low_matches},
            )

        # Check semantic signals if available
        urgency_indicators = self._extract_semantic_signal(context, "urgency_indicators", [])
        customer_impact = self._extract_semantic_signal(context, "customer_impact", "")

        if urgency_indicators and customer_impact == "high":
            suggested_priority = Priority.HIGH
            reason = f"High customer impact with urgency indicators: {', '.join(urgency_indicators[:2])}"
            context.add_suggestion("priority", suggested_priority.value, reason)
            context.add_audit_entry(
                f"Semantic analysis suggests high priority: impact={customer_impact}, "
                f"indicators={urgency_indicators}"
            )

            return self._create_result(
                status=RuleResult.APPLIED,
                context=context,
                reason=reason,
                metadata={
                    "customer_impact": customer_impact,
                    "urgency_indicators": urgency_indicators,
                },
            )

        # No priority change needed
        context.add_audit_entry(f"Current priority '{current_priority.value}' is appropriate")

        return self._create_result(
            status=RuleResult.NOT_APPLICABLE,
            context=context,
            reason="No priority adjustment needed based on current analysis",
        )


class ProductionImpactRule(ConditionalRule):
    """
    Specialized rule for production impact escalation.

    Escalates to Critical if production environment is affected.
    """

    PRODUCTION_KEYWORDS = [
        "production",
        "prod",
        "live environment",
        "customer-facing",
        "public site",
    ]

    IMPACT_KEYWORDS = [
        "down",
        "unavailable",
        "not working",
        "broken",
        "failing",
        "error",
        "crash",
    ]

    def __init__(self):
        """Initialize Production Impact Rule."""
        super().__init__(
            name="ProductionImpactRule",
            description="Escalates priority for production environment issues",
            priority=5,  # Highest priority - runs first
        )

    async def evaluate(self, context: EvaluationContext) -> RuleEvaluationResult:
        """
        Evaluate production impact rule.

        Args:
            context: Evaluation context

        Returns:
            RuleEvaluationResult with suggested priority
        """
        ticket = context.ticket
        full_text = f"{ticket.title} {ticket.description}".lower()

        # Check for production keywords
        prod_matches = self._check_keywords(full_text, self.PRODUCTION_KEYWORDS)

        # Check for impact keywords
        impact_matches = self._check_keywords(full_text, self.IMPACT_KEYWORDS)

        # If both production and impact keywords present, escalate to Critical
        if prod_matches and impact_matches:
            reason = (
                f"Production environment affected with impact: "
                f"env={prod_matches[0]}, impact={impact_matches[0]}"
            )
            context.add_suggestion("priority", Priority.CRITICAL.value, reason)
            context.add_audit_entry(
                f"Production impact detected: production={prod_matches}, impact={impact_matches}"
            )

            # Also suggest shorter SLA
            context.add_suggestion("sla_response_time_hours", 1, "Critical production issue requires 1-hour SLA")

            return self._create_result(
                status=RuleResult.APPLIED,
                context=context,
                reason=reason,
                metadata={
                    "production_keywords": prod_matches,
                    "impact_keywords": impact_matches,
                },
            )

        # No production impact detected
        return self._create_result(
            status=RuleResult.NOT_APPLICABLE,
            context=context,
            reason="No production environment impact detected",
        )
