"""
Priority value object.

Extends the Priority enum with business logic and validation.
"""

from dataclasses import dataclass
from typing import Optional

from src.core.constants import Priority, SLA_CRITICAL_ENTERPRISE, SLA_HIGH_ENTERPRISE, SLA_MEDIUM, SLA_LOW


@dataclass(frozen=True)
class PriorityLevel:
    """
    Priority level value object with SLA information.

    Immutable value object that encapsulates priority with associated SLA requirements.
    """

    priority: Priority
    default_sla_hours: int
    escalation_required: bool = False

    @classmethod
    def from_priority(cls, priority: Priority, customer_tier: str = "Standard") -> "PriorityLevel":
        """
        Create PriorityLevel from a Priority enum.

        Args:
            priority: Priority enum value
            customer_tier: Customer tier (Enterprise, Premium, Standard)

        Returns:
            PriorityLevel instance with appropriate SLA
        """
        sla_hours = cls._get_sla_hours(priority, customer_tier)
        escalation_required = priority == Priority.CRITICAL

        return cls(
            priority=priority,
            default_sla_hours=sla_hours,
            escalation_required=escalation_required,
        )

    @staticmethod
    def _get_sla_hours(priority: Priority, customer_tier: str) -> int:
        """
        Get SLA hours based on priority and customer tier.

        Args:
            priority: Priority level
            customer_tier: Customer tier

        Returns:
            SLA response time in hours
        """
        sla_matrix = {
            Priority.CRITICAL: {
                "Enterprise": SLA_CRITICAL_ENTERPRISE,
                "Premium": 2,
                "Standard": 4,
            },
            Priority.HIGH: {
                "Enterprise": SLA_HIGH_ENTERPRISE,
                "Premium": 8,
                "Standard": 24,
            },
            Priority.MEDIUM: {
                "Enterprise": SLA_MEDIUM,
                "Premium": SLA_MEDIUM,
                "Standard": SLA_MEDIUM,
            },
            Priority.LOW: {
                "Enterprise": SLA_LOW,
                "Premium": SLA_LOW,
                "Standard": SLA_LOW,
            },
        }

        return sla_matrix.get(priority, {}).get(customer_tier, SLA_MEDIUM)

    def is_critical(self) -> bool:
        """Check if priority is critical."""
        return self.priority == Priority.CRITICAL

    def is_high(self) -> bool:
        """Check if priority is high or critical."""
        return self.priority in [Priority.CRITICAL, Priority.HIGH]

    def requires_immediate_attention(self) -> bool:
        """Check if priority requires immediate attention (< 4 hours SLA)."""
        return self.default_sla_hours < 4

    def __str__(self) -> str:
        """String representation."""
        return f"{self.priority.value} (SLA: {self.default_sla_hours}h)"

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return f"PriorityLevel(priority={self.priority}, sla={self.default_sla_hours}h)"

    def __lt__(self, other: "PriorityLevel") -> bool:
        """Compare priorities (Critical > High > Medium > Low)."""
        if not isinstance(other, PriorityLevel):
            return NotImplemented

        priority_order = {
            Priority.LOW: 0,
            Priority.MEDIUM: 1,
            Priority.HIGH: 2,
            Priority.CRITICAL: 3,
        }

        return priority_order[self.priority] < priority_order[other.priority]

    def __le__(self, other: "PriorityLevel") -> bool:
        """Less than or equal comparison."""
        if not isinstance(other, PriorityLevel):
            return NotImplemented
        return self < other or self.priority == other.priority

    def __gt__(self, other: "PriorityLevel") -> bool:
        """Greater than comparison."""
        if not isinstance(other, PriorityLevel):
            return NotImplemented
        return not self <= other

    def __ge__(self, other: "PriorityLevel") -> bool:
        """Greater than or equal comparison."""
        if not isinstance(other, PriorityLevel):
            return NotImplemented
        return not self < other


def parse_priority(priority_str: str) -> Priority:
    """
    Parse priority string to Priority enum.

    Args:
        priority_str: Priority as string (case-insensitive)

    Returns:
        Priority enum value

    Raises:
        ValueError: If priority string is invalid
    """
    priority_map = {
        "low": Priority.LOW,
        "medium": Priority.MEDIUM,
        "high": Priority.HIGH,
        "critical": Priority.CRITICAL,
    }

    normalized = priority_str.lower().strip()

    if normalized not in priority_map:
        raise ValueError(
            f"Invalid priority: {priority_str}. "
            f"Must be one of: {', '.join(priority_map.keys())}"
        )

    return priority_map[normalized]


def validate_priority_change(
    current: Priority, new: Priority, reason: Optional[str] = None
) -> tuple[bool, Optional[str]]:
    """
    Validate a priority change.

    Args:
        current: Current priority
        new: New priority
        reason: Reason for change

    Returns:
        Tuple of (is_valid, error_message)
    """
    # Allow any change if reason provided
    if reason:
        return True, None

    # Upgrading priority (more urgent) is always allowed
    priority_order = [Priority.LOW, Priority.MEDIUM, Priority.HIGH, Priority.CRITICAL]
    current_index = priority_order.index(current)
    new_index = priority_order.index(new)

    if new_index > current_index:
        return True, None

    # Downgrading requires reason
    if new_index < current_index:
        return False, "Downgrading priority requires a reason"

    # No change
    return True, None
