#!/usr/bin/env python3
"""
FastMCP Server Example - Official Best Practices.

This example demonstrates FastMCP's complete feature set following
official documentation guidelines.
"""

from fastmcp import FastMCP, Context
from fastmcp.exceptions import ToolError, ResourceError
from fastmcp.tools.tool import ToolResult
from fastmcp.resources import ResourceResult, ResourceContent
from fastmcp.prompts import Message, PromptResult
from mcp.types import TextContent
from typing import List, Dict, Any, Annotated, Optional
from pydantic import Field
from enum import Enum
from dataclasses import dataclass
import json
import time

# Character limit for response truncation
# Prevents overwhelming LLM context with too much data
CHARACTER_LIMIT = 25000


@dataclass
class User:
    """User dataclass for structured output."""
    id: str
    name: str
    email: str
    team: str


class ResponseFormat(str, Enum):
    MARKDOWN = "markdown"
    JSON = "json"


sample_users = [
    {"id": "1", "name": "Alice Johnson", "email": "alice@example.com", "team": "Engineering"},
    {"id": "2", "name": "Bob Smith", "email": "bob@example.com", "team": "Marketing"},
    {"id": "3", "name": "Carol Williams", "email": "carol@example.com", "team": "Engineering"},
    {"id": "4", "name": "David Brown", "email": "david@example.com", "team": "Sales"},
]


# Production environment configuration
# Set mask_error_details=True in production to hide sensitive internal error details
# Set to False only during development for detailed debugging
mcp = FastMCP(
    name="simple_mcp",
    instructions="""
        This server provides data analysis and user management tools.
        Use search_users to find users, add for calculations, and long_running_task for async operations.
        Resources provide configuration and user data, while prompts help with data analysis and code reviews.
    """,
    version="2.0.0",
    website_url="https://example.com/simple-mcp",
    strict_input_validation=False,
    mask_error_details=True,  # Production: masks internal errors; set False for debugging
    on_duplicate="warn"
)


@mcp.tool(tags={"math", "utility"})
def add(
    a: Annotated[int, "First number to add"],
    b: Annotated[int, "Second number to add"]
) -> int:
    """Adds two integer numbers together."""
    return a + b


@mcp.tool(tags={"math", "utility"})
def multiply(
    a: Annotated[float, "First number to multiply"],
    b: Annotated[float, "Second number to multiply"]
) -> float:
    """Multiplies two float numbers together."""
    return a * b


@mcp.tool(
    name="simple_search_users",
    tags={"search", "users", "read-only"},
    annotations={
        "title": "Search Users",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False
    },
    timeout=30.0
)
def search_users(
    query: Annotated[str, Field(description="Search string to match against names, emails, or teams", min_length=1)],
    response_format: ResponseFormat = ResponseFormat.MARKDOWN,
    limit: Annotated[int, Field(description="Maximum number of results to return", ge=1, le=100)] = 20,
    offset: Annotated[int, Field(description="Number of results to skip for pagination", ge=0)] = 0
) -> ToolResult:
    """Search for users by name, email, or team with structured output and pagination.
    
    This tool supports pagination using 'limit' and 'offset' parameters.
    Always respect the limit parameter and return pagination metadata.
    
    Args:
        query: Search string to match against names, emails, or teams
        response_format: Output format - 'markdown' for human-readable or 'json' for machine-readable
        limit: Maximum number of results to return (1-100, default: 20)
        offset: Number of results to skip for pagination (default: 0)
    
    Returns:
        ToolResult with both human-readable content and machine-readable structured content.
        Structured content includes pagination metadata: total, count, offset, has_more, next_offset
    
    Pagination Example:
        - First page: limit=20, offset=0
        - Second page: limit=20, offset=20
        - Check has_more to determine if additional pages exist
    """
    query_lower = query.lower()
    all_matches = []
    
    # Find all matching users first (in real implementation, this would be a database query)
    for user in sample_users:
        if (query_lower in user["name"].lower() or
            query_lower in user["email"].lower() or
            query_lower in user["team"].lower()):
            all_matches.append(user)
    
    total_count = len(all_matches)
    
    # Apply pagination to get only the requested slice
    paginated_results = all_matches[offset:offset + limit]
    
    # Calculate pagination metadata
    has_more = offset + len(paginated_results) < total_count
    next_offset = offset + len(paginated_results) if has_more else None
    
    if response_format == ResponseFormat.MARKDOWN:
        lines = [f"# User Search Results: '{query}'", ""]
        if not paginated_results:
            lines.append("No users found.")
        else:
            lines.append(f"Found {total_count} user(s) total (showing {len(paginated_results)} from offset {offset})")
            if has_more:
                lines.append(f"*Use offset={next_offset} to see more results*")
            lines.append("")
            for user in paginated_results:
                lines.append(f"## {user['name']} ({user['id']})")
                lines.append(f"- **Email**: {user['email']}")
                lines.append(f"- **Team**: {user['team']}")
                lines.append("")
        content_text = "\n".join(lines)
    else:
        content_text = json.dumps({
            "total": total_count,
            "count": len(paginated_results),
            "offset": offset,
            "has_more": has_more,
            "next_offset": next_offset,
            "users": paginated_results
        }, indent=2)
    
    # Apply character limit truncation to prevent overwhelming LLM context
    # Best practice: Always limit response size to avoid context overflow
    was_truncated = len(content_text) > CHARACTER_LIMIT
    if was_truncated:
        content_text = content_text[:CHARACTER_LIMIT] + f"\n\n... [Response truncated at {CHARACTER_LIMIT} characters. Use pagination to retrieve more results.]"
    
    return ToolResult(
        content=[TextContent(type="text", text=content_text)],
        structured_content={
            "total": total_count,
            "count": len(paginated_results),
            "offset": offset,
            "has_more": has_more,
            "next_offset": next_offset,
            "users": paginated_results
        },
        meta={
            "query": query,
            "execution_time_ms": int(time.time() * 1000),
            "pagination": {
                "total": total_count,
                "returned": len(paginated_results),
                "offset": offset,
                "has_more": has_more
            }
        }
    )


