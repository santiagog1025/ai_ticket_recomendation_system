"""
Audit event domain entity.

Represents an auditable event in the system.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional
from uuid import uuid4

from src.core.constants import AuditEventType, AuditSeverity


@dataclass
class AuditEvent:
    """
    Audit event domain entity.

    Represents a logged event for compliance and traceability.
    """

    # Required fields
    event_type: AuditEventType
    resource_id: str
    resource_type: str
    action: str
    status: str  # "success", "failure"
    severity: AuditSeverity

    # Auto-generated
    id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = field(default_factory=datetime.utcnow)

    # User context
    user_id: Optional[str] = None

    # Event details
    changes: dict[str, Any] = field(default_factory=dict)
    context: dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None

    # Tracing
    trace_id: Optional[str] = None
    parent_event_id: Optional[str] = None

    # Metadata
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Validate audit event after initialization."""
        self._validate()

    def _validate(self):
        """Validate audit event fields."""
        if self.status not in ["success", "failure"]:
            raise ValueError("Status must be either 'success' or 'failure'")

    def is_error(self) -> bool:
        """
        Check if event represents an error.

        Returns:
            True if event is an error
        """
        return self.severity in [AuditSeverity.ERROR, AuditSeverity.CRITICAL]

    def is_critical(self) -> bool:
        """
        Check if event is critical.

        Returns:
            True if event is critical
        """
        return self.severity == AuditSeverity.CRITICAL

    def to_dict(self) -> dict:
        """Convert audit event to dictionary representation."""
        return {
            "id": self.id,
            "event_type": self.event_type.value,
            "timestamp": self.timestamp.isoformat(),
            "user_id": self.user_id,
            "resource_id": self.resource_id,
            "resource_type": self.resource_type,
            "action": self.action,
            "status": self.status,
            "severity": self.severity.value,
            "changes": self.changes,
            "context": self.context,
            "error_message": self.error_message,
            "trace_id": self.trace_id,
            "parent_event_id": self.parent_event_id,
            "metadata": self.metadata,
        }

    @staticmethod
    def create_ticket_created_event(
        ticket_id: str, ticket_data: dict, user_id: Optional[str] = None, trace_id: Optional[str] = None
    ) -> "AuditEvent":
        """Helper method to create a ticket creation event."""
        return AuditEvent(
            event_type=AuditEventType.TICKET_CREATED,
            resource_id=ticket_id,
            resource_type="ticket",
            action="create",
            status="success",
            severity=AuditSeverity.INFO,
            user_id=user_id,
            changes={"created": ticket_data},
            trace_id=trace_id,
        )

    @staticmethod
    def create_recommendation_generated_event(
        ticket_id: str,
        recommendation_id: str,
        recommendation_data: dict,
        trace_id: Optional[str] = None,
    ) -> "AuditEvent":
        """Helper method to create a recommendation generation event."""
        return AuditEvent(
            event_type=AuditEventType.AI_RECOMMENDATION,
            resource_id=ticket_id,
            resource_type="ticket",
            action="generate_recommendation",
            status="success",
            severity=AuditSeverity.INFO,
            context={"recommendation_id": recommendation_id},
            changes={"recommendation": recommendation_data},
            trace_id=trace_id,
        )

    @staticmethod
    def create_rule_evaluated_event(
        ticket_id: str,
        rule_name: str,
        rule_result: str,
        rule_output: dict,
        trace_id: Optional[str] = None,
    ) -> "AuditEvent":
        """Helper method to create a rule evaluation event."""
        return AuditEvent(
            event_type=AuditEventType.RULE_EVALUATED,
            resource_id=ticket_id,
            resource_type="ticket",
            action=f"evaluate_rule_{rule_name}",
            status="success",
            severity=AuditSeverity.INFO,
            context={"rule_name": rule_name, "result": rule_result},
            changes={"rule_output": rule_output},
            trace_id=trace_id,
        )

    @staticmethod
    def create_error_event(
        resource_id: str,
        resource_type: str,
        action: str,
        error: Exception,
        context: dict,
        trace_id: Optional[str] = None,
    ) -> "AuditEvent":
        """Helper method to create an error event."""
        return AuditEvent(
            event_type=AuditEventType.SYSTEM_ERROR,
            resource_id=resource_id,
            resource_type=resource_type,
            action=action,
            status="failure",
            severity=AuditSeverity.ERROR,
            error_message=str(error),
            context=context,
            trace_id=trace_id,
        )
