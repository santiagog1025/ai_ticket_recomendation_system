"""
Ticket repository interface.

Abstract repository for ticket persistence operations.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional

from src.domain.entities.ticket import Ticket


class TicketRepository(ABC):
    """
    Abstract repository interface for Ticket entity.

    Defines the contract for ticket persistence operations.
    Implementations will be in the infrastructure layer.
    """

    @abstractmethod
    async def create(self, ticket: Ticket) -> Ticket:
        """
        Create a new ticket.

        Args:
            ticket: Ticket entity to create

        Returns:
            Created ticket with generated ID

        Raises:
            DatabaseError: If creation fails
        """
        pass

    @abstractmethod
    async def get_by_id(self, ticket_id: str) -> Optional[Ticket]:
        """
        Retrieve a ticket by ID.

        Args:
            ticket_id: Ticket ID

        Returns:
            Ticket entity if found, None otherwise

        Raises:
            DatabaseError: If retrieval fails
        """
        pass

    @abstractmethod
    async def update(self, ticket: Ticket) -> Ticket:
        """
        Update an existing ticket.

        Args:
            ticket: Ticket entity with updated data

        Returns:
            Updated ticket

        Raises:
            RecordNotFoundError: If ticket doesn't exist
            DatabaseError: If update fails
        """
        pass

    @abstractmethod
    async def delete(self, ticket_id: str) -> bool:
        """
        Delete a ticket.

        Args:
            ticket_id: Ticket ID

        Returns:
            True if deleted, False if not found

        Raises:
            DatabaseError: If deletion fails
        """
        pass

    @abstractmethod
    async def list_all(
        self,
        skip: int = 0,
        limit: int = 100,
        status: Optional[str] = None,
        category: Optional[str] = None,
    ) -> List[Ticket]:
        """
        List tickets with optional filtering.

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            status: Filter by status
            category: Filter by category

        Returns:
            List of tickets

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def get_by_notion_page_id(self, notion_page_id: str) -> Optional[Ticket]:
        """
        Get ticket by Notion page ID.

        Args:
            notion_page_id: Notion page ID

        Returns:
            Ticket if found, None otherwise

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def get_unprocessed_tickets(self, limit: int = 50) -> List[Ticket]:
        """
        Get tickets that haven't been processed by AI yet.

        Args:
            limit: Maximum number of tickets to return

        Returns:
            List of unprocessed tickets

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def get_overdue_tickets(self) -> List[Ticket]:
        """
        Get tickets that are overdue based on SLA.

        Returns:
            List of overdue tickets

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def count(
        self,
        status: Optional[str] = None,
        category: Optional[str] = None,
    ) -> int:
        """
        Count tickets with optional filtering.

        Args:
            status: Filter by status
            category: Filter by category

        Returns:
            Number of tickets

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def get_tickets_created_between(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> List[Ticket]:
        """
        Get tickets created within a date range.

        Args:
            start_date: Start of date range
            end_date: End of date range

        Returns:
            List of tickets

        Raises:
            DatabaseError: If query fails
        """
        pass
