"""
Notion API client.

Provides HTTP client for interacting with Notion API.
"""

from typing import Any, Dict, List, Optional

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from src.core.config import get_settings
from src.core.exceptions import NotionAPIError
from src.core.logging_config import get_logger

logger = get_logger(__name__)


class NotionClient:
    """
    Client for Notion API.

    Handles authentication, rate limiting, and error handling for Notion API requests.
    """

    BASE_URL = "https://api.notion.com/v1"
    NOTION_VERSION = "2022-06-28"

    def __init__(self, api_key: str = None):
        """
        Initialize Notion client.

        Args:
            api_key: Notion integration token (if None, uses settings)
        """
        settings = get_settings()
        self.api_key = api_key or settings.NOTION_API_KEY

        # Create HTTP client with default headers
        self.client = httpx.AsyncClient(
            base_url=self.BASE_URL,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Notion-Version": self.NOTION_VERSION,
                "Content-Type": "application/json",
            },
            timeout=30.0,
        )

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()

    async def __aenter__(self):
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    async def _request(
        self,
        method: str,
        endpoint: str,
        json_data: Optional[Dict] = None,
        params: Optional[Dict] = None,
    ) -> Dict[str, Any]:
        """
        Make HTTP request to Notion API.

        Args:
            method: HTTP method (GET, POST, PATCH, DELETE)
            endpoint: API endpoint
            json_data: JSON payload
            params: Query parameters

        Returns:
            Response JSON

        Raises:
            NotionAPIError: If request fails
        """
        try:
            response = await self.client.request(
                method=method,
                url=endpoint,
                json=json_data,
                params=params,
            )

            # Check for errors
            if response.status_code >= 400:
                error_data = response.json() if response.text else {}
                error_message = error_data.get("message", response.text)
                logger.error(
                    f"Notion API error: {response.status_code} - {error_message}",
                    status_code=response.status_code,
                    endpoint=endpoint,
                )
                raise NotionAPIError(
                    f"Notion API error ({response.status_code}): {error_message}"
                )

            result = response.json()
            logger.debug(f"Notion API request successful: {method} {endpoint}")
            return result

        except httpx.HTTPError as e:
            logger.error(f"HTTP error during Notion API request", error=str(e))
            raise NotionAPIError(f"HTTP error: {str(e)}") from e
        except Exception as e:
            logger.error(f"Unexpected error during Notion API request", error=str(e))
            raise NotionAPIError(f"Unexpected error: {str(e)}") from e

    # Database Operations

    async def query_database(
        self,
        database_id: str,
        filter_conditions: Optional[Dict] = None,
        sorts: Optional[List[Dict]] = None,
        start_cursor: Optional[str] = None,
        page_size: int = 100,
    ) -> Dict[str, Any]:
        """
        Query a Notion database.

        Args:
            database_id: Database ID
            filter_conditions: Filter object
            sorts: Sort criteria
            start_cursor: Pagination cursor
            page_size: Number of results per page

        Returns:
            Query results with pages
        """
        payload: Dict[str, Any] = {"page_size": page_size}

        if filter_conditions:
            payload["filter"] = filter_conditions
        if sorts:
            payload["sorts"] = sorts
        if start_cursor:
            payload["start_cursor"] = start_cursor

        result = await self._request(
            method="POST",
            endpoint=f"/databases/{database_id}/query",
            json_data=payload,
        )

        logger.info(
            f"Queried Notion database: {database_id}",
            results_count=len(result.get("results", [])),
            has_more=result.get("has_more", False),
        )

        return result

    async def get_database(self, database_id: str) -> Dict[str, Any]:
        """
        Retrieve database metadata.

        Args:
            database_id: Database ID

        Returns:
            Database metadata
        """
        return await self._request(
            method="GET",
            endpoint=f"/databases/{database_id}",
        )

    # Page Operations

    async def get_page(self, page_id: str) -> Dict[str, Any]:
        """
        Retrieve a page by ID.

        Args:
            page_id: Page ID

        Returns:
            Page object
        """
        return await self._request(
            method="GET",
            endpoint=f"/pages/{page_id}",
        )

    async def create_page(
        self,
        parent: Dict[str, str],
        properties: Dict[str, Any],
        children: Optional[List[Dict]] = None,
    ) -> Dict[str, Any]:
        """
        Create a new page.

        Args:
            parent: Parent object (database_id or page_id)
            properties: Page properties
            children: Page content blocks

        Returns:
            Created page object
        """
        payload: Dict[str, Any] = {
            "parent": parent,
            "properties": properties,
        }

        if children:
            payload["children"] = children

        result = await self._request(
            method="POST",
            endpoint="/pages",
            json_data=payload,
        )

        logger.info(f"Created Notion page", page_id=result.get("id"))
        return result

    async def update_page(
        self,
        page_id: str,
        properties: Dict[str, Any],
        archived: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """
        Update a page's properties.

        Args:
            page_id: Page ID
            properties: Updated properties
            archived: Archive status

        Returns:
            Updated page object
        """
        payload: Dict[str, Any] = {"properties": properties}

        if archived is not None:
            payload["archived"] = archived

        result = await self._request(
            method="PATCH",
            endpoint=f"/pages/{page_id}",
            json_data=payload,
        )

        logger.info(f"Updated Notion page", page_id=page_id)
        return result

    # Block Operations

    async def get_block_children(
        self,
        block_id: str,
        start_cursor: Optional[str] = None,
        page_size: int = 100,
    ) -> Dict[str, Any]:
        """
        Retrieve children blocks of a block.

        Args:
            block_id: Block ID
            start_cursor: Pagination cursor
            page_size: Number of results per page

        Returns:
            Block children
        """
        params = {"page_size": page_size}
        if start_cursor:
            params["start_cursor"] = start_cursor

        return await self._request(
            method="GET",
            endpoint=f"/blocks/{block_id}/children",
            params=params,
        )

    async def append_block_children(
        self,
        block_id: str,
        children: List[Dict],
    ) -> Dict[str, Any]:
        """
        Append children blocks to a block.

        Args:
            block_id: Parent block ID
            children: List of block objects to append

        Returns:
            Result with appended blocks
        """
        return await self._request(
            method="PATCH",
            endpoint=f"/blocks/{block_id}/children",
            json_data={"children": children},
        )

    # Comment Operations

    async def create_comment(
        self,
        page_id: str,
        rich_text: List[Dict],
        discussion_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Create a comment on a page.

        Args:
            page_id: Page ID
            rich_text: Comment content
            discussion_id: Discussion thread ID (for replies)

        Returns:
            Created comment object
        """
        payload: Dict[str, Any] = {
            "parent": {"page_id": page_id},
            "rich_text": rich_text,
        }

        if discussion_id:
            payload["discussion_id"] = discussion_id

        result = await self._request(
            method="POST",
            endpoint="/comments",
            json_data=payload,
        )

        logger.info(f"Created comment on page", page_id=page_id)
        return result

    async def get_comments(
        self,
        page_id: str,
        start_cursor: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Retrieve comments for a page.

        Args:
            page_id: Page ID
            start_cursor: Pagination cursor

        Returns:
            Comments list
        """
        params = {"block_id": page_id}
        if start_cursor:
            params["start_cursor"] = start_cursor

        return await self._request(
            method="GET",
            endpoint="/comments",
            params=params,
        )

    # User Operations

    async def get_user(self, user_id: str) -> Dict[str, Any]:
        """
        Retrieve user information.

        Args:
            user_id: User ID

        Returns:
            User object
        """
        return await self._request(
            method="GET",
            endpoint=f"/users/{user_id}",
        )

    async def list_users(
        self,
        start_cursor: Optional[str] = None,
        page_size: int = 100,
    ) -> Dict[str, Any]:
        """
        List all users in workspace.

        Args:
            start_cursor: Pagination cursor
            page_size: Number of results per page

        Returns:
            Users list
        """
        params = {"page_size": page_size}
        if start_cursor:
            params["start_cursor"] = start_cursor

        return await self._request(
            method="GET",
            endpoint="/users",
            params=params,
        )

    # Search

    async def search(
        self,
        query: Optional[str] = None,
        filter_value: Optional[str] = None,
        sort: Optional[Dict] = None,
        start_cursor: Optional[str] = None,
        page_size: int = 100,
    ) -> Dict[str, Any]:
        """
        Search pages and databases.

        Args:
            query: Search query
            filter_value: Filter by object type (page/database)
            sort: Sort criteria
            start_cursor: Pagination cursor
            page_size: Number of results per page

        Returns:
            Search results
        """
        payload: Dict[str, Any] = {"page_size": page_size}

        if query:
            payload["query"] = query
        if filter_value:
            payload["filter"] = {"value": filter_value, "property": "object"}
        if sort:
            payload["sort"] = sort
        if start_cursor:
            payload["start_cursor"] = start_cursor

        return await self._request(
            method="POST",
            endpoint="/search",
            json_data=payload,
        )
