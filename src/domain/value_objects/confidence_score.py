"""
Confidence score value object.

Immutable value object representing a confidence score with validation.
"""

from dataclasses import dataclass
from typing import Optional

from src.core.constants import ConfidenceLevel


@dataclass(frozen=True)
class ConfidenceScore:
    """
    Confidence score value object.

    Represents a confidence score between 0.0 and 1.0 with level classification.
    Immutable to ensure value objects cannot be modified after creation.
    """

    value: float
    level: ConfidenceLevel

    def __post_init__(self):
        """Validate confidence score on creation."""
        if not isinstance(self.value, (int, float)):
            raise TypeError("Confidence score must be a number")

        if self.value < 0.0 or self.value > 1.0:
            raise ValueError("Confidence score must be between 0.0 and 1.0")

        # Verify level matches value
        expected_level = self._calculate_level(self.value)
        if self.level != expected_level:
            raise ValueError(
                f"Confidence level {self.level} does not match value {self.value}. "
                f"Expected level: {expected_level}"
            )

    @staticmethod
    def _calculate_level(value: float) -> ConfidenceLevel:
        """Calculate confidence level from value."""
        if value >= 0.90:
            return ConfidenceLevel.VERY_HIGH
        elif value >= 0.75:
            return ConfidenceLevel.HIGH
        elif value >= 0.60:
            return ConfidenceLevel.MEDIUM
        elif value >= 0.40:
            return ConfidenceLevel.LOW
        else:
            return ConfidenceLevel.VERY_LOW

    @classmethod
    def from_value(cls, value: float) -> "ConfidenceScore":
        """
        Create ConfidenceScore from a float value.

        Automatically determines the appropriate level.

        Args:
            value: Confidence value between 0.0 and 1.0

        Returns:
            ConfidenceScore instance
        """
        level = cls._calculate_level(value)
        return cls(value=value, level=level)

    def is_high(self) -> bool:
        """Check if confidence is high or very high."""
        return self.level in [ConfidenceLevel.HIGH, ConfidenceLevel.VERY_HIGH]

    def is_low(self) -> bool:
        """Check if confidence is low or very low."""
        return self.level in [ConfidenceLevel.LOW, ConfidenceLevel.VERY_LOW]

    def is_acceptable(self, threshold: float = 0.60) -> bool:
        """
        Check if confidence meets a threshold.

        Args:
            threshold: Minimum acceptable confidence (default: 0.60)

        Returns:
            True if confidence meets threshold
        """
        return self.value >= threshold

    def to_percentage(self) -> str:
        """Convert confidence to percentage string."""
        return f"{self.value * 100:.1f}%"

    def __str__(self) -> str:
        """String representation."""
        return f"{self.to_percentage()} ({self.level.value})"

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return f"ConfidenceScore(value={self.value}, level={self.level})"

    def __lt__(self, other: "ConfidenceScore") -> bool:
        """Less than comparison."""
        if not isinstance(other, ConfidenceScore):
            return NotImplemented
        return self.value < other.value

    def __le__(self, other: "ConfidenceScore") -> bool:
        """Less than or equal comparison."""
        if not isinstance(other, ConfidenceScore):
            return NotImplemented
        return self.value <= other.value

    def __gt__(self, other: "ConfidenceScore") -> bool:
        """Greater than comparison."""
        if not isinstance(other, ConfidenceScore):
            return NotImplemented
        return self.value > other.value

    def __ge__(self, other: "ConfidenceScore") -> bool:
        """Greater than or equal comparison."""
        if not isinstance(other, ConfidenceScore):
            return NotImplemented
        return self.value >= other.value


@dataclass(frozen=True)
class PolicyReference:
    """
    Policy reference value object.

    Represents a reference to a specific policy document and section.
    """

    document_name: str
    section: Optional[str] = None
    page_number: Optional[int] = None
    url: Optional[str] = None

    def __post_init__(self):
        """Validate policy reference."""
        if not self.document_name or len(self.document_name.strip()) == 0:
            raise ValueError("Document name cannot be empty")

        if self.page_number is not None and self.page_number < 1:
            raise ValueError("Page number must be positive")

    def __str__(self) -> str:
        """String representation."""
        parts = [self.document_name]

        if self.section:
            parts.append(f"section {self.section}")

        if self.page_number:
            parts.append(f"page {self.page_number}")

        return ", ".join(parts)

    def to_citation(self) -> str:
        """Format as a citation."""
        citation = self.document_name

        if self.section:
            citation += f"#{self.section}"

        if self.page_number:
            citation += f":p{self.page_number}"

        return citation

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "document_name": self.document_name,
            "section": self.section,
            "page_number": self.page_number,
            "url": self.url,
            "citation": self.to_citation(),
        }
