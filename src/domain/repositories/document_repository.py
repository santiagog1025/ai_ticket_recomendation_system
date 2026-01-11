"""
Document repository interface.

Abstract repository for policy document persistence operations.
"""

from abc import ABC, abstractmethod
from typing import List, Optional

from src.domain.entities.document import PolicyDocument


class DocumentRepository(ABC):
    """
    Abstract repository interface for PolicyDocument entity.

    Defines the contract for document persistence operations.
    """

    @abstractmethod
    async def create(self, document: PolicyDocument) -> PolicyDocument:
        """
        Create a new policy document.

        Args:
            document: PolicyDocument entity to create

        Returns:
            Created document with generated ID

        Raises:
            DatabaseError: If creation fails
        """
        pass

    @abstractmethod
    async def get_by_id(self, document_id: str) -> Optional[PolicyDocument]:
        """
        Retrieve a document by ID.

        Args:
            document_id: Document ID

        Returns:
            PolicyDocument entity if found, None otherwise

        Raises:
            DatabaseError: If retrieval fails
        """
        pass

    @abstractmethod
    async def update(self, document: PolicyDocument) -> PolicyDocument:
        """
        Update an existing document.

        Args:
            document: PolicyDocument entity with updated data

        Returns:
            Updated document

        Raises:
            RecordNotFoundError: If document doesn't exist
            DatabaseError: If update fails
        """
        pass

    @abstractmethod
    async def delete(self, document_id: str) -> bool:
        """
        Delete a document.

        Args:
            document_id: Document ID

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
        category: Optional[str] = None,
    ) -> List[PolicyDocument]:
        """
        List documents with optional filtering.

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            category: Filter by category

        Returns:
            List of documents

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def get_by_notion_page_id(
        self, notion_page_id: str
    ) -> Optional[PolicyDocument]:
        """
        Get document by Notion page ID.

        Args:
            notion_page_id: Notion page ID

        Returns:
            Document if found, None otherwise

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def get_active_documents(self) -> List[PolicyDocument]:
        """
        Get all active (not expired) documents.

        Returns:
            List of active documents

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def get_unindexed_documents(self) -> List[PolicyDocument]:
        """
        Get documents that haven't been indexed yet.

        Returns:
            List of unindexed documents

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def get_by_category(self, category: str) -> List[PolicyDocument]:
        """
        Get documents by category.

        Args:
            category: Document category

        Returns:
            List of documents in the category

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def search_by_title(self, query: str) -> List[PolicyDocument]:
        """
        Search documents by title.

        Args:
            query: Search query

        Returns:
            List of matching documents

        Raises:
            DatabaseError: If query fails
        """
        pass