@mcp.tool(tags={"async", "demo"})
async def long_running_task(
    duration_seconds: Annotated[int, Field(description="How long the task should take (1-10 seconds)", ge=1, le=10)],
    ctx: Context
) -> str:
    """Simulates a long-running task with progress reporting and logging."""
    import asyncio
    
    await ctx.info("Starting long-running task", {"duration": duration_seconds})
    
    steps = 10
    for i in range(steps):
        progress = (i + 1) / steps
        await ctx.report_progress(progress, f"Processing step {i + 1}/{steps}")
        await asyncio.sleep(duration_seconds / steps)
    
    await ctx.report_progress(1.0, "Complete!")
    await ctx.info("Task completed successfully")
    
    return f"✅ Task completed in {duration_seconds} seconds!"


@mcp.tool(tags={"admin", "write"})
def delete_user(
    user_id: Annotated[str, "ID of the user to delete"]
) -> str:
    """Delete a user (demonstrates error handling)."""
    if user_id == "admin":
        raise ToolError("Cannot delete admin user")
    if not any(u["id"] == user_id for u in sample_users):
        raise ResourceError(f"User with ID '{user_id}' not found")
    return f"User {user_id} deleted successfully"


@mcp.resource(
    uri="config://app_settings",
    tags={"config", "read-only"},
    annotations={"readOnlyHint": True, "idempotentHint": True}
)
def get_app_settings() -> ResourceResult:
    """Returns application configuration settings with multiple formats."""
    config_data = {
        "version": "2.0.0",
        "name": "Simple MCP Server",
        "features": {
            "search": True,
            "notifications": True,
            "dark_mode": False
        }
    }
    
    return ResourceResult(
        contents=[
            ResourceContent(content=json.dumps(config_data, indent=2), mime_type="application/json"),
            ResourceContent(content=f"# App Configuration\n\nVersion: {config_data['version']}", mime_type="text/markdown")
        ],
        meta={"generated_at": int(time.time())}
    )


@mcp.resource("user://{user_id}/profile")
def get_user_profile(user_id: str) -> User:
    """Retrieves a user's profile by ID using structured dataclass output."""
    for user in sample_users:
        if user["id"] == user_id:
            return User(**user)
    raise ResourceError(f"User with ID '{user_id}' not found")


@mcp.resource("data://{id}{?format,limit}")
def get_data_with_query_params(
    id: str,
    format: str = "json",
    limit: int = 10
) -> dict:
    """Retrieves data with query parameters support."""
    return {
        "id": id,
        "format": format,
        "limit": limit,
        "data": [f"item_{i}" for i in range(min(limit, 5))]
    }


