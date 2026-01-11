"""
Integration tests for TicketRepository PostgreSQL implementation.

Tests the full database integration for ticket persistence.
"""

import pytest
from datetime import datetime

from src.core.constants import Priority, TicketStatus
from src.domain.entities.ticket import Ticket
from src.infrastructure.database.postgres import PostgresTicketRepository
from src.infrastructure.database.connection import get_db_session


@pytest.mark.asyncio
class TestTicketRepository:
    """Integration tests for PostgreSQL TicketRepository."""

    @pytest.fixture
    async def repository(self):
        """Create repository instance with test database session."""
        async for session in get_db_session():
            repo = PostgresTicketRepository(session)
            yield repo
            await session.rollback()  # Clean up after each test

    @pytest.fixture
    def sample_ticket(self):
        """Create a sample ticket for testing."""
        return Ticket(
            title="Test Ticket",
            description="This is a test ticket description",
            category="Technical",
            priority=Priority.MEDIUM,
            status=TicketStatus.OPEN,
            created_by="test_user",
            sla_response_time_hours=24,
        )

    async def test_create_ticket(self, repository, sample_ticket):
        """Test creating a new ticket."""
        created_ticket = await repository.create(sample_ticket)

        assert created_ticket.id == sample_ticket.id
        assert created_ticket.title == sample_ticket.title
        assert created_ticket.description == sample_ticket.description
        assert created_ticket.priority == Priority.MEDIUM
        assert created_ticket.status == TicketStatus.OPEN

    async def test_get_ticket_by_id(self, repository, sample_ticket):
        """Test retrieving a ticket by ID."""
        created_ticket = await repository.create(sample_ticket)

        retrieved_ticket = await repository.get_by_id(created_ticket.id)

        assert retrieved_ticket is not None
        assert retrieved_ticket.id == created_ticket.id
        assert retrieved_ticket.title == created_ticket.title

    async def test_get_nonexistent_ticket(self, repository):
        """Test retrieving a ticket that doesn't exist."""
        ticket = await repository.get_by_id("nonexistent_id")

        assert ticket is None

    async def test_update_ticket(self, repository, sample_ticket):
        """Test updating an existing ticket."""
        created_ticket = await repository.create(sample_ticket)

        # Update ticket
        created_ticket.update_priority(Priority.HIGH, "admin_user")
        updated_ticket = await repository.update(created_ticket)

        assert updated_ticket.priority == Priority.HIGH
        assert "priority_changes" in updated_ticket.metadata

    async def test_delete_ticket(self, repository, sample_ticket):
        """Test deleting a ticket."""
        created_ticket = await repository.create(sample_ticket)

        # Delete ticket
        deleted = await repository.delete(created_ticket.id)

        assert deleted is True

        # Verify deletion
        ticket = await repository.get_by_id(created_ticket.id)
        assert ticket is None

    async def test_list_all_tickets(self, repository, sample_ticket):
        """Test listing all tickets with pagination."""
        # Create multiple tickets
        for i in range(5):
            ticket = Ticket(
                title=f"Ticket {i}",
                description=f"Description {i}",
                category="Technical",
                priority=Priority.MEDIUM,
                status=TicketStatus.OPEN,
                created_by="test_user",
            )
            await repository.create(ticket)

        # List tickets
        tickets = await repository.list_all(skip=0, limit=10)

        assert len(tickets) >= 5

    async def test_filter_by_status(self, repository):
        """Test filtering tickets by status."""
        # Create tickets with different statuses
        open_ticket = Ticket(
            title="Open Ticket",
            description="Open",
            category="Technical",
            priority=Priority.MEDIUM,
            status=TicketStatus.OPEN,
            created_by="test_user",
        )
        closed_ticket = Ticket(
            title="Closed Ticket",
            description="Closed",
            category="Technical",
            priority=Priority.MEDIUM,
            status=TicketStatus.CLOSED,
            created_by="test_user",
        )

        await repository.create(open_ticket)
        await repository.create(closed_ticket)

        # Filter by status
        open_tickets = await repository.list_all(status=TicketStatus.OPEN.value)

        assert all(t.status == TicketStatus.OPEN for t in open_tickets)

    async def test_get_overdue_tickets(self, repository):
        """Test retrieving overdue tickets."""
        # Create an overdue ticket (created in the past with short SLA)
        from datetime import timedelta

        overdue_ticket = Ticket(
            title="Overdue Ticket",
            description="This ticket is overdue",
            category="Technical",
            priority=Priority.HIGH,
            status=TicketStatus.OPEN,
            created_by="test_user",
            sla_response_time_hours=1,
        )
        # Manually set created_at to the past
        overdue_ticket.created_at = datetime.utcnow() - timedelta(hours=3)

        await repository.create(overdue_ticket)

        # Get overdue tickets
        overdue_tickets = await repository.get_overdue_tickets()

        assert any(t.id == overdue_ticket.id for t in overdue_tickets)

    async def test_count_tickets(self, repository):
        """Test counting tickets."""
        # Create some tickets
        for i in range(3):
            ticket = Ticket(
                title=f"Ticket {i}",
                description=f"Description {i}",
                category="Technical",
                priority=Priority.MEDIUM,
                status=TicketStatus.OPEN,
                created_by="test_user",
            )
            await repository.create(ticket)

        count = await repository.count()

        assert count >= 3
