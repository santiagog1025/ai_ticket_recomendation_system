"""
PostgreSQL implementation of TicketRepository.

Concrete implementation using SQLAlchemy for PostgreSQL persistence.
"""

from datetime import datetime
from typing import List, Optional

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.constants import Priority, TicketStatus
from src.core.exceptions import DatabaseError, RecordNotFoundError
from src.core.logging_config import get_logger
from src.domain.entities.ticket import Ticket
from src.domain.repositories.ticket_repository import TicketRepository
from src.infrastructure.database.postgres.models import TicketModel

logger = get_logger(__name__)


class PostgresTicketRepository(TicketRepository):
    """
    PostgreSQL implementation of TicketRepository.

    Uses SQLAlchemy ORM for database operations.
    """

    def __init__(self, session: AsyncSession):
        """
        Initialize repository with database session.

        Args:
            session: SQLAlchemy async session
        """
        self.session = session

    def _model_to_entity(self, model: TicketModel) -> Ticket:
        """
        Convert SQLAlchemy model to domain entity.

        Args:
            model: TicketModel instance

        Returns:
            Ticket domain entity
        """
        return Ticket(
            id=model.id,
            title=model.title,
            description=model.description,
            category=model.category,
            priority=Priority(model.priority),
            status=TicketStatus(model.status),
            created_by=model.created_by,
            created_at=model.created_at,
            updated_at=model.updated_at,
            sla_response_time_hours=model.sla_response_time_hours,
            assigned_team=model.assigned_team,
            assigned_to=model.assigned_to,
            resolved_at=model.resolved_at,
            closed_at=model.closed_at,
            notion_page_id=model.notion_page_id,
            metadata=model.metadata or {},
            tags=model.tags or [],
        )

    def _entity_to_model(self, entity: Ticket) -> TicketModel:
        """
        Convert domain entity to SQLAlchemy model.

        Args:
            entity: Ticket domain entity

        Returns:
            TicketModel instance
        """
        return TicketModel(
            id=entity.id,
            title=entity.title,
            description=entity.description,
            category=entity.category,
            priority=entity.priority.value,
            status=entity.status.value,
            created_by=entity.created_by,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
            sla_response_time_hours=entity.sla_response_time_hours,
            assigned_team=entity.assigned_team,
            assigned_to=entity.assigned_to,
            resolved_at=entity.resolved_at,
            closed_at=entity.closed_at,
            notion_page_id=entity.notion_page_id,
            metadata=entity.metadata,
            tags=entity.tags,
        )

    async def create(self, ticket: Ticket) -> Ticket:
        """Create a new ticket."""
        try:
            model = self._entity_to_model(ticket)
            self.session.add(model)
            await self.session.flush()
            await self.session.refresh(model)

            logger.info("Ticket created", ticket_id=model.id, category=model.category)
            return self._model_to_entity(model)

        except Exception as e:
            logger.error("Failed to create ticket", error=str(e))
            raise DatabaseError(f"Failed to create ticket: {str(e)}") from e

    async def get_by_id(self, ticket_id: str) -> Optional[Ticket]:
        """Retrieve a ticket by ID."""
        try:
            stmt = select(TicketModel).where(TicketModel.id == ticket_id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            if model:
                return self._model_to_entity(model)
            return None

        except Exception as e:
            logger.error("Failed to get ticket by ID", ticket_id=ticket_id, error=str(e))
            raise DatabaseError(f"Failed to get ticket: {str(e)}") from e

    async def update(self, ticket: Ticket) -> Ticket:
        """Update an existing ticket."""
        try:
            stmt = select(TicketModel).where(TicketModel.id == ticket.id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            if not model:
                raise RecordNotFoundError(f"Ticket not found: {ticket.id}")

            # Update fields
            model.title = ticket.title
            model.description = ticket.description
            model.category = ticket.category
            model.priority = ticket.priority.value
            model.status = ticket.status.value
            model.updated_at = ticket.updated_at
            model.sla_response_time_hours = ticket.sla_response_time_hours
            model.assigned_team = ticket.assigned_team
            model.assigned_to = ticket.assigned_to
            model.resolved_at = ticket.resolved_at
            model.closed_at = ticket.closed_at
            model.notion_page_id = ticket.notion_page_id
            model.metadata = ticket.metadata
            model.tags = ticket.tags

            await self.session.flush()
            await self.session.refresh(model)

            logger.info("Ticket updated", ticket_id=model.id)
            return self._model_to_entity(model)

        except RecordNotFoundError:
            raise
        except Exception as e:
            logger.error("Failed to update ticket", ticket_id=ticket.id, error=str(e))
            raise DatabaseError(f"Failed to update ticket: {str(e)}") from e

    async def delete(self, ticket_id: str) -> bool:
        """Delete a ticket."""
        try:
            stmt = select(TicketModel).where(TicketModel.id == ticket_id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            if not model:
                return False

            await self.session.delete(model)
            await self.session.flush()

            logger.info("Ticket deleted", ticket_id=ticket_id)
            return True

        except Exception as e:
            logger.error("Failed to delete ticket", ticket_id=ticket_id, error=str(e))
            raise DatabaseError(f"Failed to delete ticket: {str(e)}") from e

    async def list_all(
        self,
        skip: int = 0,
        limit: int = 100,
        status: Optional[str] = None,
        category: Optional[str] = None,
    ) -> List[Ticket]:
        """List tickets with optional filtering."""
        try:
            stmt = select(TicketModel)

            # Apply filters
            filters = []
            if status:
                filters.append(TicketModel.status == status)
            if category:
                filters.append(TicketModel.category == category)

            if filters:
                stmt = stmt.where(and_(*filters))

            # Apply pagination
            stmt = stmt.offset(skip).limit(limit).order_by(TicketModel.created_at.desc())

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            logger.error("Failed to list tickets", error=str(e))
            raise DatabaseError(f"Failed to list tickets: {str(e)}") from e

    async def get_by_notion_page_id(self, notion_page_id: str) -> Optional[Ticket]:
        """Get ticket by Notion page ID."""
        try:
            stmt = select(TicketModel).where(TicketModel.notion_page_id == notion_page_id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            if model:
                return self._model_to_entity(model)
            return None

        except Exception as e:
            logger.error("Failed to get ticket by Notion page ID", notion_page_id=notion_page_id, error=str(e))
            raise DatabaseError(f"Failed to get ticket: {str(e)}") from e

    async def get_unprocessed_tickets(self, limit: int = 50) -> List[Ticket]:
        """Get tickets that haven't been processed by AI yet."""
        try:
            # Tickets are considered unprocessed if they have no recommendations
            from src.infrastructure.database.postgres.models import RecommendationModel

            stmt = (
                select(TicketModel)
                .outerjoin(RecommendationModel, TicketModel.id == RecommendationModel.ticket_id)
                .where(RecommendationModel.id.is_(None))
                .where(TicketModel.status != TicketStatus.CLOSED.value)
                .limit(limit)
                .order_by(TicketModel.created_at.asc())
            )

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            logger.error("Failed to get unprocessed tickets", error=str(e))
            raise DatabaseError(f"Failed to get unprocessed tickets: {str(e)}") from e

    async def get_overdue_tickets(self) -> List[Ticket]:
        """Get tickets that are overdue based on SLA."""
        try:
            # Get all open tickets with SLA
            stmt = (
                select(TicketModel)
                .where(TicketModel.status.in_([TicketStatus.OPEN.value, TicketStatus.IN_PROGRESS.value]))
                .where(TicketModel.sla_response_time_hours.isnot(None))
                .order_by(TicketModel.created_at.asc())
            )

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            # Filter overdue tickets in Python (more complex time calculations)
            tickets = [self._model_to_entity(model) for model in models]
            overdue_tickets = [ticket for ticket in tickets if ticket.is_overdue()]

            return overdue_tickets

        except Exception as e:
            logger.error("Failed to get overdue tickets", error=str(e))
            raise DatabaseError(f"Failed to get overdue tickets: {str(e)}") from e

    async def count(
        self,
        status: Optional[str] = None,
        category: Optional[str] = None,
    ) -> int:
        """Count tickets with optional filtering."""
        try:
            from sqlalchemy import func

            stmt = select(func.count(TicketModel.id))

            # Apply filters
            filters = []
            if status:
                filters.append(TicketModel.status == status)
            if category:
                filters.append(TicketModel.category == category)

            if filters:
                stmt = stmt.where(and_(*filters))

            result = await self.session.execute(stmt)
            count = result.scalar_one()

            return count

        except Exception as e:
            logger.error("Failed to count tickets", error=str(e))
            raise DatabaseError(f"Failed to count tickets: {str(e)}") from e

    async def get_tickets_created_between(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> List[Ticket]:
        """Get tickets created within a date range."""
        try:
            stmt = (
                select(TicketModel)
                .where(and_(TicketModel.created_at >= start_date, TicketModel.created_at <= end_date))
                .order_by(TicketModel.created_at.desc())
            )

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            logger.error("Failed to get tickets by date range", error=str(e))
            raise DatabaseError(f"Failed to get tickets by date range: {str(e)}") from e