@mcp.resource("files://*")
def get_file_by_wildcard(path: str) -> ResourceResult:
    """
    通配符资源示例 - 匹配任意文件路径
    
    URI pattern: files://*
    
    示例用法:
    - files://documents/report.pdf
    - files://images/logo.png
    - files://config/settings.json
    
    通配符 * 捕获整个路径作为参数
    """
    # 模拟文件内容获取
    file_content = f"Content of file at path: {path}"
    
    # 根据扩展名确定 MIME 类型
    mime_type = "text/plain"
    if path.endswith(".json"):
        mime_type = "application/json"
        file_content = json.dumps({"path": path, "content": "simulated json"}, indent=2)
    elif path.endswith(".md"):
        mime_type = "text/markdown"
        file_content = f"# File: {path}\n\nThis is a markdown file content."
    elif path.endswith(".html"):
        mime_type = "text/html"
        file_content = f"<html><body><h1>File: {path}</h1></body></html>"
    
    return ResourceResult(
        contents=[
            ResourceContent(content=file_content, mime_type=mime_type)
        ],
        meta={
            "path": path,
            "mime_type": mime_type,
            "source": "wildcard_resource"
        }
    )


@mcp.resource("search://{query}{?type,limit}")
def search_resources(
    query: str,
    type: str = "all",
    limit: int = 10
) -> ResourceResult:
    """
    搜索资源示例 - 带查询参数
    
    URI pattern: search://{query}{?type,limit}
    
    示例用法:
    - search://python?type=document&limit=5
    - search://report?type=file&limit=20
    
    Args:
        query: 搜索关键词
        type: 资源类型过滤 (all, document, file, image)
        limit: 结果数量限制
    """
    # 模拟搜索结果
    results = [
        {"title": f"Result {i} for '{query}'", "type": type, "relevance": 1.0 - i * 0.1}
        for i in range(min(limit, 5))
    ]
    
    return ResourceResult(
        contents=[
            ResourceContent(
                content=json.dumps({
                    "query": query,
                    "type": type,
                    "limit": limit,
                    "results": results
                }, indent=2),
                mime_type="application/json"
            ),
            ResourceContent(
                content=f"# Search Results for '{query}'\n\n"
                       f"**Type**: {type}\n"
                       f"**Limit**: {limit}\n\n"
                       f"Found {len(results)} results:\n\n" +
                       "\n".join([f"- {r['title']} (relevance: {r['relevance']:.2f})" 
                                 for r in results]),
                mime_type="text/markdown"
            )
        ],
        meta={
            "query": query,
            "type": type,
            "count": len(results)
        }
    )


@mcp.prompt(tags={"analysis", "data"})
def analyze_data_prompt(
    data_points: List[float],
    context: str = ""
) -> PromptResult:
    """Generates a prompt for analyzing numerical data with multiple messages."""
    formatted_data = ", ".join(str(point) for point in data_points)
    user_message = f"Please analyze these data points: {formatted_data}"
    
    if context:
        user_message += f"\n\nContext: {context}"
    
    user_message += "\n\nPlease provide:"
    user_message += "\n1. Summary statistics (mean, median, min, max)"
    user_message += "\n2. Any notable patterns or trends"
    user_message += "\n3. Recommendations for further analysis"
    
    return PromptResult(
        messages=[
            Message(user_message, role="user"),
            Message("I'll analyze this data carefully.", role="assistant")
        ],
        description="Data analysis prompt",
        meta={"data_point_count": len(data_points)}
    )


@mcp.prompt(
    name="code_review",
    description="Generates a code review conversation",
    tags={"code", "review"}
)
def code_review_prompt(
    code: Annotated[str, "The code to review"],
    language: Annotated[str, "The programming language"] = "Python"
) -> str:
    """Generates a code review prompt."""
    return f"""Please review this {language} code and provide feedback:

```{language.lower()}
{code}
```

Please evaluate:
1. Code quality and readability
2. Potential bugs or issues
3. Best practices compliance
4. Suggestions for improvement
"""


if __name__ == "__main__":
    print("Starting Simple FastMCP Server v2.0...")
    print("=" * 60)
    print("Configuration:")
    print(f"  - Server Name: {mcp.name}")
    print(f"  - Version: {mcp.version}")
    print(f"  - Strict Validation: {mcp.strict_input_validation}")
    print()
    print("Available tools: add, multiply, simple_search_users, long_running_task, delete_user")
    print("Available resources: config://app_settings, user://{user_id}/profile, data://{id}{?format,limit}")
    print("Available prompts: analyze_data_prompt, code_review")
    print()
    print("Run modes:")
    print("  - STDIO (default): python simple_mcp.py")
    print("  - HTTP: python simple_mcp.py --transport http --port 8000")
    print("=" * 60)
    print()
    
    mcp.run()
