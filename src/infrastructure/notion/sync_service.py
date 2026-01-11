"""
Notion synchronization service.

Handles bidirectional sync between Notion and the application database.
"""

from datetime import datetime
from typing import List, Optional

from src.core.config import get_settings
from src.core.logging_config import get_logger
from src.domain.entities.document import PolicyDocument
from src.domain.entities.ticket import Ticket
from src.domain.repositories.document_repository import DocumentRepository
from src.domain.repositories.ticket_repository import TicketRepository
from src.infrastructure.notion.client import NotionClient
from src.infrastructure.notion.transformers import (
    NotionDocumentTransformer,
    NotionTicketTransformer,
)

logger = get_logger(__name__)


class NotionSyncService:
    """
    Service for synchronizing data between Notion and application database.

    Supports both pull (Notion → Database) and push (Database → Notion) sync.
    """

    def __init__(
        self,
        notion_client: NotionClient,
        ticket_repository: TicketRepository,
        document_repository: DocumentRepository,
    ):
        """
        Initialize sync service.

        Args:
            notion_client: Notion API client
            ticket_repository: Ticket repository
            document_repository: Document repository
        """
        self.notion_client = notion_client
        self.ticket_repository = ticket_repository
        self.document_repository = document_repository

        self.ticket_transformer = NotionTicketTransformer()
        self.document_transformer = NotionDocumentTransformer()

        settings = get_settings()
        self.ticket_database_id = settings.NOTION_DATABASE_ID

    async def sync_tickets_from_notion(
        self,
        database_id: Optional[str] = None,
        since: Optional[datetime] = None,
    ) -> dict:
        """
        Pull tickets from Notion and sync to database.

        Args:
            database_id: Notion database ID (uses default if None)
            since: Only sync tickets modified after this time

        Returns:
            Sync statistics
        """
        db_id = database_id or self.ticket_database_id

        logger.info(f"Starting ticket sync from Notion database: {db_id}")

        stats = {
            "fetched": 0,
            "created": 0,
            "updated": 0,
            "skipped": 0,
            "errors": 0,
        }

        try:
            # Build filter for recent changes
            filter_conditions = None
            if since:
                filter_conditions = {
                    "timestamp": "last_edited_time",
                    "last_edited_time": {
                        "after": since.isoformat()
                    }
                }

            # Query Notion database with pagination
            has_more = True
            start_cursor = None

            while has_more:
                response = await self.notion_client.query_database(
                    database_id=db_id,
                    filter_conditions=filter_conditions,
                    start_cursor=start_cursor,
                    page_size=100,
                )

                pages = response.get("results", [])
                stats["fetched"] += len(pages)

                # Process each page
                for page in pages:
                    try:
                        # Transform to Ticket entity
                        ticket = self.ticket_transformer.from_notion_page(page)

                        # Check if ticket exists
                        existing = await self.ticket_repository.get_by_notion_page_id(ticket.notion_page_id)

                        if existing:
                            # Update existing ticket
                            # Preserve some fields that shouldn't be overwritten
                            ticket.id = existing.id
                            await self.ticket_repository.update(ticket)
                            stats["updated"] += 1
                            logger.debug(f"Updated ticket from Notion", ticket_id=ticket.id)
                        else:
                            # Create new ticket
                            await self.ticket_repository.create(ticket)
                            stats["created"] += 1
                            logger.debug(f"Created ticket from Notion", ticket_id=ticket.id)

                    except Exception as e:
                        logger.error(f"Failed to sync ticket", page_id=page.get("id"), error=str(e))
                        stats["errors"] += 1

                # Check for more pages
                has_more = response.get("has_more", False)
                start_cursor = response.get("next_cursor")

            logger.info(
                f"Ticket sync from Notion completed",
                **stats
            )

            return stats

        except Exception as e:
            logger.error(f"Ticket sync from Notion failed", error=str(e))
            raise

    async def sync_ticket_to_notion(self, ticket: Ticket) -> dict:
        """
        Push ticket to Notion (create or update).

        Args:
            ticket: Ticket to sync

        Returns:
            Notion page object
        """
        try:
            properties = self.ticket_transformer.to_notion_properties(ticket)

            if ticket.notion_page_id:
                # Update existing page
                result = await self.notion_client.update_page(
                    page_id=ticket.notion_page_id,
                    properties=properties,
                )
                logger.info(f"Updated Notion page for ticket", ticket_id=ticket.id, page_id=ticket.notion_page_id)
            else:
                # Create new page
                parent = {"database_id": self.ticket_database_id}
                result = await self.notion_client.create_page(
                    parent=parent,
                    properties=properties,
                )

                # Update ticket with Notion page ID
                ticket.notion_page_id = result.get("id")
                await self.ticket_repository.update(ticket)

                logger.info(f"Created Notion page for ticket", ticket_id=ticket.id, page_id=ticket.notion_page_id)

            return result

        except Exception as e:
            logger.error(f"Failed to sync ticket to Notion", ticket_id=ticket.id, error=str(e))
            raise

    async def sync_documents_from_notion(
        self,
        database_id: str,
        since: Optional[datetime] = None,
    ) -> dict:
        """
        Pull policy documents from Notion and sync to database.

        Args:
            database_id: Notion database ID for documents
            since: Only sync documents modified after this time

        Returns:
            Sync statistics
        """
        logger.info(f"Starting document sync from Notion database: {database_id}")

        stats = {
            "fetched": 0,
            "created": 0,
            "updated": 0,
            "skipped": 0,
            "errors": 0,
        }

        try:
            # Build filter
            filter_conditions = None
            if since:
                filter_conditions = {
                    "timestamp": "last_edited_time",
                    "last_edited_time": {
                        "after": since.isoformat()
                    }
                }

            # Query Notion database with pagination
            has_more = True
            start_cursor = None

            while has_more:
                response = await self.notion_client.query_database(
                    database_id=database_id,
                    filter_conditions=filter_conditions,
                    start_cursor=start_cursor,
                    page_size=100,
                )

                pages = response.get("results", [])
                stats["fetched"] += len(pages)

                # Process each page
                for page in pages:
                    try:
                        page_id = page.get("id")

                        # Fetch page content blocks
                        blocks_response = await self.notion_client.get_block_children(page_id)
                        blocks = blocks_response.get("results", [])

                        # Transform to PolicyDocument entity
                        document = await self.document_transformer.from_notion_page(page, blocks)

                        # Check if document exists
                        existing = await self.document_repository.get_by_notion_page_id(document.notion_page_id)

                        if existing:
                            # Update existing document
                            document.id = existing.id
                            document.indexed = False  # Mark for re-indexing
                            await self.document_repository.update(document)
                            stats["updated"] += 1
                            logger.debug(f"Updated document from Notion", document_id=document.id)
                        else:
                            # Create new document
                            await self.document_repository.create(document)
                            stats["created"] += 1
                            logger.debug(f"Created document from Notion", document_id=document.id)

                    except Exception as e:
                        logger.error(f"Failed to sync document", page_id=page.get("id"), error=str(e))
                        stats["errors"] += 1

                # Check for more pages
                has_more = response.get("has_more", False)
                start_cursor = response.get("next_cursor")

            logger.info(
                f"Document sync from Notion completed",
                **stats
            )

            return stats

        except Exception as e:
            logger.error(f"Document sync from Notion failed", error=str(e))
            raise

    async def post_comment_to_notion(
        self,
        ticket: Ticket,
        comment_text: str,
    ) -> dict:
        """
        Post a comment to a Notion page.

        Args:
            ticket: Ticket to comment on
            comment_text: Comment content

        Returns:
            Comment object
        """
        if not ticket.notion_page_id:
            raise ValueError("Ticket has no associated Notion page")

        try:
            rich_text = [{"text": {"content": comment_text}}]

            result = await self.notion_client.create_comment(
                page_id=ticket.notion_page_id,
                rich_text=rich_text,
            )

            logger.info(
                f"Posted comment to Notion",
                ticket_id=ticket.id,
                page_id=ticket.notion_page_id,
            )

            return result

        except Exception as e:
            logger.error(
                f"Failed to post comment to Notion",
                ticket_id=ticket.id,
                error=str(e)
            )
            raise

    async def post_recommendation_comment(
        self,
        ticket: Ticket,
        recommendations: List[dict],
    ) -> dict:
        """
        Post AI recommendations as a comment on Notion page.

        Args:
            ticket: Ticket to comment on
            recommendations: List of recommendation dictionaries

        Returns:
            Comment object
        """
        if not recommendations:
            return {}

        # Build formatted comment text
        comment_parts = ["🤖 AI Ticket Intelligence - Recommendations:\n"]

        for i, rec in enumerate(recommendations, 1):
            rec_type = rec.get("type", "unknown")
            suggested_value = rec.get("suggested_value", "N/A")
            reason = rec.get("reason", "No reason provided")
            confidence = rec.get("confidence", 0.0)

            comment_parts.append(
                f"\n{i}. {rec_type.replace('_', ' ').title()}\n"
                f"   • Suggested: {suggested_value}\n"
                f"   • Reason: {reason}\n"
                f"   • Confidence: {confidence:.0%}"
            )

        comment_text = "\n".join(comment_parts)

        return await self.post_comment_to_notion(ticket, comment_text)

    async def get_unsynced_tickets(self) -> List[Ticket]:
        """
        Get tickets that exist locally but not in Notion.

        Returns:
            List of tickets without Notion page IDs
        """
        # This would require a custom repository method
        # For now, return empty list
        return []
