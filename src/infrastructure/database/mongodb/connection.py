"""
MongoDB database connection and session management.

Provides MongoDB client and database access.
"""

from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo.errors import ConnectionFailure

from src.core.config import get_settings
from src.core.exceptions import DatabaseConnectionError
from src.core.logging_config import get_logger

logger = get_logger(__name__)

# Global MongoDB client
_mongo_client: Optional[AsyncIOMotorClient] = None
_mongo_db: Optional[AsyncIOMotorDatabase] = None


def get_mongo_client() -> AsyncIOMotorClient:
    """
    Get MongoDB client instance.

    Returns:
        AsyncIOMotorClient instance

    Raises:
        DatabaseConnectionError: If client initialization fails
    """
    global _mongo_client

    if _mongo_client is None:
        settings = get_settings()
        try:
            _mongo_client = AsyncIOMotorClient(
                settings.MONGODB_URL,
                serverSelectionTimeoutMS=5000,
                maxPoolSize=50,
                minPoolSize=10,
            )
            logger.info("MongoDB client initialized", url=settings.MONGODB_URL)

        except Exception as e:
            logger.error("Failed to initialize MongoDB client", error=str(e))
            raise DatabaseConnectionError(f"MongoDB connection failed: {str(e)}") from e

    return _mongo_client


def get_mongo_database() -> AsyncIOMotorDatabase:
    """
    Get MongoDB database instance.

    Returns:
        AsyncIOMotorDatabase instance

    Raises:
        DatabaseConnectionError: If database access fails
    """
    global _mongo_db

    if _mongo_db is None:
        settings = get_settings()
        client = get_mongo_client()
        _mongo_db = client[settings.MONGODB_DB]
        logger.info("MongoDB database initialized", database=settings.MONGODB_DB)

    return _mongo_db


async def check_mongo_connection() -> bool:
    """
    Check MongoDB connection health.

    Returns:
        True if connection is healthy

    Raises:
        DatabaseConnectionError: If connection check fails
    """
    try:
        client = get_mongo_client()
        await client.admin.command('ping')
        logger.debug("MongoDB connection healthy")
        return True

    except ConnectionFailure as e:
        logger.error("MongoDB connection check failed", error=str(e))
        raise DatabaseConnectionError(f"MongoDB connection unhealthy: {str(e)}") from e


async def close_mongo_connection() -> None:
    """Close MongoDB connection."""
    global _mongo_client, _mongo_db

    if _mongo_client is not None:
        _mongo_client.close()
        _mongo_client = None
        _mongo_db = None
        logger.info("MongoDB connection closed")


async def init_mongo_indexes() -> None:
    """
    Initialize MongoDB indexes for audit events collection.

    Creates indexes for efficient querying.
    """
    try:
        db = get_mongo_database()
        audit_collection = db['audit_events']

        # Create indexes for common query patterns
        await audit_collection.create_index("timestamp", name="idx_timestamp")
        await audit_collection.create_index("event_type", name="idx_event_type")
        await audit_collection.create_index("resource_id", name="idx_resource_id")
        await audit_collection.create_index(
            [("resource_id", 1), ("resource_type", 1)],
            name="idx_resource_id_type"
        )
        await audit_collection.create_index("trace_id", name="idx_trace_id")
        await audit_collection.create_index("severity", name="idx_severity")
        await audit_collection.create_index("status", name="idx_status")
        await audit_collection.create_index(
            [("timestamp", -1), ("severity", 1)],
            name="idx_timestamp_severity"
        )

        # TTL index for automatic cleanup of old audit events (optional)
        # Uncomment to auto-delete events older than 90 days
        # await audit_collection.create_index(
        #     "timestamp",
        #     name="idx_timestamp_ttl",
        #     expireAfterSeconds=7776000  # 90 days
        # )

        logger.info("MongoDB indexes initialized")

    except Exception as e:
        logger.error("Failed to initialize MongoDB indexes", error=str(e))
        raise DatabaseConnectionError(f"Failed to initialize indexes: {str(e)}") from e
