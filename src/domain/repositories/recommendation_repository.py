"""
Recommendation repository interface.

Abstract repository for recommendation persistence operations.
"""

from abc import ABC, abstractmethod
from typing import List, Optional

from src.domain.entities.recommendation import Recommendation


class RecommendationRepository(ABC):
    """
    Abstract repository interface for Recommendation entity.

    Defines the contract for recommendation persistence operations.
    """

    @abstractmethod
    async def create(self, recommendation: Recommendation) -> Recommendation:
        """
        Create a new recommendation.

        Args:
            recommendation: Recommendation entity to create

        Returns:
            Created recommendation with generated ID

        Raises:
            DatabaseError: If creation fails
        """
        pass

    @abstractmethod
    async def get_by_id(self, recommendation_id: str) -> Optional[Recommendation]:
        """
        Retrieve a recommendation by ID.

        Args:
            recommendation_id: Recommendation ID

        Returns:
            Recommendation entity if found, None otherwise

        Raises:
            DatabaseError: If retrieval fails
        """
        pass

    @abstractmethod
    async def update(self, recommendation: Recommendation) -> Recommendation:
        """
        Update an existing recommendation.

        Args:
            recommendation: Recommendation entity with updated data

        Returns:
            Updated recommendation

        Raises:
            RecordNotFoundError: If recommendation doesn't exist
            DatabaseError: If update fails
        """
        pass

    @abstractmethod
    async def delete(self, recommendation_id: str) -> bool:
        """
        Delete a recommendation.

        Args:
            recommendation_id: Recommendation ID

        Returns:
            True if deleted, False if not found

        Raises:
            DatabaseError: If deletion fails
        """
        pass

    @abstractmethod
    async def get_by_ticket_id(self, ticket_id: str) -> List[Recommendation]:
        """
        Get all recommendations for a ticket.

        Args:
            ticket_id: Ticket ID

        Returns:
            List of recommendations for the ticket

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def get_pending_recommendations(
        self, ticket_id: str
    ) -> List[Recommendation]:
        """
        Get pending (not applied, not rejected) recommendations for a ticket.

        Args:
            ticket_id: Ticket ID

        Returns:
            List of pending recommendations

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def get_applied_recommendations(
        self, ticket_id: str
    ) -> List[Recommendation]:
        """
        Get applied recommendations for a ticket.

        Args:
            ticket_id: Ticket ID

        Returns:
            List of applied recommendations

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def get_rejected_recommendations(
        self, ticket_id: str
    ) -> List[Recommendation]:
        """
        Get rejected recommendations for a ticket.

        Args:
            ticket_id: Ticket ID

        Returns:
            List of rejected recommendations

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def get_high_confidence_recommendations(
        self, min_confidence: float = 0.75
    ) -> List[Recommendation]:
        """
        Get recommendations with high confidence scores.

        Args:
            min_confidence: Minimum confidence threshold

        Returns:
            List of high-confidence recommendations

        Raises:
            DatabaseError: If query fails
        """
        pass

    @abstractmethod
    async def count_by_type(self, recommendation_type: str) -> int:
        """
        Count recommendations by type.

        Args:
            recommendation_type: Type of recommendation

        Returns:
            Number of recommendations

        Raises:
            DatabaseError: If query fails
        """
        pass
