"""
Business Rules Engine.

Orchestrates rule evaluation and produces final recommendations.
"""

from typing import Dict, List, Optional

from src.core.constants import RuleResult
from src.core.logging_config import get_logger
from src.domain.entities.ticket import Ticket
from src.infrastructure.rules.base import EvaluationContext, Rule, RuleEvaluationResult

logger = get_logger(__name__)


class BusinessRulesEngine:
    """
    Orchestrator for business rule evaluation.

    Manages rule registration, execution order, and result aggregation.
    """

    def __init__(self, rules: Optional[List[Rule]] = None):
        """
        Initialize business rules engine.

        Args:
            rules: List of rules to register (optional)
        """
        self.rules: List[Rule] = []

        if rules:
            for rule in rules:
                self.register_rule(rule)

    def register_rule(self, rule: Rule) -> None:
        """
        Register a rule with the engine.

        Args:
            rule: Rule to register
        """
        self.rules.append(rule)
        # Sort by priority (lower number = higher priority)
        self.rules.sort(key=lambda r: r.priority)

        logger.debug(f"Rule registered: {rule.name} (priority={rule.priority})")

    def register_rules(self, rules: List[Rule]) -> None:
        """
        Register multiple rules.

        Args:
            rules: List of rules to register
        """
        for rule in rules:
            self.register_rule(rule)

    async def evaluate(
        self,
        ticket: Ticket,
        semantic_signals: Optional[Dict] = None,
        policy_context: Optional[Dict] = None,
    ) -> Dict[str, RuleEvaluationResult]:
        """
        Evaluate all rules against a ticket.

        Args:
            ticket: Ticket to evaluate
            semantic_signals: Optional semantic analysis from LLM
            policy_context: Optional policy retrieval context from RAG

        Returns:
            Dictionary mapping rule names to evaluation results
        """
        logger.info(f"Evaluating business rules for ticket {ticket.id}")

        # Create evaluation context
        context = EvaluationContext(
            ticket=ticket,
            semantic_signals=semantic_signals,
            policy_context=policy_context,
        )

        # Evaluate each rule in priority order
        results: Dict[str, RuleEvaluationResult] = {}

        for rule in self.rules:
            try:
                logger.debug(f"Evaluating rule: {rule.name}")
                result = await rule.evaluate(context)
                results[rule.name] = result

                logger.debug(
                    f"Rule {rule.name} completed: {result.status.value} "
                    f"(confidence={result.confidence})"
                )

            except Exception as e:
                logger.error(f"Rule evaluation failed: {rule.name}", error=str(e))
                # Create error result
                results[rule.name] = RuleEvaluationResult(
                    rule_name=rule.name,
                    status=RuleResult.ERROR,
                    suggested_changes={},
                    reason=f"Rule evaluation error: {str(e)}",
                    confidence=0.0,
                    audit_trail=[f"ERROR: {str(e)}"],
                    metadata={"error": str(e)},
                )

        logger.info(
            f"Business rules evaluation completed: "
            f"{sum(1 for r in results.values() if r.status == RuleResult.APPLIED)} rules applied"
        )

        return results

    def get_applied_rules(
        self,
        results: Dict[str, RuleEvaluationResult],
    ) -> Dict[str, RuleEvaluationResult]:
        """
        Get only the rules that were applied.

        Args:
            results: Full evaluation results

        Returns:
            Dictionary of applied rules only
        """
        return {
            name: result
            for name, result in results.items()
            if result.status == RuleResult.APPLIED
        }

    def aggregate_suggestions(
        self,
        results: Dict[str, RuleEvaluationResult],
    ) -> Dict[str, any]:
        """
        Aggregate all suggested changes from applied rules.

        Args:
            results: Rule evaluation results

        Returns:
            Dictionary of aggregated suggestions
        """
        aggregated = {}

        # Process rules in priority order (already sorted)
        for rule in self.rules:
            if rule.name in results:
                result = results[rule.name]

                if result.status == RuleResult.APPLIED:
                    # Merge suggestions (later rules can override earlier ones if same key)
                    for key, value in result.suggested_changes.items():
                        if key not in aggregated:
                            aggregated[key] = {
                                "value": value,
                                "source_rule": rule.name,
                                "confidence": result.confidence,
                                "reason": result.reason,
                            }
                        else:
                            # Rule conflict - later rule wins (lower priority number)
                            logger.debug(
                                f"Rule conflict for '{key}': {aggregated[key]['source_rule']} "
                                f"vs {rule.name}. Using {rule.name} (higher priority)."
                            )
                            aggregated[key] = {
                                "value": value,
                                "source_rule": rule.name,
                                "confidence": result.confidence,
                                "reason": result.reason,
                                "overrode": aggregated[key]["source_rule"],
                            }

        return aggregated

    def generate_audit_report(
        self,
        results: Dict[str, RuleEvaluationResult],
    ) -> Dict[str, any]:
        """
        Generate comprehensive audit report from rule evaluations.

        Args:
            results: Rule evaluation results

        Returns:
            Audit report dictionary
        """
        applied_rules = self.get_applied_rules(results)
        suggestions = self.aggregate_suggestions(results)

        # Collect all audit trail entries
        audit_trail = []
        for rule in self.rules:
            if rule.name in results:
                result = results[rule.name]
                audit_trail.append({
                    "rule": rule.name,
                    "status": result.status.value,
                    "entries": result.audit_trail,
                })

        report = {
            "summary": {
                "total_rules_evaluated": len(results),
                "rules_applied": len(applied_rules),
                "total_suggestions": len(suggestions),
            },
            "applied_rules": [
                {
                    "rule": name,
                    "confidence": result.confidence,
                    "reason": result.reason,
                    "suggestions": result.suggested_changes,
                }
                for name, result in applied_rules.items()
            ],
            "aggregated_suggestions": suggestions,
            "audit_trail": audit_trail,
        }

        return report

    def get_rule_by_name(self, name: str) -> Optional[Rule]:
        """
        Get a registered rule by name.

        Args:
            name: Rule name

        Returns:
            Rule instance or None if not found
        """
        for rule in self.rules:
            if rule.name == name:
                return rule
        return None

    def list_rules(self) -> List[Dict[str, any]]:
        """
        List all registered rules with their metadata.

        Returns:
            List of rule metadata dictionaries
        """
        return [
            {
                "name": rule.name,
                "description": rule.description,
                "priority": rule.priority,
                "type": type(rule).__name__,
            }
            for rule in self.rules
        ]


