"""
MongoDB database infrastructure.

Exports MongoDB connection utilities and repository implementations.
"""

from src.infrastructure.database.mongodb.audit_repository_impl import (
    MongoAuditRepository,
)
from src.infrastructure.database.mongodb.connection import (
    check_mongo_connection,
    close_mongo_connection,
    get_mongo_client,
    get_mongo_database,
    init_mongo_indexes,
)

__all__ = [
    # Connection utilities
    "get_mongo_client",
    "get_mongo_database",
    "check_mongo_connection",
    "close_mongo_connection",
    "init_mongo_indexes",
    # Repository implementations
    "MongoAuditRepository",
]
