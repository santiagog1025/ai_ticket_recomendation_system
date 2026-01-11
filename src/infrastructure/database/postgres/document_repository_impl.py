"""
PostgreSQL implementation of DocumentRepository.

Concrete implementation using SQLAlchemy for PostgreSQL persistence.
"""

from datetime import datetime
from typing import List, Optional

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import DatabaseError, RecordNotFoundError
from src.core.logging_config import get_logger
from src.domain.entities.document import PolicyDocument
from src.domain.repositories.document_repository import DocumentRepository
from src.infrastructure.database.postgres.models import DocumentModel

logger = get_logger(__name__)


class PostgresDocumentRepository(DocumentRepository):
    """
    PostgreSQL implementation of DocumentRepository.

    Uses SQLAlchemy ORM for database operations.
    """

    def __init__(self, session: AsyncSession):
        """
        Initialize repository with database session.

        Args:
            session: SQLAlchemy async session
        """
        self.session = session

    def _model_to_entity(self, model: DocumentModel) -> PolicyDocument:
        """
        Convert SQLAlchemy model to domain entity.

        Args:
            model: DocumentModel instance

        Returns:
            PolicyDocument domain entity
        """
        return PolicyDocument(
            id=model.id,
            title=model.title,
            content=model.content,
            category=model.category,
            version=model.version,
            created_at=model.created_at,
            updated_at=model.updated_at,
            effective_date=model.effective_date,
            expiry_date=model.expiry_date,
            author=model.author,
            approved_by=model.approved_by,
            notion_page_id=model.notion_page_id,
            indexed=model.indexed,
            indexed_at=model.indexed_at,
            chunk_count=model.chunk_count,
            metadata=model.metadata or {},
            tags=model.tags or [],
        )

    def _entity_to_model(self, entity: PolicyDocument) -> DocumentModel:
        """
        Convert domain entity to SQLAlchemy model.

        Args:
            entity: PolicyDocument domain entity

        Returns:
            DocumentModel instance
        """
        return DocumentModel(
            id=entity.id,
            title=entity.title,
            content=entity.content,
            category=entity.category,
            version=entity.version,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
            effective_date=entity.effective_date,
            expiry_date=entity.expiry_date,
            author=entity.author,
            approved_by=entity.approved_by,
            notion_page_id=entity.notion_page_id,
            indexed=entity.indexed,
            indexed_at=entity.indexed_at,
            chunk_count=entity.chunk_count,
            metadata=entity.metadata,
            tags=entity.tags,
        )

    async def create(self, document: PolicyDocument) -> PolicyDocument:
        """Create a new policy document."""
        try:
            model = self._entity_to_model(document)
            self.session.add(model)
            await self.session.flush()
            await self.session.refresh(model)

            logger.info("Document created", document_id=model.id, title=model.title)
            return self._model_to_entity(model)

        except Exception as e:
            logger.error("Failed to create document", error=str(e))
            raise DatabaseError(f"Failed to create document: {str(e)}") from e

    async def get_by_id(self, document_id: str) -> Optional[PolicyDocument]:
        """Retrieve a document by ID."""
        try:
            stmt = select(DocumentModel).where(DocumentModel.id == document_id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            if model:
                return self._model_to_entity(model)
            return None

        except Exception as e:
            logger.error("Failed to get document by ID", document_id=document_id, error=str(e))
            raise DatabaseError(f"Failed to get document: {str(e)}") from e

    async def update(self, document: PolicyDocument) -> PolicyDocument:
        """Update an existing document."""
        try:
            stmt = select(DocumentModel).where(DocumentModel.id == document.id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            if not model:
                raise RecordNotFoundError(f"Document not found: {document.id}")

            # Update fields
            model.title = document.title
            model.content = document.content
            model.category = document.category
            model.version = document.version
            model.updated_at = document.updated_at
            model.effective_date = document.effective_date
            model.expiry_date = document.expiry_date
            model.author = document.author
            model.approved_by = document.approved_by
            model.notion_page_id = document.notion_page_id
            model.indexed = document.indexed
            model.indexed_at = document.indexed_at
            model.chunk_count = document.chunk_count
            model.metadata = document.metadata
            model.tags = document.tags

            await self.session.flush()
            await self.session.refresh(model)

            logger.info("Document updated", document_id=model.id)
            return self._model_to_entity(model)

        except RecordNotFoundError:
            raise
        except Exception as e:
            logger.error("Failed to update document", document_id=document.id, error=str(e))
            raise DatabaseError(f"Failed to update document: {str(e)}") from e

    async def delete(self, document_id: str) -> bool:
        """Delete a document."""
        try:
            stmt = select(DocumentModel).where(DocumentModel.id == document_id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            if not model:
                return False

            await self.session.delete(model)
            await self.session.flush()

            logger.info("Document deleted", document_id=document_id)
            return True

        except Exception as e:
            logger.error("Failed to delete document", document_id=document_id, error=str(e))
            raise DatabaseError(f"Failed to delete document: {str(e)}") from e

    async def list_all(
        self,
        skip: int = 0,
        limit: int = 100,
        category: Optional[str] = None,
    ) -> List[PolicyDocument]:
        """List documents with optional filtering."""
        try:
            stmt = select(DocumentModel)

            if category:
                stmt = stmt.where(DocumentModel.category == category)

            stmt = stmt.offset(skip).limit(limit).order_by(DocumentModel.created_at.desc())

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            logger.error("Failed to list documents", error=str(e))
            raise DatabaseError(f"Failed to list documents: {str(e)}") from e

    async def get_by_notion_page_id(self, notion_page_id: str) -> Optional[PolicyDocument]:
        """Get document by Notion page ID."""
        try:
            stmt = select(DocumentModel).where(DocumentModel.notion_page_id == notion_page_id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            if model:
                return self._model_to_entity(model)
            return None

        except Exception as e:
            logger.error("Failed to get document by Notion page ID", notion_page_id=notion_page_id, error=str(e))
            raise DatabaseError(f"Failed to get document: {str(e)}") from e

    async def get_active_documents(self) -> List[PolicyDocument]:
        """Get all active (not expired) documents."""
        try:
            now = datetime.utcnow()

            stmt = select(DocumentModel).where(
                or_(
                    DocumentModel.effective_date.is_(None),
                    and_(
                        DocumentModel.effective_date <= now,
                        or_(
                            DocumentModel.expiry_date.is_(None),
                            DocumentModel.expiry_date > now,
                        ),
                    ),
                )
            )

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            logger.error("Failed to get active documents", error=str(e))
            raise DatabaseError(f"Failed to get active documents: {str(e)}") from e

    async def get_unindexed_documents(self) -> List[PolicyDocument]:
        """Get documents that haven't been indexed yet."""
        try:
            stmt = (
                select(DocumentModel)
                .where(DocumentModel.indexed == False)  # noqa: E712
                .order_by(DocumentModel.created_at.asc())
            )

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            logger.error("Failed to get unindexed documents", error=str(e))
            raise DatabaseError(f"Failed to get unindexed documents: {str(e)}") from e

    async def get_by_category(self, category: str) -> List[PolicyDocument]:
        """Get documents by category."""
        try:
            stmt = (
                select(DocumentModel)
                .where(DocumentModel.category == category)
                .order_by(DocumentModel.created_at.desc())
            )

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            logger.error("Failed to get documents by category", category=category, error=str(e))
            raise DatabaseError(f"Failed to get documents by category: {str(e)}") from e

    async def search_by_title(self, query: str) -> List[PolicyDocument]:
        """Search documents by title."""
        try:
            # Case-insensitive search using ILIKE (PostgreSQL)
            stmt = (
                select(DocumentModel)
                .where(DocumentModel.title.ilike(f"%{query}%"))
                .order_by(DocumentModel.created_at.desc())
            )

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            logger.error("Failed to search documents by title", query=query, error=str(e))
            raise DatabaseError(f"Failed to search documents: {str(e)}") from e
