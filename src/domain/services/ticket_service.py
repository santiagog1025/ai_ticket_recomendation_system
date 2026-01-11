"""
Ticket domain service.

Orchestrates ticket-related business logic.
"""

from datetime import datetime
from typing import List, Optional

from src.core.constants import Priority, TicketStatus
from src.core.exceptions import InvalidTicketDataError, RecordNotFoundError
from src.domain.entities.ticket import Ticket
from src.domain.repositories.ticket_repository import TicketRepository
from src.domain.value_objects.priority import PriorityLevel, validate_priority_change


class TicketService:
    """
    Domain service for ticket business logic.

    Orchestrates operations on tickets using repository pattern.
    """

    def __init__(self, ticket_repository: TicketRepository):
        """
        Initialize ticket service.

        Args:
            ticket_repository: Repository for ticket persistence
        """
        self.ticket_repository = ticket_repository

    async def create_ticket(
        self,
        title: str,
        description: str,
        category: str,
        priority: Priority,
        created_by: str,
        **kwargs,
    ) -> Ticket:
        """
        Create a new ticket.

        Args:
            title: Ticket title
            description: Ticket description
            category: Ticket category
            priority: Initial priority
            created_by: User creating the ticket
            **kwargs: Additional ticket attributes

        Returns:
            Created ticket

        Raises:
            InvalidTicketDataError: If ticket data is invalid
        """
        try:
            ticket = Ticket(
                title=title,
                description=description,
                category=category,
                priority=priority,
                status=TicketStatus.OPEN,
                created_by=created_by,
                **kwargs,
            )

            # Set SLA based on priority
            priority_level = PriorityLevel.from_priority(
                priority, kwargs.get("customer_tier", "Standard")
            )
            ticket.sla_response_time_hours = priority_level.default_sla_hours

            created_ticket = await self.ticket_repository.create(ticket)
            return created_ticket

        except ValueError as e:
            raise InvalidTicketDataError(
                message=str(e), error_code="INVALID_TICKET_DATA"
            )

    async def get_ticket(self, ticket_id: str) -> Ticket:
        """
        Get a ticket by ID.

        Args:
            ticket_id: Ticket ID

        Returns:
            Ticket entity

        Raises:
            RecordNotFoundError: If ticket not found
        """
        ticket = await self.ticket_repository.get_by_id(ticket_id)

        if not ticket:
            raise RecordNotFoundError(
                message=f"Ticket not found: {ticket_id}",
                error_code="TICKET_NOT_FOUND",
                details={"ticket_id": ticket_id},
            )

        return ticket

    async def update_ticket_priority(
        self,
        ticket_id: str,
        new_priority: Priority,
        updated_by: str,
        reason: Optional[str] = None,
    ) -> Ticket:
        """
        Update ticket priority.

        Args:
            ticket_id: Ticket ID
            new_priority: New priority level
            updated_by: User making the change
            reason: Reason for priority change

        Returns:
            Updated ticket

        Raises:
            RecordNotFoundError: If ticket not found
            InvalidTicketDataError: If priority change is invalid
        """
        ticket = await self.get_ticket(ticket_id)

        # Validate priority change
        is_valid, error_msg = validate_priority_change(
            ticket.priority, new_priority, reason
        )

        if not is_valid:
            raise InvalidTicketDataError(
                message=error_msg or "Invalid priority change",
                error_code="INVALID_PRIORITY_CHANGE",
                details={
                    "current_priority": ticket.priority.value,
                    "new_priority": new_priority.value,
                },
            )

        # Update priority
        ticket.update_priority(new_priority, updated_by)

        # Update SLA if needed
        priority_level = PriorityLevel.from_priority(new_priority)
        ticket.sla_response_time_hours = priority_level.default_sla_hours

        updated_ticket = await self.ticket_repository.update(ticket)
        return updated_ticket

    async def update_ticket_status(
        self,
        ticket_id: str,
        new_status: TicketStatus,
        updated_by: str,
    ) -> Ticket:
        """
        Update ticket status.

        Args:
            ticket_id: Ticket ID
            new_status: New status
            updated_by: User making the change

        Returns:
            Updated ticket

        Raises:
            RecordNotFoundError: If ticket not found
        """
        ticket = await self.get_ticket(ticket_id)
        ticket.update_status(new_status, updated_by)

        updated_ticket = await self.ticket_repository.update(ticket)
        return updated_ticket

    async def assign_ticket_to_team(
        self,
        ticket_id: str,
        team: str,
        assigned_by: str,
    ) -> Ticket:
        """
        Assign ticket to a team.

        Args:
            ticket_id: Ticket ID
            team: Team name
            assigned_by: User making the assignment

        Returns:
            Updated ticket

        Raises:
            RecordNotFoundError: If ticket not found
        """
        ticket = await self.get_ticket(ticket_id)
        ticket.assign_to_team(team, assigned_by)

        updated_ticket = await self.ticket_repository.update(ticket)
        return updated_ticket

    async def assign_ticket_to_user(
        self,
        ticket_id: str,
        user_id: str,
        assigned_by: str,
    ) -> Ticket:
        """
        Assign ticket to a user.

        Args:
            ticket_id: Ticket ID
            user_id: User ID to assign to
            assigned_by: User making the assignment

        Returns:
            Updated ticket

        Raises:
            RecordNotFoundError: If ticket not found
        """
        ticket = await self.get_ticket(ticket_id)
        ticket.assign_to_user(user_id, assigned_by)

        updated_ticket = await self.ticket_repository.update(ticket)
        return updated_ticket

    async def get_overdue_tickets(self) -> List[Ticket]:
        """
        Get all overdue tickets.

        Returns:
            List of overdue tickets
        """
        all_overdue = await self.ticket_repository.get_overdue_tickets()
        return [ticket for ticket in all_overdue if ticket.is_overdue()]

    async def get_tickets_by_category(
        self, category: str, status: Optional[TicketStatus] = None
    ) -> List[Ticket]:
        """
        Get tickets by category and optional status.

        Args:
            category: Ticket category
            status: Optional status filter

        Returns:
            List of matching tickets
        """
        tickets = await self.ticket_repository.list_all(
            category=category,
            status=status.value if status else None,
        )
        return tickets

    async def get_recent_tickets(
        self, days: int = 7, limit: int = 100
    ) -> List[Ticket]:
        """
        Get tickets created in the last N days.

        Args:
            days: Number of days to look back
            limit: Maximum number of tickets

        Returns:
            List of recent tickets
        """
        from datetime import timedelta

        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)

        tickets = await self.ticket_repository.get_tickets_created_between(
            start_date, end_date
        )

        return tickets[:limit]

    async def close_ticket(
        self,
        ticket_id: str,
        closed_by: str,
        resolution_notes: Optional[str] = None,
    ) -> Ticket:
        """
        Close a ticket.

        Args:
            ticket_id: Ticket ID
            closed_by: User closing the ticket
            resolution_notes: Optional resolution notes

        Returns:
            Closed ticket

        Raises:
            RecordNotFoundError: If ticket not found
        """
        ticket = await self.get_ticket(ticket_id)

        # Update to resolved first if not already
        if ticket.status != TicketStatus.RESOLVED:
            ticket.update_status(TicketStatus.RESOLVED, closed_by)

        # Then close
        ticket.update_status(TicketStatus.CLOSED, closed_by)

        # Add resolution notes to metadata
        if resolution_notes:
            ticket.metadata["resolution_notes"] = resolution_notes
            ticket.metadata["closed_by"] = closed_by
            ticket.metadata["closed_at"] = datetime.utcnow().isoformat()

        updated_ticket = await self.ticket_repository.update(ticket)
        return updated_ticket

    async def delete_ticket(self, ticket_id: str) -> bool:
        """
        Delete a ticket.

        Args:
            ticket_id: Ticket ID

        Returns:
            True if deleted

        Raises:
            RecordNotFoundError: If ticket not found
        """
        # Verify ticket exists
        await self.get_ticket(ticket_id)

        deleted = await self.ticket_repository.delete(ticket_id)
        return deleted
