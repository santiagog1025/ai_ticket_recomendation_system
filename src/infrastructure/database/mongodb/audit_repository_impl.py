"""
MongoDB implementation of AuditRepository.

Concrete implementation using MongoDB for audit event storage.
MongoDB is ideal for audit logs due to its flexible schema and efficient write performance.
"""

from datetime import datetime
from typing import List, Optional

from motor.motor_asyncio import AsyncIOMotorDatabase

from src.core.constants import AuditEventType, AuditSeverity
from src.core.exceptions import DatabaseError
from src.core.logging_config import get_logger
from src.domain.entities.audit_event import AuditEvent
from src.domain.repositories.audit_repository import AuditRepository

logger = get_logger(__name__)


class MongoAuditRepository(AuditRepository):
    """
    MongoDB implementation of AuditRepository.

    Uses MongoDB for flexible, high-performance audit log storage.
    """

    def __init__(self, database: AsyncIOMotorDatabase):
        """
        Initialize repository with MongoDB database.

        Args:
            database: Motor AsyncIOMotorDatabase instance
        """
        self.db = database
        self.collection = database['audit_events']

    def _entity_to_document(self, entity: AuditEvent) -> dict:
        """
        Convert domain entity to MongoDB document.

        Args:
            entity: AuditEvent domain entity

        Returns:
            MongoDB document dict
        """
        return {
            "_id": entity.id,
            "event_type": entity.event_type.value,
            "timestamp": entity.timestamp,
            "resource_id": entity.resource_id,
            "resource_type": entity.resource_type,
            "action": entity.action,
            "status": entity.status,
            "severity": entity.severity.value,
            "user_id": entity.user_id,
            "changes": entity.changes,
            "context": entity.context,
            "error_message": entity.error_message,
            "trace_id": entity.trace_id,
            "parent_event_id": entity.parent_event_id,
            "metadata": entity.metadata,
        }

    def _document_to_entity(self, document: dict) -> AuditEvent:
        """
        Convert MongoDB document to domain entity.

        Args:
            document: MongoDB document dict

        Returns:
            AuditEvent domain entity
        """
        return AuditEvent(
            id=document["_id"],
            event_type=AuditEventType(document["event_type"]),
            timestamp=document["timestamp"],
            resource_id=document["resource_id"],
            resource_type=document["resource_type"],
            action=document["action"],
            status=document["status"],
            severity=AuditSeverity(document["severity"]),
            user_id=document.get("user_id"),
            changes=document.get("changes", {}),
            context=document.get("context", {}),
            error_message=document.get("error_message"),
            trace_id=document.get("trace_id"),
            parent_event_id=document.get("parent_event_id"),
            metadata=document.get("metadata", {}),
        )

    async def create(self, audit_event: AuditEvent) -> AuditEvent:
        """Create a new audit event."""
        try:
            document = self._entity_to_document(audit_event)
            await self.collection.insert_one(document)

            logger.debug(
                "Audit event created in MongoDB",
                event_id=audit_event.id,
                event_type=audit_event.event_type.value,
            )
            return audit_event

        except Exception as e:
            logger.error("Failed to create audit event in MongoDB", error=str(e))
            raise DatabaseError(f"Failed to create audit event: {str(e)}") from e

    async def get_by_id(self, event_id: str) -> Optional[AuditEvent]:
        """Retrieve an audit event by ID."""
        try:
            document = await self.collection.find_one({"_id": event_id})

            if document:
                return self._document_to_entity(document)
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
            query = {"resource_id": resource_id}
            if resource_type:
                query["resource_type"] = resource_type

            cursor = self.collection.find(query).sort("timestamp", -1)
            documents = await cursor.to_list(length=None)

            return [self._document_to_entity(doc) for doc in documents]

        except Exception as e:
            logger.error("Failed to get audit events by resource ID", resource_id=resource_id, error=str(e))
            raise DatabaseError(f"Failed to get audit events: {str(e)}") from e

    async def get_by_trace_id(self, trace_id: str) -> List[AuditEvent]:
        """Get all audit events with a specific trace ID."""
        try:
            cursor = self.collection.find({"trace_id": trace_id}).sort("timestamp", 1)
            documents = await cursor.to_list(length=None)

            return [self._document_to_entity(doc) for doc in documents]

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
            query = {"event_type": event_type.value}

            if start_date or end_date:
                timestamp_query = {}
                if start_date:
                    timestamp_query["$gte"] = start_date
                if end_date:
                    timestamp_query["$lte"] = end_date
                query["timestamp"] = timestamp_query

            cursor = self.collection.find(query).sort("timestamp", -1)
            documents = await cursor.to_list(length=None)

            return [self._document_to_entity(doc) for doc in documents]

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
            query = {"severity": severity.value}

            if start_date or end_date:
                timestamp_query = {}
                if start_date:
                    timestamp_query["$gte"] = start_date
                if end_date:
                    timestamp_query["$lte"] = end_date
                query["timestamp"] = timestamp_query

            cursor = self.collection.find(query).sort("timestamp", -1)
            documents = await cursor.to_list(length=None)

            return [self._document_to_entity(doc) for doc in documents]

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
            query = {"severity": {"$in": [AuditSeverity.ERROR.value, AuditSeverity.CRITICAL.value]}}

            if start_date or end_date:
                timestamp_query = {}
                if start_date:
                    timestamp_query["$gte"] = start_date
                if end_date:
                    timestamp_query["$lte"] = end_date
                query["timestamp"] = timestamp_query

            cursor = self.collection.find(query).sort("timestamp", -1)
            documents = await cursor.to_list(length=None)

            return [self._document_to_entity(doc) for doc in documents]

        except Exception as e:
            logger.error("Failed to get error audit events", error=str(e))
            raise DatabaseError(f"Failed to get error events: {str(e)}") from e

    async def get_recent_events(self, limit: int = 100) -> List[AuditEvent]:
        """Get most recent audit events."""
        try:
            cursor = self.collection.find().sort("timestamp", -1).limit(limit)
            documents = await cursor.to_list(length=limit)

            return [self._document_to_entity(doc) for doc in documents]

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
            query = {"timestamp": {"$gte": start_date, "$lte": end_date}}

            if event_type:
                query["event_type"] = event_type.value

            cursor = self.collection.find(query).sort("timestamp", -1)
            documents = await cursor.to_list(length=None)

            return [self._document_to_entity(doc) for doc in documents]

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
            query = {"event_type": event_type.value}

            if start_date or end_date:
                timestamp_query = {}
                if start_date:
                    timestamp_query["$gte"] = start_date
                if end_date:
                    timestamp_query["$lte"] = end_date
                query["timestamp"] = timestamp_query

            count = await self.collection.count_documents(query)
            return count

        except Exception as e:
            logger.error("Failed to count audit events by type", event_type=event_type.value, error=str(e))
            raise DatabaseError(f"Failed to count audit events: {str(e)}") from e

    async def delete_old_events(self, before_date: datetime) -> int:
        """Delete audit events older than a specific date."""
        try:
            result = await self.collection.delete_many({"timestamp": {"$lt": before_date}})
            count = result.deleted_count

            logger.info("Old audit events deleted from MongoDB", count=count, before_date=before_date.isoformat())
            return count

        except Exception as e:
            logger.error("Failed to delete old audit events", error=str(e))
            raise DatabaseError(f"Failed to delete old events: {str(e)}") from e
