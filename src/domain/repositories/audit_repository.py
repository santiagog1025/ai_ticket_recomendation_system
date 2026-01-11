"""
Audit repository interface.

Abstract repository for audit event persistence operations.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional

from src.core.constants import AuditEventType, AuditSeverity
from src.domain.entities.audit_event import AuditEvent


class AuditRepository(ABC):
    """
    Abstract repository interface for AuditEvent entity.

    Defines the contract for audit log persistence operations.
    """

    @abstractmethod
    async def create(self, audit_event: AuditEvent) -> AuditEvent:
        """
        Create a new audit event.

        Args:
            audit_event: AuditEvent entity to create

        Returns:
            Created audit event with generated ID

        Raises:
            AuditLogWriteError: If creation fails
        """
        pass

    @abstractmethod
    async def get_by_id(self, event_id: str) -> Optional[AuditEvent]:
        """
        Retrieve an audit event by ID.

        Args:
            event_id: Event ID

        Returns:
            AuditEvent entity if found, None otherwise

        Raises:
            DatabaseError: If retrieval fails
        """
        pass

    @abstractmethod
    async def get_by_resource_id(
        self,
        resource_id: str,
        resource_type: Optional[str] = None,
    ) -> List[AuditEvent]:
        """
        Get all audit events for a specific resource.

        Args:
            resource_id: Resource ID (e.g., ticket ID)
            resource_type: Optional resource type filter

        Returns:
            List of audit events for the resource

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def get_by_trace_id(self, trace_id: str) -> List[AuditEvent]:
        """
        Get all audit events with a specific trace ID.

        Useful for tracing a complete request flow.

        Args:
            trace_id: Trace ID

        Returns:
            List of audit events with the trace ID

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def get_by_event_type(
        self,
        event_type: AuditEventType,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> List[AuditEvent]:
        """
        Get audit events by type within a date range.

        Args:
            event_type: Type of audit event
            start_date: Start of date range (optional)
            end_date: End of date range (optional)

        Returns:
            List of matching audit events

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def get_by_severity(
        self,
        severity: AuditSeverity,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> List[AuditEvent]:
        """
        Get audit events by severity within a date range.

        Args:
            severity: Event severity level
            start_date: Start of date range (optional)
            end_date: End of date range (optional)

        Returns:
            List of matching audit events

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def get_error_events(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> List[AuditEvent]:
        """
        Get error and critical audit events.

        Args:
            start_date: Start of date range (optional)
            end_date: End of date range (optional)

        Returns:
            List of error/critical events

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def get_recent_events(self, limit: int = 100) -> List[AuditEvent]:
        """
        Get most recent audit events.

        Args:
            limit: Maximum number of events to return

        Returns:
            List of recent audit events

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def get_events_between(
        self,
        start_date: datetime,
        end_date: datetime,
        event_type: Optional[AuditEventType] = None,
    ) -> List[AuditEvent]:
        """
        Get audit events within a date range.

        Args:
            start_date: Start of date range
            end_date: End of date range
            event_type: Optional event type filter

        Returns:
            List of audit events

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def count_by_type(
        self,
        event_type: AuditEventType,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> int:
        """
        Count audit events by type.

        Args:
            event_type: Type of audit event
            start_date: Start of date range (optional)
            end_date: End of date range (optional)

        Returns:
            Number of events

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def delete_old_events(self, before_date: datetime) -> int:
        """
        Delete audit events older than a specific date.

        Used for audit log retention policies.

        Args:
            before_date: Delete events before this date

        Returns:
            Number of events deleted

        Raises:
            DatabaseError: If deletion fails
        """
        pass
