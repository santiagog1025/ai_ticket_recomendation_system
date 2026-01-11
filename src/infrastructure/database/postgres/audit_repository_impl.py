"""
PostgreSQL implementation of AuditRepository.

Concrete implementation using SQLAlchemy for PostgreSQL persistence.
"""

from datetime import datetime
from typing import List, Optional

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.constants import AuditEventType, AuditSeverity
from src.core.exceptions import DatabaseError
from src.core.logging_config import get_logger
from src.domain.entities.audit_event import AuditEvent
from src.domain.repositories.audit_repository import AuditRepository
from src.infrastructure.database.postgres.models import AuditEventModel

logger = get_logger(__name__)


class PostgresAuditRepository(AuditRepository):
    """
    PostgreSQL implementation of AuditRepository.

    Uses SQLAlchemy ORM for database operations.
    """

    def __init__(self, session: AsyncSession):
        """
        Initialize repository with database session.

        Args:
            session: SQLAlchemy async session
        """
        self.session = session

    def _model_to_entity(self, model: AuditEventModel) -> AuditEvent:
        """
        Convert SQLAlchemy model to domain entity.

        Args:
            model: AuditEventModel instance

        Returns:
            AuditEvent domain entity
        """
        return AuditEvent(
            id=model.id,
            event_type=AuditEventType(model.event_type),
            timestamp=model.timestamp,
            resource_id=model.resource_id,
            resource_type=model.resource_type,
            action=model.action,
            status=model.status,
            severity=AuditSeverity(model.severity),
            user_id=model.user_id,
            changes=model.changes or {},
            context=model.context or {},
            error_message=model.error_message,
            trace_id=model.trace_id,
            parent_event_id=model.parent_event_id,
            metadata=model.metadata or {},
        )

    def _entity_to_model(self, entity: AuditEvent) -> AuditEventModel:
        """
        Convert domain entity to SQLAlchemy model.

        Args:
            entity: AuditEvent domain entity

        Returns:
            AuditEventModel instance
        """
        return AuditEventModel(
            id=entity.id,
            event_type=entity.event_type.value,
            timestamp=entity.timestamp,
            resource_id=entity.resource_id,
            resource_type=entity.resource_type,
            action=entity.action,
            status=entity.status,
            severity=entity.severity.value,
            user_id=entity.user_id,
            changes=entity.changes,
            context=entity.context,
            error_message=entity.error_message,
            trace_id=entity.trace_id,
            parent_event_id=entity.parent_event_id,
            metadata=entity.metadata,
        )

    async def create(self, audit_event: AuditEvent) -> AuditEvent:
        """Create a new audit event."""
        try:
            model = self._entity_to_model(audit_event)
            self.session.add(model)
            await self.session.flush()
            await self.session.refresh(model)

            logger.debug(
                "Audit event created",
                event_id=model.id,
                event_type=model.event_type,
                resource_id=model.resource_id,
            )
            return self._model_to_entity(model)

        except Exception as e:
            logger.error("Failed to create audit event", error=str(e))
            raise DatabaseError(f"Failed to create audit event: {str(e)}") from e

    async def get_by_id(self, event_id: str) -> Optional[AuditEvent]:
        """Retrieve an audit event by ID."""
        try:
            stmt = select(AuditEventModel).where(AuditEventModel.id == event_id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            if model:
                return self._model_to_entity(model)
            return None

        except Exception as e:
            logger.error("Failed to get audit event by ID", event_id=event_id, error=str(e))
            raise DatabaseError(f"Failed to get audit event: {str(e)}") from e

    async def get_by_resource_id(
        self,
        resource_id: str,
        resource_type: Optional[str] = None,
    ) -> List[AuditEvent]:
        """Get all audit events for a specific resource."""
        try:
            stmt = select(AuditEventModel).where(AuditEventModel.resource_id == resource_id)

            if resource_type:
                stmt = stmt.where(AuditEventModel.resource_type == resource_type)

            stmt = stmt.order_by(AuditEventModel.timestamp.desc())

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            logger.error("Failed to get audit events by resource ID", resource_id=resource_id, error=str(e))
            raise DatabaseError(f"Failed to get audit events: {str(e)}") from e

    async def get_by_trace_id(self, trace_id: str) -> List[AuditEvent]:
        """Get all audit events with a specific trace ID."""
        try:
            stmt = (
                select(AuditEventModel)
                .where(AuditEventModel.trace_id == trace_id)
                .order_by(AuditEventModel.timestamp.asc())
            )

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            logger.error("Failed to get audit events by trace ID", trace_id=trace_id, error=str(e))
            raise DatabaseError(f"Failed to get audit events: {str(e)}") from e

    async def get_by_event_type(
        self,
        event_type: AuditEventType,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> List[AuditEvent]:
        """Get audit events by type within a date range."""
        try:
            stmt = select(AuditEventModel).where(AuditEventModel.event_type == event_type.value)

            filters = []
            if start_date:
                filters.append(AuditEventModel.timestamp >= start_date)
            if end_date:
                filters.append(AuditEventModel.timestamp <= end_date)

            if filters:
                stmt = stmt.where(and_(*filters))

            stmt = stmt.order_by(AuditEventModel.timestamp.desc())

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            logger.error("Failed to get audit events by type", event_type=event_type.value, error=str(e))
            raise DatabaseError(f"Failed to get audit events: {str(e)}") from e

    async def get_by_severity(
        self,
        severity: AuditSeverity,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> List[AuditEvent]:
        """Get audit events by severity within a date range."""
        try:
            stmt = select(AuditEventModel).where(AuditEventModel.severity == severity.value)

            filters = []
            if start_date:
                filters.append(AuditEventModel.timestamp >= start_date)
            if end_date:
                filters.append(AuditEventModel.timestamp <= end_date)

            if filters:
                stmt = stmt.where(and_(*filters))

            stmt = stmt.order_by(AuditEventModel.timestamp.desc())

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            logger.error("Failed to get audit events by severity", severity=severity.value, error=str(e))
            raise DatabaseError(f"Failed to get audit events: {str(e)}") from e

    async def get_error_events(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> List[AuditEvent]:
        """Get error and critical audit events."""
        try:
            stmt = select(AuditEventModel).where(
                AuditEventModel.severity.in_([AuditSeverity.ERROR.value, AuditSeverity.CRITICAL.value])
            )

            filters = []
            if start_date:
                filters.append(AuditEventModel.timestamp >= start_date)
            if end_date:
                filters.append(AuditEventModel.timestamp <= end_date)

            if filters:
                stmt = stmt.where(and_(*filters))

            stmt = stmt.order_by(AuditEventModel.timestamp.desc())

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            logger.error("Failed to get error audit events", error=str(e))
            raise DatabaseError(f"Failed to get error events: {str(e)}") from e

    async def get_recent_events(self, limit: int = 100) -> List[AuditEvent]:
        """Get most recent audit events."""
        try:
            stmt = select(AuditEventModel).order_by(AuditEventModel.timestamp.desc()).limit(limit)

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            logger.error("Failed to get recent audit events", error=str(e))
            raise DatabaseError(f"Failed to get recent events: {str(e)}") from e

    async def get_events_between(
        self,
        start_date: datetime,
        end_date: datetime,
        event_type: Optional[AuditEventType] = None,
    ) -> List[AuditEvent]:
        """Get audit events within a date range."""
        try:
            stmt = select(AuditEventModel).where(
                and_(AuditEventModel.timestamp >= start_date, AuditEventModel.timestamp <= end_date)
            )

            if event_type:
                stmt = stmt.where(AuditEventModel.event_type == event_type.value)

            stmt = stmt.order_by(AuditEventModel.timestamp.desc())

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            logger.error("Failed to get audit events by date range", error=str(e))
            raise DatabaseError(f"Failed to get audit events: {str(e)}") from e

    async def count_by_type(
        self,
        event_type: AuditEventType,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> int:
        """Count audit events by type."""
        try:
            from sqlalchemy import func

            stmt = select(func.count(AuditEventModel.id)).where(AuditEventModel.event_type == event_type.value)

            filters = []
            if start_date:
                filters.append(AuditEventModel.timestamp >= start_date)
            if end_date:
                filters.append(AuditEventModel.timestamp <= end_date)

            if filters:
                stmt = stmt.where(and_(*filters))

            result = await self.session.execute(stmt)
            count = result.scalar_one()

            return count

        except Exception as e:
            logger.error("Failed to count audit events by type", event_type=event_type.value, error=str(e))
            raise DatabaseError(f"Failed to count audit events: {str(e)}") from e

    async def delete_old_events(self, before_date: datetime) -> int:
        """Delete audit events older than a specific date."""
        try:
            from sqlalchemy import delete, func

            # Count events to be deleted
            count_stmt = select(func.count(AuditEventModel.id)).where(AuditEventModel.timestamp < before_date)
            count_result = await self.session.execute(count_stmt)
            count = count_result.scalar_one()

            # Delete events
            delete_stmt = delete(AuditEventModel).where(AuditEventModel.timestamp < before_date)
            await self.session.execute(delete_stmt)
            await self.session.flush()

            logger.info("Old audit events deleted", count=count, before_date=before_date.isoformat())
            return count

        except Exception as e:
            logger.error("Failed to delete old audit events", error=str(e))
            raise DatabaseError(f"Failed to delete old events: {str(e)}") from e
