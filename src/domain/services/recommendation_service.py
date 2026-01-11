"""
Recommendation domain service.

Orchestrates recommendation-related business logic.
"""

from typing import List, Optional

from src.core.exceptions import (
    RecordNotFoundError,
    UnauthorizedRecommendationApplicationError,
)
from src.domain.entities.recommendation import Recommendation
from src.domain.repositories.recommendation_repository import RecommendationRepository


class RecommendationService:
    """
    Domain service for recommendation business logic.

    Orchestrates operations on recommendations using repository pattern.
    """

    def __init__(self, recommendation_repository: RecommendationRepository):
        """
        Initialize recommendation service.

        Args:
            recommendation_repository: Repository for recommendation persistence
        """
        self.recommendation_repository = recommendation_repository

    async def create_recommendation(
        self, recommendation: Recommendation
    ) -> Recommendation:
        """
        Create a new recommendation.

        Args:
            recommendation: Recommendation entity to create

        Returns:
            Created recommendation
        """
        created_recommendation = await self.recommendation_repository.create(
            recommendation
        )
        return created_recommendation

    async def get_recommendation(self, recommendation_id: str) -> Recommendation:
        """
        Get a recommendation by ID.

        Args:
            recommendation_id: Recommendation ID

        Returns:
            Recommendation entity

        Raises:
            RecordNotFoundError: If recommendation not found
        """
        recommendation = await self.recommendation_repository.get_by_id(
            recommendation_id
        )

        if not recommendation:
            raise RecordNotFoundError(
                message=f"Recommendation not found: {recommendation_id}",
                error_code="RECOMMENDATION_NOT_FOUND",
                details={"recommendation_id": recommendation_id},
            )

        return recommendation

    async def get_ticket_recommendations(
        self, ticket_id: str, include_rejected: bool = False
    ) -> List[Recommendation]:
        """
        Get all recommendations for a ticket.

        Args:
            ticket_id: Ticket ID
            include_rejected: Whether to include rejected recommendations

        Returns:
            List of recommendations
        """
        all_recommendations = await self.recommendation_repository.get_by_ticket_id(
            ticket_id
        )

        if not include_rejected:
            all_recommendations = [
                rec for rec in all_recommendations if not rec.rejected
            ]

        return all_recommendations

    async def get_pending_recommendations(
        self, ticket_id: str
    ) -> List[Recommendation]:
        """
        Get pending recommendations for a ticket.

        Args:
            ticket_id: Ticket ID

        Returns:
            List of pending recommendations (not applied, not rejected)
        """
        pending = await self.recommendation_repository.get_pending_recommendations(
            ticket_id
        )
        return pending

    async def apply_recommendation(
        self, recommendation_id: str, applied_by: str
    ) -> Recommendation:
        """
        Apply a recommendation.

        Args:
            recommendation_id: Recommendation ID
            applied_by: User ID applying the recommendation

        Returns:
            Updated recommendation

        Raises:
            RecordNotFoundError: If recommendation not found
            UnauthorizedRecommendationApplicationError: If system tries to apply
            ValueError: If recommendation cannot be applied
        """
        # Verify this is a human user (not system)
        if applied_by.startswith("system_") or applied_by == "ai_system":
            raise UnauthorizedRecommendationApplicationError(
                message="Only human users can apply recommendations",
                error_code="UNAUTHORIZED_APPLICATION",
                details={"attempted_by": applied_by},
            )

        recommendation = await self.get_recommendation(recommendation_id)

        # Apply the recommendation
        try:
            recommendation.apply(applied_by)
        except ValueError as e:
            raise ValueError(
                f"Cannot apply recommendation: {str(e)}"
            ) from e

        updated_recommendation = await self.recommendation_repository.update(
            recommendation
        )
        return updated_recommendation

    async def reject_recommendation(
        self,
        recommendation_id: str,
        rejected_by: str,
        reason: Optional[str] = None,
    ) -> Recommendation:
        """
        Reject a recommendation.

        Args:
            recommendation_id: Recommendation ID
            rejected_by: User ID rejecting the recommendation
            reason: Optional reason for rejection

        Returns:
            Updated recommendation

        Raises:
            RecordNotFoundError: If recommendation not found
            ValueError: If recommendation cannot be rejected
        """
        recommendation = await self.get_recommendation(recommendation_id)

        # Reject the recommendation
        try:
            recommendation.reject(rejected_by, reason)
        except ValueError as e:
            raise ValueError(
                f"Cannot reject recommendation: {str(e)}"
            ) from e

        updated_recommendation = await self.recommendation_repository.update(
            recommendation
        )
        return updated_recommendation

    async def get_high_confidence_recommendations(
        self, min_confidence: float = 0.75, limit: int = 100
    ) -> List[Recommendation]:
        """
        Get high-confidence recommendations.

        Args:
            min_confidence: Minimum confidence threshold
            limit: Maximum number of recommendations

        Returns:
            List of high-confidence recommendations
        """
        high_confidence = (
            await self.recommendation_repository.get_high_confidence_recommendations(
                min_confidence
            )
        )

        return high_confidence[:limit]

    async def get_recommendations_needing_review(
        self, ticket_id: Optional[str] = None
    ) -> List[Recommendation]:
        """
        Get recommendations that need human review.

        Args:
            ticket_id: Optional ticket ID to filter by

        Returns:
            List of recommendations needing review
        """
        if ticket_id:
            all_recommendations = await self.get_ticket_recommendations(ticket_id)
        else:
            # This would need a new repository method to get all recommendations
            # For now, just handle the ticket-specific case
            all_recommendations = []

        needing_review = [
            rec for rec in all_recommendations if rec.needs_human_review()
        ]

        return needing_review

    async def get_recommendations_by_source(
        self, ticket_id: str, source_layer: str
    ) -> List[Recommendation]:
        """
        Get recommendations by their source layer.

        Args:
            ticket_id: Ticket ID
            source_layer: Source layer (business_rule, rag_context, llm_inference)

        Returns:
            List of recommendations from specified source
        """
        all_recommendations = await self.get_ticket_recommendations(ticket_id)

        from_source = [
            rec
            for rec in all_recommendations
            if rec.source_layer.value == source_layer
        ]

        return from_source

    async def calculate_acceptance_rate(
        self, ticket_id: Optional[str] = None
    ) -> dict:
        """
        Calculate recommendation acceptance rate.

        Args:
            ticket_id: Optional ticket ID to calculate for specific ticket

        Returns:
            Dictionary with acceptance statistics
        """
        if ticket_id:
            recommendations = await self.get_ticket_recommendations(
                ticket_id, include_rejected=True
            )
        else:
            # Would need repository method to get all recommendations
            recommendations = []

        total = len(recommendations)
        if total == 0:
            return {
                "total": 0,
                "applied": 0,
                "rejected": 0,
                "pending": 0,
                "acceptance_rate": 0.0,
                "rejection_rate": 0.0,
            }

        applied = len([r for r in recommendations if r.applied])
        rejected = len([r for r in recommendations if r.rejected])
        pending = total - applied - rejected

        return {
            "total": total,
            "applied": applied,
            "rejected": rejected,
            "pending": pending,
            "acceptance_rate": applied / total if total > 0 else 0.0,
            "rejection_rate": rejected / total if total > 0 else 0.0,
        }

    async def delete_recommendation(self, recommendation_id: str) -> bool:
        """
        Delete a recommendation.

        Args:
            recommendation_id: Recommendation ID

        Returns:
            True if deleted

        Raises:
            RecordNotFoundError: If recommendation not found
        """
        # Verify recommendation exists
        await self.get_recommendation(recommendation_id)

        deleted = await self.recommendation_repository.delete(recommendation_id)
        return deleted
