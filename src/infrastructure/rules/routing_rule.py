"""
Routing Rule.

Determines appropriate team and assignment based on ticket characteristics.
"""

from typing import Dict, List

from src.core.constants import RuleResult
from src.core.logging_config import get_logger
from src.infrastructure.rules.base import ConditionalRule, EvaluationContext, RuleEvaluationResult

logger = get_logger(__name__)


class TeamRoutingRule(ConditionalRule):
    """
    Rule for routing tickets to appropriate teams based on category and keywords.

    Team assignment matrix:
    - Infrastructure team: Server, network, database, cloud infrastructure issues
    - Security team: Security incidents, access control, vulnerabilities
    - Application team: Application bugs, features, user-facing issues
    - Support team: User questions, how-to, general inquiries
    """

    # Team routing patterns
    TEAM_PATTERNS: Dict[str, Dict[str, List[str]]] = {
        "Infrastructure": {
            "keywords": [
                "server",
                "database",
                "network",
                "cloud",
                "aws",
                "azure",
                "deployment",
                "infrastructure",
                "performance",
                "scalability",
            ],
            "categories": ["Infrastructure", "Database", "Network", "Cloud"],
        },
        "Security": {
            "keywords": [
                "security",
                "breach",
                "vulnerability",
                "access",
                "permission",
                "authentication",
                "authorization",
                "encryption",
                "compliance",
                "audit",
            ],
            "categories": ["Security", "Compliance", "Access Control"],
        },
        "Application": {
            "keywords": [
                "bug",
                "feature",
                "application",
                "ui",
                "frontend",
                "backend",
                "api",
                "error",
                "crash",
                "functionality",
            ],
            "categories": ["Application", "Feature Request", "Bug"],
        },
        "Support": {
            "keywords": [
                "how to",
                "question",
                "help",
                "documentation",
                "training",
                "guide",
                "tutorial",
            ],
            "categories": ["Question", "Documentation", "Training"],
        },
    }

    def __init__(self):
        """Initialize Team Routing Rule."""
        super().__init__(
            name="TeamRoutingRule",
            description="Routes tickets to appropriate teams",
            priority=30,  # Runs after priority/SLA rules
        )

    async def evaluate(self, context: EvaluationContext) -> RuleEvaluationResult:
        """
        Evaluate team routing rule.

        Args:
            context: Evaluation context

        Returns:
            RuleEvaluationResult with suggested team assignment
        """
        ticket = context.ticket
        full_text = f"{ticket.title} {ticket.description}".lower()

        # Score each team based on keyword matches and category
        team_scores: Dict[str, int] = {}

        for team, patterns in self.TEAM_PATTERNS.items():
            score = 0

            # Check category match
            if ticket.category in patterns["categories"]:
                score += 10
                context.add_audit_entry(f"Category '{ticket.category}' matches {team} team")

            # Check keyword matches
            keyword_matches = self._check_keywords(full_text, patterns["keywords"])
            score += len(keyword_matches) * 2

            if keyword_matches:
                context.add_audit_entry(
                    f"{team} team keywords matched: {', '.join(keyword_matches[:3])}"
                )

            team_scores[team] = score

        # Get highest scoring team
        if team_scores:
            suggested_team = max(team_scores, key=team_scores.get)
            max_score = team_scores[suggested_team]

            if max_score > 0:
                reason = f"Best match for {suggested_team} team (score: {max_score})"
                context.add_suggestion("assigned_team", suggested_team, reason)
                context.add_audit_entry(f"Team routing: {suggested_team} selected with score {max_score}")

                return self._create_result(
                    status=RuleResult.APPLIED,
                    context=context,
                    reason=reason,
                    metadata={
                        "suggested_team": suggested_team,
                        "team_scores": team_scores,
                    },
                )

        # No clear team match
        return self._create_result(
            status=RuleResult.NOT_APPLICABLE,
            context=context,
            reason="No clear team match based on category and keywords",
        )


