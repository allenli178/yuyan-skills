#!/usr/bin/env python3
"""
FastMCP API Integration Example - Real HTTP Requests.

This example demonstrates how to integrate real external APIs into your MCP server
using httpx.AsyncClient for async HTTP requests, following FastMCP best practices.

Key concepts covered:
- Shared API client with authentication
- Error handling with ToolError and ResourceError
- Input validation with Pydantic Field constraints
- Pagination implementation
- Response format support (JSON/Markdown)
- Rate limiting awareness
"""

from typing import Optional, List, Dict, Any, Annotated
from enum import Enum
from dataclasses import dataclass
import json
import httpx
from fastmcp import FastMCP, Context
from fastmcp.exceptions import ToolError, ResourceError
from fastmcp.tools.tool import ToolResult
from pydantic import Field
from mcp.types import TextContent


# =============================================================================
# Configuration Constants
# =============================================================================

# Use environment variables in production!
API_BASE_URL = "https://jsonplaceholder.typicode.com"  # Free test API
API_TIMEOUT = 30.0
CHARACTER_LIMIT = 25000  # Maximum response size to prevent overwhelming clients


# =============================================================================
# Server Initialization
# =============================================================================

mcp = FastMCP(
    name="api_integration_example",
    instructions="""
        This server demonstrates real API integration using httpx.AsyncClient.
        
        Available tools:
        - api_get_posts: Fetch blog posts with pagination
        - api_get_post_by_id: Get a specific post by ID
        - api_get_user_posts: Get all posts by a specific user
        
        All tools support both JSON and Markdown response formats.
        Use pagination parameters (limit, offset) to control result sizes.
    """,
    version="1.0.0",
    website_url="https://example.com/api-integration-example",
    strict_input_validation=False,
    mask_error_details=True,  # Production: hide internal errors
    on_duplicate="error"
)


# =============================================================================
# Data Models
# =============================================================================

@dataclass
class Post:
    """Blog post data structure."""
    id: int
    userId: int
    title: str
    body: str


@dataclass
class User:
    """User data structure."""
    id: int
    name: str
    username: str
    email: str


class ResponseFormat(str, Enum):
    """Output format for tool responses."""
    MARKDOWN = "markdown"
    JSON = "json"


# =============================================================================
# Shared API Client Functions
# =============================================================================

async def _make_api_request(
    endpoint: str,
    method: str = "GET",
    params: Optional[Dict[str, Any]] = None,
    timeout: float = API_TIMEOUT
) -> Any:
    """
    Reusable function for all API calls.
    
    This function centralizes HTTP client configuration, error handling,
    and request/response processing. All tools should use this function
    instead of creating their own httpx clients.
    
    Args:
        endpoint: API endpoint path (e.g., "posts", "users/1")
        method: HTTP method (GET, POST, PUT, DELETE)
        params: Optional query parameters
        timeout: Request timeout in seconds
    
    Returns:
        Parsed JSON response or raw response text
    
    Raises:
        httpx.HTTPStatusError: On HTTP error status codes
        httpx.TimeoutException: On request timeout
        httpx.RequestError: On network errors
    """
    async with httpx.AsyncClient() as client:
        response = await client.request(
            method,
            f"{API_BASE_URL}/{endpoint}",
            params=params,
            timeout=timeout
        )
        # Raise exception for error status codes
        response.raise_for_status()
        return response.json()


