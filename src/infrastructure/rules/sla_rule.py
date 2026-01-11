"""
SLA Compliance Rule.

Assigns appropriate SLA response times based on priority and category.
"""

from typing import Dict

from src.core.constants import Priority, RuleResult, SLA_HOURS
from src.core.logging_config import get_logger
from src.infrastructure.rules.base import ConditionalRule, EvaluationContext, RuleEvaluationResult

logger = get_logger(__name__)


class SLAComplianceRule(ConditionalRule):
    """
    Rule for assigning SLA response times.

    SLA Matrix (default):
    - Critical: 1 hour
    - High: 4 hours
    - Medium: 24 hours
    - Low: 48 hours
    """

    def __init__(self):
        """Initialize SLA Compliance Rule."""
        super().__init__(
            name="SLAComplianceRule",
            description="Assigns SLA response times based on priority",
            priority=20,  # Runs after priority assignment
        )

    async def evaluate(self, context: EvaluationContext) -> RuleEvaluationResult:
        """
        Evaluate SLA compliance rule.

        Args:
            context: Evaluation context

        Returns:
            RuleEvaluationResult with suggested SLA
        """
        ticket = context.ticket

        # Get current or suggested priority
        priority = ticket.priority
        if "priority" in context.suggested_changes:
            # Use suggested priority if available
            priority_value = context.suggested_changes["priority"]
            priority = Priority(priority_value)
            context.add_audit_entry(f"Using suggested priority: {priority.value}")

        # Get SLA hours from constants
        sla_hours = SLA_HOURS.get(priority, 24)

        # Check if SLA needs updating
        current_sla = ticket.sla_response_time_hours

        if current_sla != sla_hours:
            reason = f"Priority '{priority.value}' requires {sla_hours}-hour SLA"
            context.add_suggestion("sla_response_time_hours", sla_hours, reason)
            context.add_audit_entry(
                f"SLA updated: {current_sla} hours → {sla_hours} hours (priority={priority.value})"
            )

            return self._create_result(
                status=RuleResult.APPLIED,
                context=context,
                reason=reason,
                metadata={
                    "priority": priority.value,
                    "sla_hours": sla_hours,
                    "previous_sla": current_sla,
                },
            )

        # SLA is already correct
        context.add_audit_entry(f"Current SLA ({current_sla} hours) matches priority '{priority.value}'")

        return self._create_result(
            status=RuleResult.NOT_APPLICABLE,
            context=context,
            reason=f"SLA already set correctly for {priority.value} priority",
        )


class CategoryBasedSLARule(ConditionalRule):
    """
    Rule for adjusting SLA based on ticket category.

    Some categories may have stricter or more lenient SLA requirements.
    """

    # Category-specific SLA adjustments (in hours)
    CATEGORY_SLA_OVERRIDES: Dict[str, Dict[Priority, int]] = {
        "Security": {
            Priority.CRITICAL: 0.5,  # 30 minutes for critical security
            Priority.HIGH: 2,
            Priority.MEDIUM: 8,
            Priority.LOW: 24,
        },
        "Infrastructure": {
            Priority.CRITICAL: 1,
            Priority.HIGH: 2,
            Priority.MEDIUM: 12,
            Priority.LOW: 48,
        },
    }

    def __init__(self):
        """Initialize Category-Based SLA Rule."""
        super().__init__(
            name="CategoryBasedSLARule",
            description="Adjusts SLA based on ticket category",
            priority=21,  # Runs after standard SLA rule
        )

    async def evaluate(self, context: EvaluationContext) -> RuleEvaluationResult:
        """
        Evaluate category-based SLA rule.

        Args:
            context: Evaluation context

        Returns:
            RuleEvaluationResult with category-adjusted SLA
        """
        ticket = context.ticket
        category = ticket.category

        # Check if category has SLA overrides
        if category not in self.CATEGORY_SLA_OVERRIDES:
            return self._create_result(
                status=RuleResult.NOT_APPLICABLE,
                context=context,
                reason=f"No category-specific SLA rules for '{category}'",
            )

        # Get priority (use suggested if available)
        priority = ticket.priority
        if "priority" in context.suggested_changes:
            priority_value = context.suggested_changes["priority"]
            priority = Priority(priority_value)

        # Get category-specific SLA
        category_sla_map = self.CATEGORY_SLA_OVERRIDES[category]
        category_sla = category_sla_map.get(priority)

        if category_sla is None:
            return self._create_result(
                status=RuleResult.NOT_APPLICABLE,
                context=context,
                reason=f"No SLA override for {category}/{priority.value}",
            )

        # Apply category-specific SLA
        reason = f"Category '{category}' requires {category_sla}-hour SLA for {priority.value} priority"
        context.add_suggestion("sla_response_time_hours", category_sla, reason)
        context.add_audit_entry(
            f"Category-specific SLA applied: {category} + {priority.value} = {category_sla} hours"
        )

        return self._create_result(
            status=RuleResult.APPLIED,
            context=context,
            reason=reason,
            metadata={
                "category": category,
                "priority": priority.value,
                "category_sla_hours": category_sla,
            },
        )


class SLAOverdueAlertRule(ConditionalRule):
    """
    Rule for flagging tickets that are approaching or past SLA.

    This is a monitoring/alerting rule, not a suggestion rule.
    """

    def __init__(self):
        """Initialize SLA Overdue Alert Rule."""
        super().__init__(
            name="SLAOverdueAlertRule",
            description="Flags tickets approaching or past SLA deadlines",
            priority=90,  # Low priority - informational
        )

    async def evaluate(self, context: EvaluationContext) -> RuleEvaluationResult:
        """
        Evaluate SLA overdue alert rule.

        Args:
            context: Evaluation context

        Returns:
            RuleEvaluationResult with alert flags
        """
        ticket = context.ticket

        # Check if ticket is overdue
        if ticket.is_overdue():
            reason = "Ticket has exceeded SLA deadline and requires immediate attention"
            context.add_audit_entry(
                f"⚠️ SLA VIOLATION: Ticket is overdue (SLA: {ticket.sla_response_time_hours} hours)"
            )
            context.metadata["sla_violation"] = True
            context.metadata["requires_escalation"] = True

            return self._create_result(
                status=RuleResult.APPLIED,
                context=context,
                reason=reason,
                metadata={
                    "sla_hours": ticket.sla_response_time_hours,
                    "is_overdue": True,
                    "alert_level": "critical",
                },
            )

        # Check if approaching SLA (80% of time elapsed)
        from datetime import datetime

        if ticket.sla_response_time_hours:
            elapsed_hours = (datetime.utcnow() - ticket.created_at).total_seconds() / 3600
            sla_threshold = ticket.sla_response_time_hours * 0.8

            if elapsed_hours >= sla_threshold:
                remaining_hours = ticket.sla_response_time_hours - elapsed_hours
                reason = f"Ticket is approaching SLA deadline ({remaining_hours:.1f} hours remaining)"
                context.add_audit_entry(
                    f"⚠️ SLA WARNING: {elapsed_hours:.1f}/{ticket.sla_response_time_hours} hours elapsed"
                )
                context.metadata["sla_warning"] = True

                return self._create_result(
                    status=RuleResult.APPLIED,
                    context=context,
                    reason=reason,
                    metadata={
                        "sla_hours": ticket.sla_response_time_hours,
                        "elapsed_hours": elapsed_hours,
                        "remaining_hours": remaining_hours,
                        "alert_level": "warning",
                    },
                )

        # SLA is healthy
        return self._create_result(
            status=RuleResult.NOT_APPLICABLE,
            context=context,
            reason="Ticket is within SLA targets",
        )