class EscalationRoutingRule(ConditionalRule):
    """
    Rule for escalating tickets to senior personnel based on severity and impact.

    Escalation criteria:
    - Critical priority tickets
    - Repeated failures
    - High-profile customers
    - Complex technical issues
    """

    ESCALATION_KEYWORDS = [
        "executive",
        "ceo",
        "cto",
        "vip",
        "critical client",
        "major customer",
        "enterprise",
    ]

    def __init__(self):
        """Initialize Escalation Routing Rule."""
        super().__init__(
            name="EscalationRoutingRule",
            description="Escalates critical tickets to senior personnel",
            priority=25,  # High priority - runs early
        )

    async def evaluate(self, context: EvaluationContext) -> RuleEvaluationResult:
        """
        Evaluate escalation routing rule.

        Args:
            context: Evaluation context

        Returns:
            RuleEvaluationResult with escalation recommendation
        """
        ticket = context.ticket
        full_text = f"{ticket.title} {ticket.description}".lower()

        # Check for escalation triggers
        escalation_triggers = []

        # Trigger 1: Critical priority (or suggested critical)
        from src.core.constants import Priority

        priority = ticket.priority
        if "priority" in context.suggested_changes:
            priority_value = context.suggested_changes["priority"]
            priority = Priority(priority_value)

        if priority == Priority.CRITICAL:
            escalation_triggers.append("Critical priority")

        # Trigger 2: Escalation keywords
        escalation_matches = self._check_keywords(full_text, self.ESCALATION_KEYWORDS)
        if escalation_matches:
            escalation_triggers.append(f"VIP/Executive keywords: {', '.join(escalation_matches)}")

        # Trigger 3: Production impact (from metadata)
        if context.metadata.get("production_impact"):
            escalation_triggers.append("Production environment impact")

        # Apply escalation if triggers found
        if escalation_triggers:
            reason = f"Escalation required: {'; '.join(escalation_triggers)}"
            context.add_suggestion("requires_escalation", True, reason)
            context.add_audit_entry(f"⚠️ ESCALATION: {reason}")
            context.metadata["escalation_triggers"] = escalation_triggers

            return self._create_result(
                status=RuleResult.APPLIED,
                context=context,
                reason=reason,
                metadata={
                    "escalation_triggers": escalation_triggers,
                    "escalation_level": "senior",
                },
            )

        # No escalation needed
        return self._create_result(
            status=RuleResult.NOT_APPLICABLE,
            context=context,
            reason="No escalation criteria met",
        )


class SpecialistRoutingRule(ConditionalRule):
    """
    Rule for routing to specialists based on technical domain.

    Identifies specialized technical domains that require specific expertise.
    """

    SPECIALIST_DOMAINS: Dict[str, List[str]] = {
        "database_specialist": [
            "sql",
            "database",
            "query optimization",
            "postgresql",
            "mongodb",
            "data migration",
        ],
        "network_specialist": [
            "network",
            "firewall",
            "vpn",
            "dns",
            "routing",
            "bandwidth",
        ],
        "security_specialist": [
            "vulnerability",
            "penetration test",
            "encryption",
            "ssl",
            "certificate",
            "authentication",
        ],
    }

    def __init__(self):
        """Initialize Specialist Routing Rule."""
        super().__init__(
            name="SpecialistRoutingRule",
            description="Routes to specialists for domain-specific issues",
            priority=35,  # Runs after team routing
        )

    async def evaluate(self, context: EvaluationContext) -> RuleEvaluationResult:
        """
        Evaluate specialist routing rule.

        Args:
            context: Evaluation context

        Returns:
            RuleEvaluationResult with specialist recommendation
        """
        ticket = context.ticket
        full_text = f"{ticket.title} {ticket.description}".lower()

        # Check for specialist domain matches
        for specialist, keywords in self.SPECIALIST_DOMAINS.items():
            matches = self._check_keywords(full_text, keywords)

            if len(matches) >= 2:  # Require at least 2 keyword matches
                reason = f"Technical domain requires {specialist}: {', '.join(matches[:3])}"
                context.add_suggestion("specialist_required", specialist, reason)
                context.add_audit_entry(f"Specialist routing: {specialist} recommended")

                return self._create_result(
                    status=RuleResult.APPLIED,
                    context=context,
                    reason=reason,
                    metadata={
                        "specialist": specialist,
                        "matched_keywords": matches,
                    },
                )

        # No specialist needed
        return self._create_result(
            status=RuleResult.NOT_APPLICABLE,
            context=context,
            reason="No specialized domain expertise required",
        )