def _format_api_error(error: Exception, context: str = "") -> str:
    """
    Format API errors into user-friendly messages.
    
    Args:
        error: The caught exception
        context: Additional context about what operation failed
    
    Returns:
        Human-readable error message with suggested next steps
    """
    if isinstance(error, httpx.HTTPStatusError):
        status = error.response.status_code
        if status == 404:
            return f"Error: Resource not found. {context} Please check the ID is correct."
        elif status == 403:
            return "Error: Permission denied. You don't have access to this resource."
        elif status == 429:
            return "Error: Rate limit exceeded. Please wait before making more requests."
        elif status >= 500:
            return f"Error: Service temporarily unavailable (status {status}). Please try again later."
        return f"Error: API request failed with status {status}"
    
    elif isinstance(error, httpx.TimeoutException):
        return "Error: Request timed out. Please try again or reduce the limit parameter."
    
    elif isinstance(error, httpx.RequestError):
        return f"Error: Network error occurred. Please check your connection and try again."
    
    return f"Error: Unexpected error occurred: {type(error).__name__}"


# =============================================================================
# Tool Implementations
# =============================================================================

@mcp.tool(
    name="api_get_posts",
    tags={"posts", "read-only"},
    annotations={
        "title": "Get Blog Posts",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True
    },
    timeout=30.0
)
async def api_get_posts(
    limit: Annotated[int, Field(description="Maximum results to return", ge=1, le=100)] = 20,
    offset: Annotated[int, Field(description="Number of results to skip for pagination", ge=0)] = 0,
    response_format: ResponseFormat = ResponseFormat.MARKDOWN
) -> ToolResult:
    """
    Fetch blog posts from the API with pagination support.
    
    This tool demonstrates:
    - Real HTTP API integration using httpx.AsyncClient
    - Proper pagination implementation
    - Dual response format support (JSON/Markdown)
    - Comprehensive error handling
    
    Args:
        limit: Maximum number of posts to return (1-100, default: 20)
        offset: Number of posts to skip for pagination (default: 0)
        response_format: Output format - 'markdown' for human-readable or 'json' for machine-readable
    
    Returns:
        ToolResult containing:
        - content: Human-readable Markdown or JSON string
        - structured_content: Machine-readable dict with posts and pagination metadata
    
    Pagination:
        The API returns all posts, so we implement client-side pagination.
        For large datasets, consider server-side pagination in your API.
    
    Example Usage:
        - First page: limit=20, offset=0
        - Second page: limit=20, offset=20
        - Check has_more to see if more pages exist
    """
    try:
        # Fetch all posts from API (in production, use server-side pagination)
        all_posts = await _make_api_request("posts")
        
        total_count = len(all_posts)
        
        # Apply client-side pagination
        paginated_posts = all_posts[offset:offset + limit]
        
        # Calculate pagination metadata
        has_more = offset + len(paginated_posts) < total_count
        next_offset = offset + len(paginated_posts) if has_more else None
        
        # Format response based on requested format
        if response_format == ResponseFormat.MARKDOWN:
            lines = [f"# Blog Posts", ""]
            if not paginated_posts:
                lines.append("No posts found.")
            else:
                lines.append(f"Found {total_count} posts total (showing {len(paginated_posts)} from offset {offset})")
                if has_more:
                    lines.append(f"*Use offset={next_offset} to see more posts*")
                lines.append("")
                
                for post in paginated_posts:
                    lines.append(f"## {post['title']}")
                    lines.append(f"**Post ID**: {post['id']} | **Author ID**: {post['userId']}")
                    lines.append("")
                    # Truncate long bodies for readability
                    body = post['body']
                    if len(body) > 200:
                        body = body[:200] + "..."
                    lines.append(body)
                    lines.append("")
            
            content_text = "\n".join(lines)
        else:
            # JSON format with full metadata
            content_text = json.dumps({
                "total": total_count,
                "count": len(paginated_posts),
                "offset": offset,
                "has_more": has_more,
                "next_offset": next_offset,
                "posts": paginated_posts
            }, indent=2)
        
        # Apply character limit truncation to prevent overwhelming LLM context
        was_truncated = len(content_text) > CHARACTER_LIMIT
        if was_truncated:
            content_text = content_text[:CHARACTER_LIMIT] + f"\n\n... [Response truncated at {CHARACTER_LIMIT} characters. Use pagination to retrieve more results.]"
        
        return ToolResult(
            content=[TextContent(type="text", text=content_text)],
            structured_content={
                "total": total_count,
                "count": len(paginated_posts),
                "offset": offset,
                "has_more": has_more,
                "next_offset": next_offset,
                "posts": paginated_posts
            },
            meta={
                "source": API_BASE_URL,
                "pagination": {
                    "total": total_count,
                    "returned": len(paginated_posts),
                    "offset": offset,
                    "has_more": has_more
                }
            }
        )
    
    except Exception as e:
        raise ToolError(_format_api_error(e, "Failed to fetch posts. "))


