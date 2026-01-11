"""
Notion data transformers.

Transforms data between Notion API format and domain entities.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from src.core.constants import Priority, TicketStatus
from src.core.exceptions import DataTransformationError
from src.core.logging_config import get_logger
from src.domain.entities.document import PolicyDocument
from src.domain.entities.ticket import Ticket

logger = get_logger(__name__)


class NotionPropertyExtractor:
    """
    Utility for extracting values from Notion properties.

    Handles Notion's complex property structure.
    """

    @staticmethod
    def extract_title(prop: Dict) -> str:
        """Extract text from title property."""
        if not prop or prop.get("type") != "title":
            return ""

        title_array = prop.get("title", [])
        if not title_array:
            return ""

        return "".join(item.get("plain_text", "") for item in title_array)

    @staticmethod
    def extract_rich_text(prop: Dict) -> str:
        """Extract text from rich_text property."""
        if not prop or prop.get("type") != "rich_text":
            return ""

        text_array = prop.get("rich_text", [])
        if not text_array:
            return ""

        return "".join(item.get("plain_text", "") for item in text_array)

    @staticmethod
    def extract_select(prop: Dict) -> Optional[str]:
        """Extract value from select property."""
        if not prop or prop.get("type") != "select":
            return None

        select_obj = prop.get("select")
        if not select_obj:
            return None

        return select_obj.get("name")

    @staticmethod
    def extract_status(prop: Dict) -> Optional[str]:
        """Extract value from status property."""
        if not prop or prop.get("type") != "status":
            return None

        status_obj = prop.get("status")
        if not status_obj:
            return None

        return status_obj.get("name")

    @staticmethod
    def extract_multi_select(prop: Dict) -> List[str]:
        """Extract values from multi_select property."""
        if not prop or prop.get("type") != "multi_select":
            return []

        multi_select_array = prop.get("multi_select", [])
        return [item.get("name") for item in multi_select_array if item.get("name")]

    @staticmethod
    def extract_date(prop: Dict) -> Optional[datetime]:
        """Extract datetime from date property."""
        if not prop or prop.get("type") != "date":
            return None

        date_obj = prop.get("date")
        if not date_obj:
            return None

        start = date_obj.get("start")
        if not start:
            return None

        try:
            return datetime.fromisoformat(start.replace("Z", "+00:00"))
        except Exception as e:
            logger.warning(f"Failed to parse date: {start}", error=str(e))
            return None

    @staticmethod
    def extract_number(prop: Dict) -> Optional[float]:
        """Extract number from number property."""
        if not prop or prop.get("type") != "number":
            return None

        return prop.get("number")

    @staticmethod
    def extract_checkbox(prop: Dict) -> bool:
        """Extract boolean from checkbox property."""
        if not prop or prop.get("type") != "checkbox":
            return False

        return prop.get("checkbox", False)

    @staticmethod
    def extract_people(prop: Dict) -> List[str]:
        """Extract user IDs from people property."""
        if not prop or prop.get("type") != "people":
            return []

        people_array = prop.get("people", [])
        return [person.get("id") for person in people_array if person.get("id")]


class NotionTicketTransformer:
    """
    Transformer for Notion pages to Ticket entities.

    Maps Notion database pages to domain Ticket objects.
    """

    def __init__(self):
        """Initialize transformer."""
        self.extractor = NotionPropertyExtractor()

    def from_notion_page(self, page: Dict) -> Ticket:
        """
        Transform Notion page to Ticket entity.

        Args:
            page: Notion page object

        Returns:
            Ticket domain entity

        Raises:
            DataTransformationError: If transformation fails
        """
        try:
            properties = page.get("properties", {})
            page_id = page.get("id")

            # Extract required fields
            title = self.extractor.extract_title(properties.get("Title", {}))
            if not title:
                title = self.extractor.extract_title(properties.get("Name", {}))

            description = self.extractor.extract_rich_text(properties.get("Description", {}))

            category = self.extractor.extract_select(properties.get("Category", {})) or "General"

            priority_str = self.extractor.extract_select(properties.get("Priority", {}))
            priority = self._parse_priority(priority_str)

            status_str = self.extractor.extract_status(properties.get("Status", {}))
            status = self._parse_status(status_str)

            created_by = self.extractor.extract_rich_text(properties.get("Created By", {})) or "unknown"

            # Extract optional fields
            sla_hours = self.extractor.extract_number(properties.get("SLA Hours", {}))
            assigned_team = self.extractor.extract_select(properties.get("Assigned Team", {}))
            assigned_to = self.extractor.extract_rich_text(properties.get("Assigned To", {}))

            tags = self.extractor.extract_multi_select(properties.get("Tags", {}))

            # Extract dates
            created_time = page.get("created_time")
            created_at = datetime.fromisoformat(created_time.replace("Z", "+00:00")) if created_time else datetime.utcnow()

            last_edited_time = page.get("last_edited_time")
            updated_at = datetime.fromisoformat(last_edited_time.replace("Z", "+00:00")) if last_edited_time else datetime.utcnow()

            # Create ticket
            ticket = Ticket(
                id=page_id.replace("-", ""),  # Remove hyphens for consistency
                title=title,
                description=description or "No description provided",
                category=category,
                priority=priority,
                status=status,
                created_by=created_by,
                created_at=created_at,
                updated_at=updated_at,
                sla_response_time_hours=int(sla_hours) if sla_hours else None,
                assigned_team=assigned_team,
                assigned_to=assigned_to,
                notion_page_id=page_id,
                tags=tags,
                metadata={"notion_url": page.get("url", "")},
            )

            logger.debug(f"Transformed Notion page to Ticket", page_id=page_id, ticket_id=ticket.id)
            return ticket

        except Exception as e:
            logger.error(f"Failed to transform Notion page to Ticket", error=str(e))
            raise DataTransformationError(f"Ticket transformation failed: {str(e)}") from e

    def to_notion_properties(self, ticket: Ticket) -> Dict[str, Any]:
        """
        Transform Ticket entity to Notion properties.

        Args:
            ticket: Ticket domain entity

        Returns:
            Notion properties dictionary
        """
        properties: Dict[str, Any] = {
            "Title": {
                "title": [{"text": {"content": ticket.title}}]
            },
            "Description": {
                "rich_text": [{"text": {"content": ticket.description}}]
            },
            "Category": {
                "select": {"name": ticket.category}
            },
            "Priority": {
                "select": {"name": self._format_priority(ticket.priority)}
            },
            "Status": {
                "status": {"name": self._format_status(ticket.status)}
            },
            "Created By": {
                "rich_text": [{"text": {"content": ticket.created_by}}]
            },
        }

        # Optional fields
        if ticket.sla_response_time_hours:
            properties["SLA Hours"] = {
                "number": ticket.sla_response_time_hours
            }

        if ticket.assigned_team:
            properties["Assigned Team"] = {
                "select": {"name": ticket.assigned_team}
            }

        if ticket.assigned_to:
            properties["Assigned To"] = {
                "rich_text": [{"text": {"content": ticket.assigned_to}}]
            }

        if ticket.tags:
            properties["Tags"] = {
                "multi_select": [{"name": tag} for tag in ticket.tags]
            }

        return properties

    def _parse_priority(self, priority_str: Optional[str]) -> Priority:
        """Parse Notion priority to Priority enum."""
        if not priority_str:
            return Priority.MEDIUM

        priority_map = {
            "critical": Priority.CRITICAL,
            "high": Priority.HIGH,
            "medium": Priority.MEDIUM,
            "low": Priority.LOW,
        }

        return priority_map.get(priority_str.lower(), Priority.MEDIUM)

    def _parse_status(self, status_str: Optional[str]) -> TicketStatus:
        """Parse Notion status to TicketStatus enum."""
        if not status_str:
            return TicketStatus.OPEN

        status_map = {
            "open": TicketStatus.OPEN,
            "in progress": TicketStatus.IN_PROGRESS,
            "resolved": TicketStatus.RESOLVED,
            "closed": TicketStatus.CLOSED,
        }

        return status_map.get(status_str.lower(), TicketStatus.OPEN)

    def _format_priority(self, priority: Priority) -> str:
        """Format Priority enum for Notion."""
        return priority.value.capitalize()

    def _format_status(self, status: TicketStatus) -> str:
        """Format TicketStatus enum for Notion."""
        status_map = {
            TicketStatus.OPEN: "Open",
            TicketStatus.IN_PROGRESS: "In Progress",
            TicketStatus.RESOLVED: "Resolved",
            TicketStatus.CLOSED: "Closed",
        }
        return status_map.get(status, "Open")


class NotionDocumentTransformer:
    """
    Transformer for Notion pages to PolicyDocument entities.

    Maps Notion pages to domain PolicyDocument objects.
    """

    def __init__(self):
        """Initialize transformer."""
        self.extractor = NotionPropertyExtractor()

    async def from_notion_page(
        self,
        page: Dict,
        content_blocks: Optional[List[Dict]] = None,
    ) -> PolicyDocument:
        """
        Transform Notion page to PolicyDocument entity.

        Args:
            page: Notion page object
            content_blocks: Page content blocks (if already fetched)

        Returns:
            PolicyDocument domain entity

        Raises:
            DataTransformationError: If transformation fails
        """
        try:
            properties = page.get("properties", {})
            page_id = page.get("id")

            # Extract title
            title = self.extractor.extract_title(properties.get("Title", {}))
            if not title:
                title = self.extractor.extract_title(properties.get("Name", {}))

            # Extract or build content
            if content_blocks:
                content = self._blocks_to_text(content_blocks)
            else:
                content = self.extractor.extract_rich_text(properties.get("Content", {}))

            if not content:
                content = "No content available"

            category = self.extractor.extract_select(properties.get("Category", {})) or "General"
            version = self.extractor.extract_rich_text(properties.get("Version", {})) or "1.0"
            author = self.extractor.extract_rich_text(properties.get("Author", {}))
            tags = self.extractor.extract_multi_select(properties.get("Tags", {}))

            # Dates
            created_time = page.get("created_time")
            created_at = datetime.fromisoformat(created_time.replace("Z", "+00:00")) if created_time else datetime.utcnow()

            last_edited_time = page.get("last_edited_time")
            updated_at = datetime.fromisoformat(last_edited_time.replace("Z", "+00:00")) if last_edited_time else datetime.utcnow()

            # Create document
            document = PolicyDocument(
                id=page_id.replace("-", ""),
                title=title,
                content=content,
                category=category,
                version=version,
                created_at=created_at,
                updated_at=updated_at,
                author=author,
                notion_page_id=page_id,
                tags=tags,
                metadata={"notion_url": page.get("url", "")},
            )

            logger.debug(f"Transformed Notion page to PolicyDocument", page_id=page_id)
            return document

        except Exception as e:
            logger.error(f"Failed to transform Notion page to PolicyDocument", error=str(e))
            raise DataTransformationError(f"Document transformation failed: {str(e)}") from e

    def _blocks_to_text(self, blocks: List[Dict]) -> str:
        """
        Convert Notion blocks to plain text.

        Args:
            blocks: List of Notion block objects

        Returns:
            Plain text content
        """
        text_parts = []

        for block in blocks:
            block_type = block.get("type")
            block_data = block.get(block_type, {})

            if block_type in ["paragraph", "heading_1", "heading_2", "heading_3"]:
                rich_text = block_data.get("rich_text", [])
                text = "".join(item.get("plain_text", "") for item in rich_text)
                if text:
                    text_parts.append(text)

            elif block_type == "bulleted_list_item":
                rich_text = block_data.get("rich_text", [])
                text = "".join(item.get("plain_text", "") for item in rich_text)
                if text:
                    text_parts.append(f"• {text}")

            elif block_type == "numbered_list_item":
                rich_text = block_data.get("rich_text", [])
                text = "".join(item.get("plain_text", "") for item in rich_text)
                if text:
                    text_parts.append(text)

            elif block_type == "code":
                rich_text = block_data.get("rich_text", [])
                text = "".join(item.get("plain_text", "") for item in rich_text)
                if text:
                    text_parts.append(f"```\n{text}\n```")

        return "\n\n".join(text_parts)
