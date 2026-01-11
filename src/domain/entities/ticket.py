"""
Ticket domain entity.

Core business entity representing a support ticket.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from src.core.constants import Priority, TicketStatus


@dataclass
class Ticket:
    """
    Ticket domain entity.

    Represents a support ticket with all its attributes and business logic.
    """

    # Required fields
    title: str
    description: str
    category: str
    priority: Priority
    status: TicketStatus
    created_by: str

    # Auto-generated fields
    id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    # Optional fields
    sla_response_time_hours: Optional[int] = None
    assigned_team: Optional[str] = None
    assigned_to: Optional[str] = None
    resolved_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None

    # Notion integration
    notion_page_id: Optional[str] = None

    # Metadata
    metadata: dict = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)

    def __post_init__(self):
        """Validate ticket data after initialization."""
        self._validate()

    def _validate(self):
        """Validate ticket fields."""
        if not self.title or len(self.title.strip()) == 0:
            raise ValueError("Ticket title cannot be empty")

        if not self.description or len(self.description.strip()) == 0:
            raise ValueError("Ticket description cannot be empty")

        if len(self.title) > 500:
            raise ValueError("Ticket title cannot exceed 500 characters")

        if len(self.description) > 10000:
            raise ValueError("Ticket description cannot exceed 10000 characters")

    def update_priority(self, new_priority: Priority, updated_by: str) -> None:
        """
        Update ticket priority.

        Args:
            new_priority: New priority level
            updated_by: User ID who made the change
        """
        old_priority = self.priority
        self.priority = new_priority
        self.updated_at = datetime.utcnow()

        # Add to metadata for audit trail
        if "priority_changes" not in self.metadata:
            self.metadata["priority_changes"] = []

        self.metadata["priority_changes"].append(
            {
                "from": old_priority.value,
                "to": new_priority.value,
                "changed_by": updated_by,
                "changed_at": self.updated_at.isoformat(),
            }
        )

    def update_status(self, new_status: TicketStatus, updated_by: str) -> None:
        """
        Update ticket status.

        Args:
            new_status: New status
            updated_by: User ID who made the change
        """
        old_status = self.status
        self.status = new_status
        self.updated_at = datetime.utcnow()

        # Set timestamps for status transitions
        if new_status == TicketStatus.RESOLVED and not self.resolved_at:
            self.resolved_at = datetime.utcnow()
        elif new_status == TicketStatus.CLOSED and not self.closed_at:
            self.closed_at = datetime.utcnow()

        # Add to metadata for audit trail
        if "status_changes" not in self.metadata:
            self.metadata["status_changes"] = []

        self.metadata["status_changes"].append(
            {
                "from": old_status.value,
                "to": new_status.value,
                "changed_by": updated_by,
                "changed_at": self.updated_at.isoformat(),
            }
        )

    def assign_to_team(self, team: str, assigned_by: str) -> None:
        """
        Assign ticket to a team.

        Args:
            team: Team name
            assigned_by: User ID who made the assignment
        """
        self.assigned_team = team
        self.updated_at = datetime.utcnow()

        if "assignments" not in self.metadata:
            self.metadata["assignments"] = []

        self.metadata["assignments"].append(
            {
                "team": team,
                "assigned_by": assigned_by,
                "assigned_at": self.updated_at.isoformat(),
            }
        )

    def assign_to_user(self, user_id: str, assigned_by: str) -> None:
        """
        Assign ticket to a specific user.

        Args:
            user_id: User ID to assign to
            assigned_by: User ID who made the assignment
        """
        self.assigned_to = user_id
        self.updated_at = datetime.utcnow()

        if "user_assignments" not in self.metadata:
            self.metadata["user_assignments"] = []

        self.metadata["user_assignments"].append(
            {
                "user": user_id,
                "assigned_by": assigned_by,
                "assigned_at": self.updated_at.isoformat(),
            }
        )

    def is_overdue(self) -> bool:
        """
        Check if ticket is overdue based on SLA.

        Returns:
            True if ticket is overdue, False otherwise
        """
        if not self.sla_response_time_hours:
            return False

        if self.status in [TicketStatus.RESOLVED, TicketStatus.CLOSED]:
            return False

        time_elapsed = datetime.utcnow() - self.created_at
        sla_deadline_hours = self.sla_response_time_hours

        return time_elapsed.total_seconds() / 3600 > sla_deadline_hours

    def time_to_resolution(self) -> Optional[float]:
        """
        Calculate time to resolution in hours.

        Returns:
            Hours to resolution, or None if not resolved
        """
        if not self.resolved_at:
            return None

        time_diff = self.resolved_at - self.created_at
        return time_diff.total_seconds() / 3600

    def add_tag(self, tag: str) -> None:
        """Add a tag to the ticket."""
        if tag not in self.tags:
            self.tags.append(tag)
            self.updated_at = datetime.utcnow()

    def remove_tag(self, tag: str) -> None:
        """Remove a tag from the ticket."""
        if tag in self.tags:
            self.tags.remove(tag)
            self.updated_at = datetime.utcnow()

    def to_dict(self) -> dict:
        """Convert ticket to dictionary representation."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "priority": self.priority.value,
            "status": self.status.value,
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "sla_response_time_hours": self.sla_response_time_hours,
            "assigned_team": self.assigned_team,
            "assigned_to": self.assigned_to,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "closed_at": self.closed_at.isoformat() if self.closed_at else None,
            "notion_page_id": self.notion_page_id,
            "metadata": self.metadata,
            "tags": self.tags,
        }
