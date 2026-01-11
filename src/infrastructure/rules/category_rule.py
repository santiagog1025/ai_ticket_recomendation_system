"""
Category Classification Rule.

Classifies tickets into appropriate categories based on content analysis.
"""

from typing import Dict, List

from src.core.constants import RuleResult
from src.core.logging_config import get_logger
from src.infrastructure.rules.base import ConditionalRule, EvaluationContext, RuleEvaluationResult

logger = get_logger(__name__)


class CategoryClassificationRule(ConditionalRule):
    """
    Rule for classifying tickets into categories based on keywords and patterns.

    Category definitions:
    - Technical: Software bugs, system errors, technical malfunctions
    - Infrastructure: Server, network, database, deployment issues
    - Security: Security incidents, access control, vulnerabilities
    - Feature Request: New features, enhancements, improvements
    - Question: How-to questions, clarifications, information requests
    - Bug: Confirmed software defects
    - Documentation: Documentation issues or requests
    """

    # Category keyword patterns
    CATEGORY_PATTERNS: Dict[str, List[str]] = {
        "Technical": [
            "error",
            "bug",
            "crash",
            "not working",
            "broken",
            "malfunction",
            "technical issue",
            "system error",
        ],
        "Infrastructure": [
            "server",
            "database",
            "deployment",
            "cloud",
            "infrastructure",
            "network",
            "hosting",
            "performance",
        ],
        "Security": [
            "security",
            "vulnerability",
            "breach",
            "access",
            "permission",
            "authentication",
            "unauthorized",
        ],
        "Feature Request": [
            "feature",
            "enhancement",
            "improvement",
            "new functionality",
            "add",
            "would like",
            "suggestion",
            "nice to have",
        ],
        "Question": [
            "how to",
            "how do i",
            "question",
            "help",
            "can you explain",
            "what is",
            "why does",
        ],
        "Bug": [
            "bug",
            "defect",
            "incorrect behavior",
            "unexpected",
            "regression",
        ],
        "Documentation": [
            "documentation",
            "docs",
            "guide",
            "tutorial",
            "manual",
            "readme",
        ],
    }

    def __init__(self):
        """Initialize Category Classification Rule."""
        super().__init__(
            name="CategoryClassificationRule",
            description="Classifies tickets into appropriate categories",
            priority=40,  # Moderate priority
        )

    async def evaluate(self, context: EvaluationContext) -> RuleEvaluationResult:
        """
        Evaluate category classification rule.

        Args:
            context: Evaluation context

        Returns:
            RuleEvaluationResult with suggested category
        """
        ticket = context.ticket
        full_text = f"{ticket.title} {ticket.description}".lower()
        current_category = ticket.category

        # Score each category based on keyword matches
        category_scores: Dict[str, int] = {}

        for category, keywords in self.CATEGORY_PATTERNS.items():
            matches = self._check_keywords(full_text, keywords)
            score = len(matches)

            if matches:
                category_scores[category] = score
                context.add_audit_entry(
                    f"Category '{category}' matched {len(matches)} keywords: {', '.join(matches[:3])}"
                )

        # Check semantic signals if available
        detected_category = self._extract_semantic_signal(context, "detected_category")
        if detected_category and detected_category in self.CATEGORY_PATTERNS:
            # Boost score for LLM-detected category
            category_scores[detected_category] = category_scores.get(detected_category, 0) + 5
            context.add_audit_entry(f"LLM detected category: {detected_category}")

        # Get highest scoring category
        if category_scores:
            suggested_category = max(category_scores, key=category_scores.get)
            max_score = category_scores[suggested_category]

            # Only suggest if score is significant and different from current
            if max_score >= 2 and suggested_category != current_category:
                reason = (
                    f"Content analysis suggests '{suggested_category}' category "
                    f"(confidence score: {max_score})"
                )
                context.add_suggestion("category", suggested_category, reason)
                context.add_audit_entry(
                    f"Category change: {current_category} → {suggested_category} (score: {max_score})"
                )

                return self._create_result(
                    status=RuleResult.APPLIED,
                    context=context,
                    reason=reason,
                    metadata={
                        "suggested_category": suggested_category,
                        "category_scores": category_scores,
                        "previous_category": current_category,
                    },
                )

        # No category change needed
        context.add_audit_entry(f"Current category '{current_category}' is appropriate")

        return self._create_result(
            status=RuleResult.NOT_APPLICABLE,
            context=context,
            reason="No category reclassification needed",
        )


class MiscategorizedTicketRule(ConditionalRule):
    """
    Rule for detecting obviously miscategorized tickets.

    Catches clear mismatches between category and content.
    """

    # Strong indicators for specific categories
    STRONG_INDICATORS: Dict[str, List[str]] = {
        "Security": ["password reset", "locked out", "access denied", "security breach"],
        "Infrastructure": ["server down", "database offline", "deployment failed"],
        "Bug": ["stack trace", "error code", "exception", "null pointer"],
    }

    def __init__(self):
        """Initialize Miscategorized Ticket Rule."""
        super().__init__(
            name="MiscategorizedTicketRule",
            description="Detects and corrects obviously miscategorized tickets",
            priority=35,  # Higher priority than general classification
        )

    async def evaluate(self, context: EvaluationContext) -> RuleEvaluationResult:
        """
        Evaluate miscategorization rule.

        Args:
            context: Evaluation context

        Returns:
            RuleEvaluationResult with category correction
        """
        ticket = context.ticket
        full_text = f"{ticket.title} {ticket.description}".lower()
        current_category = ticket.category

        # Check for strong indicators
        for category, indicators in self.STRONG_INDICATORS.items():
            matches = self._check_keywords(full_text, indicators)

            if matches and current_category != category:
                reason = (
                    f"Strong {category} indicators detected: {', '.join(matches[:2])}. "
                    f"Current category '{current_category}' appears incorrect."
                )
                context.add_suggestion("category", category, reason)
                context.add_audit_entry(
                    f"⚠️ MISCATEGORIZATION DETECTED: {current_category} → {category}"
                )

                return self._create_result(
                    status=RuleResult.APPLIED,
                    context=context,
                    reason=reason,
                    metadata={
                        "suggested_category": category,
                        "strong_indicators": matches,
                        "previous_category": current_category,
                        "confidence": "high",
                    },
                )

        # No miscategorization detected
        return self._create_result(
            status=RuleResult.NOT_APPLICABLE,
            context=context,
            reason="No obvious miscategorization detected",
        )
