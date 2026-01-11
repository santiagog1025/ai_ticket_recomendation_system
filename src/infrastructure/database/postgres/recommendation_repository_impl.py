"""
PostgreSQL implementation of RecommendationRepository.

Concrete implementation using SQLAlchemy for PostgreSQL persistence.
"""

from typing import List, Optional

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.constants import (
    ConfidenceLevel,
    DecisionLayerSource,
    RecommendationType,
    SystemFlag,
)
from src.core.exceptions import DatabaseError, RecordNotFoundError
from src.core.logging_config import get_logger
from src.domain.entities.recommendation import ConfidenceBreakdown, Recommendation
from src.domain.repositories.recommendation_repository import RecommendationRepository
from src.infrastructure.database.postgres.models import RecommendationModel

logger = get_logger(__name__)


class PostgresRecommendationRepository(RecommendationRepository):
    """
    PostgreSQL implementation of RecommendationRepository.

    Uses SQLAlchemy ORM for database operations.
    """

    def __init__(self, session: AsyncSession):
        """
        Initialize repository with database session.

        Args:
            session: SQLAlchemy async session
        """
        self.session = session

    def _model_to_entity(self, model: RecommendationModel) -> Recommendation:
        """
        Convert SQLAlchemy model to domain entity.

        Args:
            model: RecommendationModel instance

        Returns:
            Recommendation domain entity
        """
        confidence = ConfidenceBreakdown(
            rule_confidence=model.confidence_rule,
            policy_match_strength=model.confidence_policy_match,
            llm_consistency=model.confidence_llm,
            final_confidence=model.confidence_final,
            level=ConfidenceLevel(model.confidence_level),
            calculation_method=model.confidence_calculation_method,
            flags=model.confidence_flags or [],
        )

        flags = [SystemFlag(flag) for flag in (model.flags or [])]

        return Recommendation(
            id=model.id,
            ticket_id=model.ticket_id,
            type=RecommendationType(model.type),
            current_value=model.current_value,
            suggested_value=model.suggested_value,
            reason=model.reason,
            confidence=confidence,
            source_layer=DecisionLayerSource(model.source_layer),
            created_at=model.created_at,
            policy_reference=model.policy_reference,
            policy_section=model.policy_section,
            policy_excerpt=model.policy_excerpt,
            precedence_applied=model.precedence_applied,
            flags=flags,
            applied=model.applied,
            applied_by=model.applied_by,
            applied_at=model.applied_at,
            rejected=model.rejected,
            rejected_by=model.rejected_by,
            rejected_at=model.rejected_at,
            rejection_reason=model.rejection_reason,
            rule_results=model.rule_results,
            policy_matches=model.policy_matches,
            llm_analysis=model.llm_analysis,
        )

    def _entity_to_model(self, entity: Recommendation) -> RecommendationModel:
        """
        Convert domain entity to SQLAlchemy model.

        Args:
            entity: Recommendation domain entity

        Returns:
            RecommendationModel instance
        """
        return RecommendationModel(
            id=entity.id,
            ticket_id=entity.ticket_id,
            type=entity.type.value,
            current_value=str(entity.current_value),
            suggested_value=str(entity.suggested_value),
            reason=entity.reason,
            confidence_final=entity.confidence.final_confidence,
            confidence_rule=entity.confidence.rule_confidence,
            confidence_policy_match=entity.confidence.policy_match_strength,
            confidence_llm=entity.confidence.llm_consistency,
            confidence_level=entity.confidence.level.value,
            confidence_calculation_method=entity.confidence.calculation_method,
            confidence_flags=entity.confidence.flags,
            source_layer=entity.source_layer.value,
            created_at=entity.created_at,
            policy_reference=entity.policy_reference,
            policy_section=entity.policy_section,
            policy_excerpt=entity.policy_excerpt,
            precedence_applied=entity.precedence_applied,
            flags=[flag.value for flag in entity.flags],
            applied=entity.applied,
            applied_by=entity.applied_by,
            applied_at=entity.applied_at,
            rejected=entity.rejected,
            rejected_by=entity.rejected_by,
            rejected_at=entity.rejected_at,
            rejection_reason=entity.rejection_reason,
            rule_results=entity.rule_results,
            policy_matches=entity.policy_matches,
            llm_analysis=entity.llm_analysis,
        )

    async def create(self, recommendation: Recommendation) -> Recommendation:
        """Create a new recommendation."""
        try:
            model = self._entity_to_model(recommendation)
            self.session.add(model)
            await self.session.flush()
            await self.session.refresh(model)

            logger.info(
                "Recommendation created",
                recommendation_id=model.id,
                ticket_id=model.ticket_id,
                type=model.type,
            )
            return self._model_to_entity(model)

        except Exception as e:
            logger.error("Failed to create recommendation", error=str(e))
            raise DatabaseError(f"Failed to create recommendation: {str(e)}") from e

    async def get_by_id(self, recommendation_id: str) -> Optional[Recommendation]:
        """Retrieve a recommendation by ID."""
        try:
            stmt = select(RecommendationModel).where(RecommendationModel.id == recommendation_id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            if model:
                return self._model_to_entity(model)
            return None

        except Exception as e:
            logger.error("Failed to get recommendation by ID", recommendation_id=recommendation_id, error=str(e))
            raise DatabaseError(f"Failed to get recommendation: {str(e)}") from e

    async def update(self, recommendation: Recommendation) -> Recommendation:
        """Update an existing recommendation."""
        try:
            stmt = select(RecommendationModel).where(RecommendationModel.id == recommendation.id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            if not model:
                raise RecordNotFoundError(f"Recommendation not found: {recommendation.id}")

            # Update fields
            model.current_value = str(recommendation.current_value)
            model.suggested_value = str(recommendation.suggested_value)
            model.reason = recommendation.reason
            model.confidence_final = recommendation.confidence.final_confidence
            model.confidence_rule = recommendation.confidence.rule_confidence
            model.confidence_policy_match = recommendation.confidence.policy_match_strength
            model.confidence_llm = recommendation.confidence.llm_consistency
            model.confidence_level = recommendation.confidence.level.value
            model.confidence_calculation_method = recommendation.confidence.calculation_method
            model.confidence_flags = recommendation.confidence.flags
            model.policy_reference = recommendation.policy_reference
            model.policy_section = recommendation.policy_section
            model.policy_excerpt = recommendation.policy_excerpt
            model.precedence_applied = recommendation.precedence_applied
            model.flags = [flag.value for flag in recommendation.flags]
            model.applied = recommendation.applied
            model.applied_by = recommendation.applied_by
            model.applied_at = recommendation.applied_at
            model.rejected = recommendation.rejected
            model.rejected_by = recommendation.rejected_by
            model.rejected_at = recommendation.rejected_at
            model.rejection_reason = recommendation.rejection_reason
            model.rule_results = recommendation.rule_results
            model.policy_matches = recommendation.policy_matches
            model.llm_analysis = recommendation.llm_analysis

            await self.session.flush()
            await self.session.refresh(model)

            logger.info("Recommendation updated", recommendation_id=model.id)
            return self._model_to_entity(model)

        except RecordNotFoundError:
            raise
        except Exception as e:
            logger.error("Failed to update recommendation", recommendation_id=recommendation.id, error=str(e))
            raise DatabaseError(f"Failed to update recommendation: {str(e)}") from e

    async def delete(self, recommendation_id: str) -> bool:
        """Delete a recommendation."""
        try:
            stmt = select(RecommendationModel).where(RecommendationModel.id == recommendation_id)
            result = await self.session.execute(stmt)
            model = result.scalar_one_or_none()

            if not model:
                return False

            await self.session.delete(model)
            await self.session.flush()

            logger.info("Recommendation deleted", recommendation_id=recommendation_id)
            return True

        except Exception as e:
            logger.error("Failed to delete recommendation", recommendation_id=recommendation_id, error=str(e))
            raise DatabaseError(f"Failed to delete recommendation: {str(e)}") from e

    async def get_by_ticket_id(self, ticket_id: str) -> List[Recommendation]:
        """Get all recommendations for a ticket."""
        try:
            stmt = (
                select(RecommendationModel)
                .where(RecommendationModel.ticket_id == ticket_id)
                .order_by(RecommendationModel.created_at.desc())
            )

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            logger.error("Failed to get recommendations by ticket ID", ticket_id=ticket_id, error=str(e))
            raise DatabaseError(f"Failed to get recommendations: {str(e)}") from e

    async def get_pending_recommendations(self, ticket_id: str) -> List[Recommendation]:
        """Get pending (not applied, not rejected) recommendations for a ticket."""
        try:
            stmt = (
                select(RecommendationModel)
                .where(
                    and_(
                        RecommendationModel.ticket_id == ticket_id,
                        RecommendationModel.applied == False,  # noqa: E712
                        RecommendationModel.rejected == False,  # noqa: E712
                    )
                )
                .order_by(RecommendationModel.confidence_final.desc())
            )

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            logger.error("Failed to get pending recommendations", ticket_id=ticket_id, error=str(e))
            raise DatabaseError(f"Failed to get pending recommendations: {str(e)}") from e

    async def get_applied_recommendations(self, ticket_id: str) -> List[Recommendation]:
        """Get applied recommendations for a ticket."""
        try:
            stmt = (
                select(RecommendationModel)
                .where(
                    and_(
                        RecommendationModel.ticket_id == ticket_id,
                        RecommendationModel.applied == True,  # noqa: E712
                    )
                )
                .order_by(RecommendationModel.applied_at.desc())
            )

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            logger.error("Failed to get applied recommendations", ticket_id=ticket_id, error=str(e))
            raise DatabaseError(f"Failed to get applied recommendations: {str(e)}") from e

    async def get_rejected_recommendations(self, ticket_id: str) -> List[Recommendation]:
        """Get rejected recommendations for a ticket."""
        try:
            stmt = (
                select(RecommendationModel)
                .where(
                    and_(
                        RecommendationModel.ticket_id == ticket_id,
                        RecommendationModel.rejected == True,  # noqa: E712
                    )
                )
                .order_by(RecommendationModel.rejected_at.desc())
            )

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            logger.error("Failed to get rejected recommendations", ticket_id=ticket_id, error=str(e))
            raise DatabaseError(f"Failed to get rejected recommendations: {str(e)}") from e

    async def get_high_confidence_recommendations(self, min_confidence: float = 0.75) -> List[Recommendation]:
        """Get recommendations with high confidence scores."""
        try:
            stmt = (
                select(RecommendationModel)
                .where(RecommendationModel.confidence_final >= min_confidence)
                .where(RecommendationModel.applied == False)  # noqa: E712
                .where(RecommendationModel.rejected == False)  # noqa: E712
                .order_by(RecommendationModel.confidence_final.desc())
            )

            result = await self.session.execute(stmt)
            models = result.scalars().all()

            return [self._model_to_entity(model) for model in models]

        except Exception as e:
            logger.error("Failed to get high confidence recommendations", error=str(e))
            raise DatabaseError(f"Failed to get high confidence recommendations: {str(e)}") from e

    async def count_by_type(self, recommendation_type: str) -> int:
        """Count recommendations by type."""
        try:
            from sqlalchemy import func

            stmt = select(func.count(RecommendationModel.id)).where(RecommendationModel.type == recommendation_type)

            result = await self.session.execute(stmt)
            count = result.scalar_one()

            return count

        except Exception as e:
            logger.error("Failed to count recommendations by type", recommendation_type=recommendation_type, error=str(e))
            raise DatabaseError(f"Failed to count recommendations: {str(e)}") from e