@mcp.tool(
    name="api_get_post_by_id",
    tags={"posts", "read-only"},
    annotations={
        "title": "Get Post by ID",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True
    },
    timeout=30.0
)
async def api_get_post_by_id(
    post_id: Annotated[int, Field(description="ID of the post to retrieve", ge=1)],
    response_format: ResponseFormat = ResponseFormat.MARKDOWN
) -> ToolResult:
    """
    Fetch a specific blog post by its ID.
    
    This tool demonstrates:
    - Single resource retrieval
    - 404 error handling
    - Structured output with dataclass
    
    Args:
        post_id: ID of the post to retrieve (must be >= 1)
        response_format: Output format - 'markdown' for human-readable or 'json' for machine-readable
    
    Returns:
        ToolResult containing the post data
    
    Error Handling:
        - Returns ToolError if post not found (404)
        - Returns ToolError if network error occurs
    """
    try:
        post_data = await _make_api_request(f"posts/{post_id}")
        
        if response_format == ResponseFormat.MARKDOWN:
            content_text = (
                f"# {post_data['title']}\n\n"
                f"**Post ID**: {post_data['id']}  \n"
                f"**Author ID**: {post_data['userId']}\n\n"
                f"{post_data['body']}"
            )
        else:
            content_text = json.dumps(post_data, indent=2)
        
        return ToolResult(
            content=[TextContent(type="text", text=content_text)],
            structured_content=post_data,
            meta={"source": API_BASE_URL, "post_id": post_id}
        )
    
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 404:
            raise ToolError(f"Post with ID {post_id} not found. Please check the ID is correct.")
        raise ToolError(_format_api_error(e, f"Failed to fetch post {post_id}. "))
    
    except Exception as e:
        raise ToolError(_format_api_error(e, f"Failed to fetch post {post_id}. "))


