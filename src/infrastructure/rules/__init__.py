"""
Business Rules Engine infrastructure.

Exports rule classes and engine.
"""

from src.infrastructure.rules.base import (
    ConditionalRule,
    EvaluationContext,
    Rule,
    RuleEvaluationResult,
)
from src.infrastructure.rules.category_rule import (
    CategoryClassificationRule,
    MiscategorizedTicketRule,
)
from src.infrastructure.rules.engine import BusinessRulesEngine, create_default_engine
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

__all__ = [
    # Base classes
    "Rule",
    "ConditionalRule",
    "EvaluationContext",
    "RuleEvaluationResult",
    # Engine
    "BusinessRulesEngine",
    "create_default_engine",
    # Priority rules
    "PriorityAssignmentRule",
    "ProductionImpactRule",
    # SLA rules
    "SLAComplianceRule",
    "CategoryBasedSLARule",
    "SLAOverdueAlertRule",
    # Routing rules
    "TeamRoutingRule",
    "EscalationRoutingRule",
    "SpecialistRoutingRule",
    # Category rules
    "CategoryClassificationRule",
    "MiscategorizedTicketRule",
]
