"""
Document domain entity.

Represents a policy document in the knowledge base.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from uuid import uuid4


@dataclass
class DocumentChunk:
    """
    Document chunk for vector storage.

    Represents a semantically meaningful chunk of a document.
    """

    content: str
    chunk_id: str
    document_id: str
    chunk_index: int
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "content": self.content,
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "chunk_index": self.chunk_index,
            "metadata": self.metadata,
        }


@dataclass
class PolicyDocument:
    """
    Policy document domain entity.

    Represents a policy or guideline document used for RAG retrieval.
    """

    # Required fields
    title: str
    content: str
    category: str

    # Auto-generated
    id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    # Document metadata
    version: str = "1.0"
    effective_date: Optional[datetime] = None
    expiry_date: Optional[datetime] = None
    author: Optional[str] = None
    approved_by: Optional[str] = None

    # Notion integration
    notion_page_id: Optional[str] = None

    # Indexing metadata
    indexed: bool = False
    indexed_at: Optional[datetime] = None
    chunk_count: int = 0

    # Additional metadata
    metadata: dict = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)

    def __post_init__(self):
        """Validate document after initialization."""
        self._validate()

    def _validate(self):
        """Validate document fields."""
        if not self.title or len(self.title.strip()) == 0:
            raise ValueError("Document title cannot be empty")

        if not self.content or len(self.content.strip()) == 0:
            raise ValueError("Document content cannot be empty")

    def mark_indexed(self, chunk_count: int) -> None:
        """
        Mark document as indexed.

        Args:
            chunk_count: Number of chunks created
        """
        self.indexed = True
        self.indexed_at = datetime.utcnow()
        self.chunk_count = chunk_count
        self.updated_at = datetime.utcnow()

    def is_active(self) -> bool:
        """
        Check if document is currently active.

        Returns:
            True if document is active (not expired)
        """
        if not self.effective_date:
            return True

        now = datetime.utcnow()

        if self.effective_date > now:
            return False

        if self.expiry_date and self.expiry_date < now:
            return False

        return True

    def update_content(self, new_content: str, updated_by: str) -> None:
        """
        Update document content.

        Args:
            new_content: New document content
            updated_by: User who made the update
        """
        self.content = new_content
        self.updated_at = datetime.utcnow()
        self.indexed = False  # Need to re-index

        # Track version history
        if "version_history" not in self.metadata:
            self.metadata["version_history"] = []

        self.metadata["version_history"].append(
            {
                "version": self.version,
                "updated_by": updated_by,
                "updated_at": self.updated_at.isoformat(),
            }
        )

        # Increment version
        major, minor = map(int, self.version.split("."))
        self.version = f"{major}.{minor + 1}"

    def add_tag(self, tag: str) -> None:
        """Add a tag to the document."""
        if tag not in self.tags:
            self.tags.append(tag)
            self.updated_at = datetime.utcnow()

    def remove_tag(self, tag: str) -> None:
        """Remove a tag from the document."""
        if tag in self.tags:
            self.tags.remove(tag)
            self.updated_at = datetime.utcnow()

    def to_dict(self) -> dict:
        """Convert document to dictionary representation."""
        return {
            "id": self.id,
            "title": self.title,
            "content": self.content,
            "category": self.category,
            "version": self.version,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "effective_date": self.effective_date.isoformat() if self.effective_date else None,
            "expiry_date": self.expiry_date.isoformat() if self.expiry_date else None,
            "author": self.author,
            "approved_by": self.approved_by,
            "notion_page_id": self.notion_page_id,
            "indexed": self.indexed,
            "indexed_at": self.indexed_at.isoformat() if self.indexed_at else None,
            "chunk_count": self.chunk_count,
            "metadata": self.metadata,
            "tags": self.tags,
        }