@mcp.tool(
    name="api_get_user_posts",
    tags={"posts", "users", "read-only"},
    annotations={
        "title": "Get User's Posts",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True
    },
    timeout=30.0
)
async def api_get_user_posts(
    user_id: Annotated[int, Field(description="ID of the user", ge=1)],
    limit: Annotated[int, Field(description="Maximum results to return", ge=1, le=100)] = 20,
    offset: Annotated[int, Field(description="Number of results to skip", ge=0)] = 0,
    response_format: ResponseFormat = ResponseFormat.MARKDOWN
) -> ToolResult:
    """
    Fetch all blog posts by a specific user ID.
    
    This tool demonstrates:
    - Multi-step API calls (fetch user info, then posts)
    - Cross-resource data aggregation
    - Filtering with pagination
    
    Args:
        user_id: ID of the user whose posts to fetch
        limit: Maximum posts to return (1-100, default: 20)
        offset: Pagination offset (default: 0)
        response_format: Output format
    
    Returns:
        ToolResult with user info and their posts
    
    Example:
        To get first 10 posts from user 5:
        api_get_user_posts(user_id=5, limit=10, offset=0)
    """
    try:
        # Step 1: Fetch user information
        try:
            user_data = await _make_api_request(f"users/{user_id}")
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                raise ToolError(f"User with ID {user_id} not found. Please check the user ID.")
            raise
        
        # Step 2: Fetch all posts by this user
        all_posts = await _make_api_request("posts", params={"userId": user_id})
        
        total_count = len(all_posts)
        paginated_posts = all_posts[offset:offset + limit]
        has_more = offset + len(paginated_posts) < total_count
        next_offset = offset + len(paginated_posts) if has_more else None
        
        if response_format == ResponseFormat.MARKDOWN:
            lines = [f"# Posts by {user_data['name']} (@{user_data['username']})", ""]
            lines.append(f"**User ID**: {user_id} | **Email**: {user_data['email']}")
            lines.append("")
            
            if not paginated_posts:
                lines.append("No posts found for this user.")
            else:
                lines.append(f"Found {total_count} posts total (showing {len(paginated_posts)} from offset {offset})")
                if has_more:
                    lines.append(f"*Use offset={next_offset} to see more posts*")
                lines.append("")
                
                for i, post in enumerate(paginated_posts, start=1):
                    lines.append(f"## {i}. {post['title']}")
                    lines.append(f"**Post ID**: {post['id']}")
                    body = post['body']
                    if len(body) > 150:
                        body = body[:150] + "..."
                    lines.append(f"{body}\n")
            
            content_text = "\n".join(lines)
        else:
            content_text = json.dumps({
                "user": user_data,
                "total_posts": total_count,
                "count": len(paginated_posts),
                "offset": offset,
                "has_more": has_more,
                "next_offset": next_offset,
                "posts": paginated_posts
            }, indent=2)
        
        return ToolResult(
            content=[TextContent(type="text", text=content_text)],
            structured_content={
                "user": user_data,
                "total_posts": total_count,
                "count": len(paginated_posts),
                "offset": offset,
                "has_more": has_more,
                "next_offset": next_offset,
                "posts": paginated_posts
            },
            meta={
                "source": API_BASE_URL,
                "user_id": user_id,
                "pagination": {"total": total_count, "returned": len(paginated_posts)}
            }
        )
    
    except ToolError:
        # Re-raise ToolError as-is
        raise
    
    except Exception as e:
        raise ToolError(_format_api_error(e, f"Failed to fetch posts for user {user_id}. "))


# =============================================================================
# Resource Definitions
# =============================================================================

@mcp.resource("api://status")
async def api_status() -> str:
    """Check API availability status."""
    try:
        # Quick health check by fetching a single post
        await _make_api_request("posts/1")
        return json.dumps({
            "status": "healthy",
            "api_url": API_BASE_URL,
            "timestamp": int(json.dumps({"time": "now"}).startswith("{"))
        }, indent=2)
    except Exception as e:
        return json.dumps({
            "status": "unhealthy",
            "api_url": API_BASE_URL,
            "error": str(e)
        }, indent=2)


# =============================================================================
# Main Entry Point
# =============================================================================

if __name__ == "__main__":
    print("=" * 70)
    print("🚀 FastMCP API Integration Example")
    print("=" * 70)
    print()
    print("This example demonstrates REAL API integration using httpx.AsyncClient")
    print(f"Target API: {API_BASE_URL}")
    print()
    print("Available Tools:")
    print("  - api_get_posts: Fetch blog posts with pagination")
    print("  - api_get_post_by_id: Get a specific post by ID")
    print("  - api_get_user_posts: Get all posts by a specific user")
    print()
    print("Key Features Demonstrated:")
    print("  ✓ Shared API client (_make_api_request)")
    print("  ✓ Centralized error handling (_format_api_error)")
    print("  ✓ Pagination support (limit, offset, has_more, next_offset)")
    print("  ✓ Dual response formats (JSON/Markdown)")
    print("  ✓ Comprehensive input validation with Field constraints")
    print("  ✓ Production-ready configuration (mask_error_details=True)")
    print()
    print("Run modes:")
    print("  - STDIO (default): python api_integration_example.py")
    print("  - HTTP: python api_integration_example.py --transport http --port 8000")
    print("=" * 70)
    print()
    
    mcp.run()
