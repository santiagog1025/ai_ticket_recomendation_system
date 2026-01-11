"""
Document chunking service.

Splits documents into semantically meaningful chunks for embedding and retrieval.
"""

import re
from typing import List
from uuid import uuid4

from src.core.logging_config import get_logger
from src.domain.entities.document import DocumentChunk, PolicyDocument

logger = get_logger(__name__)


class DocumentChunker:
    """
    Service for splitting documents into chunks.

    Uses semantic chunking strategies to maintain context coherence.
    """

    def __init__(
        self,
        chunk_size: int = 500,
        chunk_overlap: int = 50,
        min_chunk_size: int = 100,
    ):
        """
        Initialize document chunker.

        Args:
            chunk_size: Target size for each chunk (in tokens/characters)
            chunk_overlap: Number of overlapping characters between chunks
            min_chunk_size: Minimum size for a valid chunk
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.min_chunk_size = min_chunk_size

    def chunk_document(self, document: PolicyDocument) -> List[DocumentChunk]:
        """
        Split a document into semantic chunks.

        Args:
            document: PolicyDocument to chunk

        Returns:
            List of DocumentChunk objects

        Strategy:
            1. First try to split by sections (headers)
            2. If sections are too large, split by paragraphs
            3. If paragraphs are too large, split by sentences
            4. Maintain overlap between chunks for context
        """
        try:
            # First, try to identify sections based on markdown headers or common patterns
            sections = self._split_into_sections(document.content)

            chunks = []
            chunk_index = 0

            for section_title, section_content in sections:
                # If section is small enough, create a single chunk
                if len(section_content) <= self.chunk_size:
                    chunk = self._create_chunk(
                        document=document,
                        content=section_content,
                        chunk_index=chunk_index,
                        metadata={"section": section_title} if section_title else {},
                    )
                    chunks.append(chunk)
                    chunk_index += 1
                else:
                    # Split large sections into smaller chunks
                    section_chunks = self._split_by_sentences(
                        section_content,
                        section_title,
                    )

                    for chunk_content in section_chunks:
                        chunk = self._create_chunk(
                            document=document,
                            content=chunk_content,
                            chunk_index=chunk_index,
                            metadata={"section": section_title} if section_title else {},
                        )
                        chunks.append(chunk)
                        chunk_index += 1

            logger.info(
                "Document chunked successfully",
                document_id=document.id,
                chunk_count=len(chunks),
            )
            return chunks

        except Exception as e:
            logger.error("Failed to chunk document", document_id=document.id, error=str(e))
            raise

    def _split_into_sections(self, content: str) -> List[tuple[str, str]]:
        """
        Split content into sections based on headers.

        Args:
            content: Document content

        Returns:
            List of (section_title, section_content) tuples
        """
        # Pattern for markdown headers (# Header, ## Header, etc.)
        header_pattern = r"^(#{1,6})\s+(.+)$"

        # Pattern for common section indicators
        section_pattern = r"^([A-Z][A-Za-z\s]+):$"

        lines = content.split("\n")
        sections = []
        current_section_title = None
        current_section_content = []

        for line in lines:
            # Check for markdown header
            header_match = re.match(header_pattern, line, re.MULTILINE)
            if header_match:
                # Save previous section
                if current_section_content:
                    sections.append((
                        current_section_title,
                        "\n".join(current_section_content).strip(),
                    ))

                # Start new section
                current_section_title = header_match.group(2).strip()
                current_section_content = []
                continue

            # Check for section pattern (e.g., "Introduction:")
            section_match = re.match(section_pattern, line)
            if section_match:
                # Save previous section
                if current_section_content:
                    sections.append((
                        current_section_title,
                        "\n".join(current_section_content).strip(),
                    ))

                # Start new section
                current_section_title = section_match.group(1).strip()
                current_section_content = []
                continue

            # Add line to current section
            current_section_content.append(line)

        # Add final section
        if current_section_content:
            sections.append((
                current_section_title,
                "\n".join(current_section_content).strip(),
            ))

        # If no sections were found, return entire content as one section
        if not sections:
            sections = [(None, content)]

        return sections

    def _split_by_sentences(
        self,
        text: str,
        section_title: str = None,
    ) -> List[str]:
        """
        Split text into chunks by sentences.

        Args:
            text: Text to split
            section_title: Optional section title to include in each chunk

        Returns:
            List of chunk contents
        """
        # Split into sentences (simple regex-based)
        sentence_pattern = r"(?<=[.!?])\s+"
        sentences = re.split(sentence_pattern, text)

        chunks = []
        current_chunk = []
        current_length = 0

        # Add section title to first chunk if provided
        if section_title:
            current_chunk.append(f"[{section_title}]")
            current_length = len(section_title) + 2

        for sentence in sentences:
            sentence_length = len(sentence)

            # If adding this sentence exceeds chunk size, finalize current chunk
            if current_length + sentence_length > self.chunk_size and current_chunk:
                chunk_text = " ".join(current_chunk)
                if len(chunk_text) >= self.min_chunk_size:
                    chunks.append(chunk_text)

                # Start new chunk with overlap
                overlap_sentences = self._get_overlap_sentences(current_chunk)
                current_chunk = overlap_sentences
                current_length = sum(len(s) for s in overlap_sentences)

            current_chunk.append(sentence)
            current_length += sentence_length

        # Add final chunk
        if current_chunk:
            chunk_text = " ".join(current_chunk)
            if len(chunk_text) >= self.min_chunk_size:
                chunks.append(chunk_text)

        return chunks

    def _get_overlap_sentences(self, sentences: List[str]) -> List[str]:
        """
        Get sentences for overlap between chunks.

        Args:
            sentences: Current chunk sentences

        Returns:
            Sentences to include in next chunk for overlap
        """
        overlap_sentences = []
        overlap_length = 0

        # Take sentences from the end until we reach overlap size
        for sentence in reversed(sentences):
            if overlap_length + len(sentence) > self.chunk_overlap:
                break
            overlap_sentences.insert(0, sentence)
            overlap_length += len(sentence)

        return overlap_sentences

    def _create_chunk(
        self,
        document: PolicyDocument,
        content: str,
        chunk_index: int,
        metadata: dict = None,
    ) -> DocumentChunk:
        """
        Create a DocumentChunk object.

        Args:
            document: Source document
            content: Chunk content
            chunk_index: Index of this chunk
            metadata: Additional metadata

        Returns:
            DocumentChunk object
        """
        chunk_metadata = {
            "chunk_index": chunk_index,
            "document_title": document.title,
            "document_category": document.category,
            "document_version": document.version,
            **(metadata or {}),
        }

        return DocumentChunk(
            content=content,
            chunk_id=f"{document.id}_chunk_{chunk_index}",
            document_id=document.id,
            chunk_index=chunk_index,
            metadata=chunk_metadata,
        )

    def estimate_token_count(self, text: str) -> int:
        """
        Estimate token count for text.

        Uses a rough approximation: 1 token ≈ 4 characters.

        Args:
            text: Text to estimate

        Returns:
            Estimated token count
        """
        return len(text) // 4
