"""
Pytest configuration for integration tests.

Provides test fixtures and database setup/teardown.
"""

import pytest
import asyncio
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from motor.motor_asyncio import AsyncIOMotorClient

from src.core.config import get_settings
from src.infrastructure.database.postgres.models import Base


@pytest.fixture(scope="session")
def event_loop():
    """Create an event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def test_db_engine():
    """
    Create a test database engine.

    Uses a separate test database to avoid affecting production data.
    """
    settings = get_settings()

    # Create test database URL
    test_db_url = settings.POSTGRES_DATABASE_URL.replace(
        f"/{settings.POSTGRES_DB}",
        "/test_ai_ticket_intelligence"
    )

    engine = create_async_engine(
        test_db_url,
        echo=False,
        pool_pre_ping=True,
    )

    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    # Drop all tables after tests
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest.fixture
async def test_db_session(test_db_engine) -> AsyncGenerator[AsyncSession, None]:
    """
    Create a test database session.

    Each test gets a fresh session with automatic rollback.
    """
    session_maker = async_sessionmaker(
        test_db_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with session_maker() as session:
        yield session
        await session.rollback()


@pytest.fixture(scope="session")
async def test_mongo_client():
    """
    Create a test MongoDB client.

    Uses a separate test database.
    """
    settings = get_settings()

    client = AsyncIOMotorClient(
        settings.MONGODB_URL,
        serverSelectionTimeoutMS=5000,
    )

    yield client

    # Cleanup: drop test database
    test_db = client["test_ai_ticket_intelligence_audit"]
    await test_db.client.drop_database("test_ai_ticket_intelligence_audit")

    client.close()


@pytest.fixture
async def test_mongo_db(test_mongo_client):
    """
    Create a test MongoDB database.

    Each test gets access to a clean database.
    """
    db = test_mongo_client["test_ai_ticket_intelligence_audit"]

    yield db

    # Cleanup: clear all collections after test
    collection_names = await db.list_collection_names()
    for collection_name in collection_names:
        await db[collection_name].delete_many({})