def create_default_engine() -> BusinessRulesEngine:
    """
    Create a business rules engine with all default rules registered.

    Returns:
        BusinessRulesEngine with default rules
    """
    from src.infrastructure.rules.category_rule import (
        CategoryClassificationRule,
        MiscategorizedTicketRule,
    )
    from src.infrastructure.rules.priority_rule import (
        PriorityAssignmentRule,
        ProductionImpactRule,
    )
    from src.infrastructure.rules.routing_rule import (
        EscalationRoutingRule,
        SpecialistRoutingRule,
        TeamRoutingRule,
    )
    from src.infrastructure.rules.sla_rule import (
        CategoryBasedSLARule,
        SLAComplianceRule,
        SLAOverdueAlertRule,
    )

    engine = BusinessRulesEngine()

    # Register all default rules
    # Priority rules
    engine.register_rule(ProductionImpactRule())
    engine.register_rule(PriorityAssignmentRule())

    # SLA rules
    engine.register_rule(SLAComplianceRule())
    engine.register_rule(CategoryBasedSLARule())

    # Routing rules
    engine.register_rule(EscalationRoutingRule())
    engine.register_rule(TeamRoutingRule())
    engine.register_rule(SpecialistRoutingRule())

    # Category rules
    engine.register_rule(MiscategorizedTicketRule())
    engine.register_rule(CategoryClassificationRule())

    # Monitoring rules
    engine.register_rule(SLAOverdueAlertRule())

    logger.info(f"Default rules engine created with {len(engine.rules)} rules")

    return engine
