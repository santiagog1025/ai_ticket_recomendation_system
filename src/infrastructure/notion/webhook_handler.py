"""
Notion webhook handler.

Processes webhook events from Notion for real-time updates.
"""

import hashlib
import hmac
from typing import Any, Dict, Optional

from src.core.config import get_settings
from src.core.exceptions import WebhookValidationError
from src.core.logging_config import get_logger
from src.domain.repositories.ticket_repository import TicketRepository
from src.infrastructure.notion.client import NotionClient
from src.infrastructure.notion.transformers import NotionTicketTransformer

logger = get_logger(__name__)


class NotionWebhookHandler:
    """
    Handler for Notion webhook events.

    Processes real-time updates from Notion when pages are created/updated/deleted.
    """

    def __init__(
        self,
        notion_client: NotionClient,
        ticket_repository: TicketRepository,
        webhook_secret: Optional[str] = None,
    ):
        """
        Initialize webhook handler.

        Args:
            notion_client: Notion API client
            ticket_repository: Ticket repository
            webhook_secret: Secret for webhook signature validation
        """
        self.notion_client = notion_client
        self.ticket_repository = ticket_repository
        self.ticket_transformer = NotionTicketTransformer()

        settings = get_settings()
        self.webhook_secret = webhook_secret or settings.NOTION_WEBHOOK_SECRET

    def validate_signature(
        self,
        payload: bytes,
        signature: str,
        timestamp: str,
    ) -> bool:
        """
        Validate webhook signature.

        Args:
            payload: Request body bytes
            signature: Signature from request headers
            timestamp: Timestamp from request headers

        Returns:
            True if signature is valid

        Raises:
            WebhookValidationError: If validation fails
        """
        if not self.webhook_secret:
            logger.warning("Webhook secret not configured, skipping signature validation")
            return True

        try:
            # Notion webhook signature format: v0={hash}
            if not signature.startswith("v0="):
                raise WebhookValidationError("Invalid signature format")

            expected_signature = signature[3:]  # Remove "v0=" prefix

            # Create signature
            message = f"{timestamp}.{payload.decode('utf-8')}"
            computed_signature = hmac.new(
                self.webhook_secret.encode(),
                message.encode(),
                hashlib.sha256,
            ).hexdigest()

            # Compare signatures
            if not hmac.compare_digest(computed_signature, expected_signature):
                raise WebhookValidationError("Signature mismatch")

            logger.debug("Webhook signature validated successfully")
            return True

        except Exception as e:
            logger.error(f"Webhook signature validation failed", error=str(e))
            raise WebhookValidationError(f"Signature validation failed: {str(e)}") from e

    async def handle_webhook_event(
        self,
        event: Dict[str, Any],
    ) -> dict:
        """
        Handle a webhook event from Notion.

        Args:
            event: Webhook event payload

        Returns:
            Processing result
        """
        event_type = event.get("type")
        event_data = event.get("data", {})

        logger.info(f"Processing Notion webhook event", event_type=event_type)

        result = {
            "event_type": event_type,
            "processed": False,
            "action": None,
            "error": None,
        }

        try:
            if event_type == "page.created":
                result.update(await self._handle_page_created(event_data))
            elif event_type == "page.updated":
                result.update(await self._handle_page_updated(event_data))
            elif event_type == "page.deleted":
                result.update(await self._handle_page_deleted(event_data))
            elif event_type == "database.created":
                result.update(await self._handle_database_created(event_data))
            elif event_type == "database.updated":
                result.update(await self._handle_database_updated(event_data))
            else:
                logger.warning(f"Unhandled webhook event type: {event_type}")
                result["action"] = "ignored"

            result["processed"] = True
            logger.info(f"Webhook event processed", event_type=event_type, action=result.get("action"))

        except Exception as e:
            logger.error(f"Failed to process webhook event", event_type=event_type, error=str(e))
            result["error"] = str(e)

        return result

    async def _handle_page_created(self, data: Dict) -> dict:
        """
        Handle page.created event.

        Args:
            data: Event data

        Returns:
            Processing result
        """
        page_id = data.get("id")

        # Fetch full page data
        page = await self.notion_client.get_page(page_id)

        # Check if it's a ticket page (has ticket properties)
        if self._is_ticket_page(page):
            ticket = self.ticket_transformer.from_notion_page(page)
            await self.ticket_repository.create(ticket)

            logger.info(f"Created ticket from webhook", ticket_id=ticket.id, page_id=page_id)

            return {
                "action": "ticket_created",
                "ticket_id": ticket.id,
                "page_id": page_id,
            }

        return {"action": "page_created_ignored"}

    async def _handle_page_updated(self, data: Dict) -> dict:
        """
        Handle page.updated event.

        Args:
            data: Event data

        Returns:
            Processing result
        """
        page_id = data.get("id")

        # Fetch full page data
        page = await self.notion_client.get_page(page_id)

        # Check if it's a ticket page
        if self._is_ticket_page(page):
            # Check if ticket exists
            existing = await self.ticket_repository.get_by_notion_page_id(page_id)

            if existing:
                # Update existing ticket
                ticket = self.ticket_transformer.from_notion_page(page)
                ticket.id = existing.id  # Preserve internal ID
                await self.ticket_repository.update(ticket)

                logger.info(f"Updated ticket from webhook", ticket_id=ticket.id, page_id=page_id)

                return {
                    "action": "ticket_updated",
                    "ticket_id": ticket.id,
                    "page_id": page_id,
                }
            else:
                # Create new ticket (page was likely just added to database)
                ticket = self.ticket_transformer.from_notion_page(page)
                await self.ticket_repository.create(ticket)

                logger.info(f"Created ticket from webhook (page updated)", ticket_id=ticket.id, page_id=page_id)

                return {
                    "action": "ticket_created",
                    "ticket_id": ticket.id,
                    "page_id": page_id,
                }

        return {"action": "page_updated_ignored"}

    async def _handle_page_deleted(self, data: Dict) -> dict:
        """
        Handle page.deleted event.

        Args:
            data: Event data

        Returns:
            Processing result
        """
        page_id = data.get("id")

        # Try to find and delete ticket
        existing = await self.ticket_repository.get_by_notion_page_id(page_id)

        if existing:
            await self.ticket_repository.delete(existing.id)

            logger.info(f"Deleted ticket from webhook", ticket_id=existing.id, page_id=page_id)

            return {
                "action": "ticket_deleted",
                "ticket_id": existing.id,
                "page_id": page_id,
            }

        return {"action": "page_deleted_ignored"}

    async def _handle_database_created(self, data: Dict) -> dict:
        """
        Handle database.created event.

        Args:
            data: Event data

        Returns:
            Processing result
        """
        database_id = data.get("id")

        logger.info(f"New Notion database created", database_id=database_id)

        return {
            "action": "database_created",
            "database_id": database_id,
        }

    async def _handle_database_updated(self, data: Dict) -> dict:
        """
        Handle database.updated event.

        Args:
            data: Event data

        Returns:
            Processing result
        """
        database_id = data.get("id")

        logger.info(f"Notion database updated", database_id=database_id)

        return {
            "action": "database_updated",
            "database_id": database_id,
        }

    def _is_ticket_page(self, page: Dict) -> bool:
        """
        Check if a page is a ticket page.

        Args:
            page: Notion page object

        Returns:
            True if page has ticket properties
        """
        properties = page.get("properties", {})

        # Check for ticket-specific properties
        ticket_properties = ["Title", "Description", "Category", "Priority", "Status"]

        # Page is a ticket if it has at least 3 of the expected properties
        matches = sum(1 for prop in ticket_properties if prop in properties)

        return matches >= 3
