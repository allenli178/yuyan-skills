# FastMCP Server Implementation Guide

## Overview

This document provides complete FastMCP-specific best practices and examples for implementing MCP servers. It covers server setup, tool registration patterns, resource templates, prompt definitions, and complete working examples.

---

## Quick Reference

### Key Imports
```python
from fastmcp import FastMCP, Context
from fastmcp.exceptions import ToolError, ResourceError
from fastmcp.dependencies import Depends
from fastmcp.tools.tool import ToolResult
from fastmcp.resources import ResourceResult, ResourceContent
from typing import Optional, List, Dict, Any, Annotated
from enum import Enum
from pydantic import Field
import httpx
import json
```

### Server Initialization
```python
mcp = FastMCP("service_name_mcp")
```

### Tool Registration
```python
@mcp.tool
async def tool_name(param1: str, param2: int = 20) -> str:
    """Tool description."""
    pass
```

---

## Server Naming Convention

FastMCP servers should follow this naming pattern:
- **Format**: `{service}_mcp` (lowercase with underscores)
- **Examples**: `github_mcp`, `jira_mcp`, `stripe_mcp`

The name should be:
- General (not tied to specific features)
- Descriptive of the service/API being integrated
- Easy to infer from the task description
- Without version numbers or dates

---

## Project Structure

### Simple Project (Single File)
```
{service}_mcp/
├── {service}_mcp.py    # Main entry point
├── requirements.txt
└── README.md
```

### Modular Project
```
{service}_mcp/
├── __init__.py
├── main.py              # Server initialization
├── tools/
│   ├── __init__.py
│   ├── users.py
│   └── projects.py
├── resources/
│   ├── __init__.py
│   └── data.py
├── prompts/
│   ├── __init__.py
│   └── analysis.py
├── requirements.txt
└── README.md
```

---

## Server Configuration

### Basic Initialization

```python
from fastmcp import FastMCP

# Simple initialization
mcp = FastMCP(name="MyServer")

# With instructions for clients
mcp = FastMCP(
    name="HelpfulAssistant",
    instructions="""
        This server provides data analysis tools.
        Call get_average() to analyze numerical data.
    """,
)
```

### Security and Validation Settings

```python
mcp = FastMCP(
    name="SecureServer",
    strict_input_validation=False,  # Default: flexible type coercion
    mask_error_details=True,        # Mask internal error details
    on_duplicate_tools="error",     # "warn", "error", "replace", "ignore"
    on_duplicate_resources="error"  # Same options as tools
)
```

### Tag-Based Filtering (New in 2.8.0)

```python
from fastmcp import FastMCP

mcp = FastMCP()

@mcp.tool(tags={"public", "utility"})
def public_tool() -> str:
    return "This tool is public"

@mcp.tool(tags={"internal", "admin"})
def admin_tool() -> str:
    return "This tool is for admins only"

@mcp.resource("data://public", tags={"public"})
def public_data() -> str:
    return "Public data"

# Only expose components tagged with "public"
mcp.enable(tags={"public"}, only=True)

# Hide components tagged as "internal" or "deprecated"
mcp.disable(tags={"internal", "deprecated"})

# Combine both: show admin tools but hide deprecated ones
mcp.enable(tags={"admin"}, only=True).disable(tags={"deprecated"})
```

---

## Tool Implementation

### Tool Naming

Use snake_case for tool names (e.g., "search_users", "create_project", "get_channel_info") with clear, action-oriented names.

**Avoid Naming Conflicts**: Include the service context to prevent overlaps:
- Use "slack_send_message" instead of just "send_message"
- Use "github_create_issue" instead of just "create_issue"

### Basic Tool Pattern

```python
from fastmcp import FastMCP

mcp = FastMCP("example_mcp")

@mcp.tool
def add(a: int, b: int) -> int:
    """Adds two integer numbers together."""
    return a + b
```

### Tool with Custom Configuration

```python
@mcp.tool(
    name="service_search_users",
    description="Search for users in the service by name or email",
    tags={"users", "search"},
    meta={"version": "1.2", "author": "product-team"},
    annotations={
        "title": "Search Users",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True
    },
    timeout=30.0  # New in 3.0.0: Tool timeout in seconds
)
async def search_users(query: str, limit: int = 20, offset: int = 0) -> list[dict]:
    """Search for users with pagination support.
    
    Args:
        query: Search string to match against names/emails
        limit: Maximum results to return (1-100)
        offset: Number of results to skip
        
    Returns:
        List of user dictionaries with id, name, and email
    """
    # Implementation here
    return []
```

### Simple Parameter Descriptions (New in 2.11.0)

```python
from typing import Annotated

@mcp.tool
def process_image(
    image_url: Annotated[str, "URL of the image to process"],
    resize: Annotated[bool, "Whether to resize the image"] = False,
    width: Annotated[int, "Target width in pixels"] = 800,
    format: Annotated[str, "Output image format"] = "jpeg"
) -> dict:
    """Process an image with optional resizing."""
    # Implementation...
    pass
```

### Advanced Metadata with Field

```python
from typing import Annotated
from pydantic import Field
from typing import Literal

@mcp.tool
def process_image(
    image_url: Annotated[str, Field(description="URL of the image to process")],
    resize: Annotated[bool, Field(description="Whether to resize the image")] = False,
    width: Annotated[int, Field(description="Target width in pixels", ge=1, le=2000)] = 800,
    format: Annotated[
        Literal["jpeg", "png", "webp"], 
        Field(description="Output image format")
    ] = "jpeg"
) -> dict:
    """Process an image with optional resizing."""
    # Implementation...
    pass
```

### Dependency Injection (New in 2.14.0)

```python
from fastmcp import FastMCP
from fastmcp.dependencies import Depends

mcp = FastMCP()

def get_user_id() -> str:
    return "user_123"  # Injected at runtime

@mcp.tool
def get_user_details(user_id: str = Depends(get_user_id)) -> str:
    # user_id is injected by the server, not provided by the LLM
    return f"Details for {user_id}"
```

### Tool with Context

```python
from fastmcp import FastMCP, Context

@mcp.tool
async def process_data(data_uri: str, ctx: Context) -> dict:
    """Process data from a resource with progress reporting."""
    await ctx.info(f"Processing data from {data_uri}")
    
    # Read a resource
    resource = await ctx.read_resource(data_uri)
    data = resource[0].content if resource else ""
    
    # Report progress
    await ctx.report_progress(progress=50, total=100)
    
    # Example request to the client's LLM for help
    summary = await ctx.sample(f"Summarize this in 10 words: {data[:200]}")
    
    await ctx.report_progress(progress=100, total=100)
    return {
        "length": len(data),
        "summary": summary.text
    }
```

### Structured Output (New in 2.10.0)

FastMCP automatically creates structured outputs when you add return type annotations:

```python
from dataclasses import dataclass
from pydantic import BaseModel

# Using dataclasses
@dataclass
class UserData:
    id: str
    name: str
    email: str

@mcp.tool
def get_user(user_id: str) -> UserData:
    """Get user data with structured output."""
    return UserData(id=user_id, name="Alice", email="alice@example.com")

# Using Pydantic models
class DetailedUser(BaseModel):
    id: str
    name: str
    email: str
    team: str | None = None

@mcp.tool
def get_detailed_user(user_id: str) -> DetailedUser:
    """Get detailed user data."""
    return DetailedUser(
        id=user_id,
        name="Alice",
        email="alice@example.com",
        team="Engineering"
    )
```

### ToolResult for Full Control

```python
from fastmcp.tools.tool import ToolResult
from mcp.types import TextContent

@mcp.tool
def advanced_tool() -> ToolResult:
    """Tool with full control over output."""
    return ToolResult(
        content=[TextContent(type="text", text="Human-readable summary")],
        structured_content={"data": "value", "count": 42},
        meta={"execution_time_ms": 145}
    )

# Simple string content
@mcp.tool
def simple_result() -> ToolResult:
    return ToolResult(content="Hello, world!")

# Only structured content (also used as content)
@mcp.tool
def structured_only() -> ToolResult:
    return ToolResult(structured_content={"users": [{"name": "Alice"}]})
```

### Error Handling

```python
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

mcp = FastMCP(name="SecureServer", mask_error_details=True)

@mcp.tool
def divide(a: float, b: float) -> float:
    """Divide a by b."""
    if b == 0:
        # Error messages from ToolError are always sent to clients,
        # regardless of mask_error_details setting
        raise ToolError("Division by zero is not allowed.")
    
    # If mask_error_details=True, this message would be masked
    if not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
        raise TypeError("Both arguments must be numbers.")
        
    return a / b
```

### Using with Methods

```python
from fastmcp import FastMCP
from fastmcp.tools import tool

class Calculator:
    def __init__(self, multiplier: int):
        self.multiplier = multiplier

    @tool()
    def multiply(self, x: int) -> int:
        """Multiply x by the instance multiplier."""
        return x * self.multiplier

calc = Calculator(multiplier=3)
mcp = FastMCP()
mcp.add_tool(calc.multiply)  # Registers with correct schema (only 'x', not 'self')
```

### Async vs Sync Tools

FastMCP supports both asynchronous (async def) and synchronous (def) functions as tools. Synchronous tools automatically run in a threadpool to avoid blocking the event loop.

```python
from fastmcp import FastMCP
import time

mcp = FastMCP()

@mcp.tool
def slow_tool(x: int) -> int:
    """This sync function won't block other concurrent requests."""
    time.sleep(2)  # Runs in threadpool, not on the event loop
    return x * 2

# Good: Async for network requests
@mcp.tool
async def fetch_user(user_id: str) -> dict:
    async with httpx.AsyncClient() as client:
        response = await client.get(f"https://api.example.com/users/{user_id}")
        return response.json()
```

### Tool Decorator Parameters

- `name_or_fn`: Either a function (when used as @tool), a string name, or None
- `name`: Optional name for the tool (keyword-only)
- `description`: Optional description of what the tool does
- `tags`: Optional set of tags for categorizing the tool
- `output_schema`: Optional JSON schema for the tool's output
- `annotations`: Optional annotations about the tool's behavior
- `meta`: Optional meta information about the tool
- `timeout`: Tool timeout in seconds (new in 3.0.0)
- `version`: Component version for versioning

---

## Resource Implementation

### Static Resource

```python
@mcp.resource("config://app_settings")
def get_app_settings() -> dict:
    """Returns application configuration settings."""
    return {
        "version": "1.0.0",
        "theme": "dark",
        "features": {
            "search": True,
            "notifications": True
        }
    }
```

### Resource with Custom Configuration

```python
@mcp.resource(
    uri="data://app-status",
    name="ApplicationStatus",
    description="Provides the current status of the application.",
    mime_type="application/json",
    tags={"monitoring", "status"},
    meta={"version": "2.1", "team": "infrastructure"},
    annotations={
        "readOnlyHint": True,
        "idempotentHint": True
    }
)
def get_application_status() -> str:
    """Provides application status."""
    return json.dumps({"status": "ok", "uptime": 12345})
```

### Resource Template (Single Parameter)

```python
@mcp.resource("user://{user_id}/profile")
def get_user_profile(user_id: str) -> dict:
    """Retrieves a user's profile by ID.
    
    Args:
        user_id: The unique identifier of the user
        
    Returns:
        User profile data including id, name, email, and status
    """
    return {
        "id": user_id,
        "name": f"User {user_id}",
        "email": f"user_{user_id}@example.com",
        "status": "active"
    }
```

### Resource Template (Multiple Parameters)

```python
@mcp.resource(
    "repos://{owner}/{repo}/info",
    annotations={
        "readOnlyHint": True,
        "idempotentHint": True
    }
)
def get_repo_info(owner: str, repo: str) -> dict:
    """Retrieves information about a repository.
    
    Args:
        owner: Repository owner/organization
        repo: Repository name
        
    Returns:
        Repository metadata including stars, forks, and description
    """
    return {
        "owner": owner,
        "name": repo,
        "full_name": f"{owner}/{repo}",
        "description": f"A wonderful repository by {owner}",
        "stars": 120,
        "forks": 48,
        "language": "Python"
    }
```

### Wildcard Parameters (New in 2.2.4)

```python
from fastmcp import FastMCP

mcp = FastMCP(name="DataServer")

# Standard parameter only matches one segment
@mcp.resource("files://{filename}")
def get_file(filename: str) -> str:
    """Retrieves a file by name."""
    # Will only match files://<single-segment>
    return f"File content for: {filename}"

# Wildcard parameter can match multiple segments
@mcp.resource("path://{filepath*}")
def get_path_content(filepath: str) -> str:
    """Retrieves content at a specific path."""
    # Can match path://docs/server/resources.mdx
    return f"Content at path: {filepath}"

# Mixing standard and wildcard parameters
@mcp.resource("repo://{owner}/{path*}/template.py")
def get_template_file(owner: str, path: str) -> dict:
    """Retrieves a file from a specific repository and path."""
    return {
        "owner": owner,
        "path": path + "/template.py",
        "content": f"File at {path}/template.py in {owner}'s repository"
    }
```

### Query Parameters (New in 2.13.0)

```python
from fastmcp import FastMCP

mcp = FastMCP(name="DataServer")

# Basic query parameters
@mcp.resource("data://{id}{?format}")
def get_data(id: str, format: str = "json") -> str:
    """Retrieve data in specified format."""
    if format == "xml":
        return f"<data id='{id}' />"
    return f'{{"id": "{id}"}}'

# Multiple query parameters with type coercion
@mcp.resource("api://{endpoint}{?version,limit,offset}")
def call_api(endpoint: str, version: int = 1, limit: int = 10, offset: int = 0) -> dict:
    """Call API endpoint with pagination."""
    return {
        "endpoint": endpoint,
        "version": version,
        "limit": limit,
        "offset": offset
    }

# Query parameters with wildcards
@mcp.resource("files://{path*}{?encoding,lines}")
def read_file(path: str, encoding: str = "utf-8", lines: int = 100) -> str:
    """Read file with optional encoding and line limit."""
    return f"Reading {path} with {encoding}, max {lines} lines"
```

### ResourceResult for Full Control (New in 3.0.0)

```python
from fastmcp import FastMCP
from fastmcp.resources import ResourceResult, ResourceContent

mcp = FastMCP()

@mcp.resource("data://users")
def get_users() -> ResourceResult:
    return ResourceResult(
        contents=[
            ResourceContent(content='[{"id": 1}]', mime_type="application/json"),
            ResourceContent(content="# Users\n...", mime_type="text/markdown"),
        ],
        meta={"total": 1}
    )

# Simple cases
@mcp.resource("simple://text")
def simple_text() -> ResourceResult:
    return ResourceResult("plain text")

@mcp.resource("simple://binary")
def simple_binary() -> ResourceResult:
    return ResourceResult(b"\x00\x01\x02")
```

### Resource Classes

```python
from pathlib import Path
from fastmcp import FastMCP
from fastmcp.resources import FileResource, TextResource, DirectoryResource

mcp = FastMCP(name="DataServer")

# 1. Exposing a static file directly
readme_path = Path("./README.md").resolve()
if readme_path.exists():
    readme_resource = FileResource(
        uri=f"file://{readme_path.as_posix()}",
        path=readme_path,
        name="README File",
        description="The project's README.",
        mime_type="text/markdown",
        tags={"documentation"}
    )
    mcp.add_resource(readme_resource)

# 2. Exposing simple, predefined text
notice_resource = TextResource(
    uri="resource://notice",
    name="Important Notice",
    text="System maintenance scheduled for Sunday.",
    tags={"notification"}
)
mcp.add_resource(notice_resource)

# 3. Exposing a directory listing
data_dir_path = Path("./app_data").resolve()
if data_dir_path.is_dir():
    data_listing_resource = DirectoryResource(
        uri="resource://data-files",
        path=data_dir_path,
        name="Data Directory Listing",
        description="Lists files available in the data directory.",
        recursive=False
    )
    mcp.add_resource(data_listing_resource)
```

### Accessing MCP Context in Resources

```python
from fastmcp import FastMCP, Context

mcp = FastMCP(name="DataServer")

@mcp.resource("resource://system-status")
async def get_system_status(ctx: Context) -> str:
    """Provides system status information."""
    return json.dumps({
        "status": "operational",
        "request_id": ctx.request_id
    })

@mcp.resource("resource://{name}/details")
async def get_details(name: str, ctx: Context) -> str:
    """Get details for a specific name."""
    return json.dumps({
        "name": name,
        "accessed_at": ctx.request_id
    })
```

### Resource Error Handling

```python
from fastmcp import FastMCP
from fastmcp.exceptions import ResourceError

mcp = FastMCP(name="SecureServer", mask_error_details=True)

@mcp.resource("resource://safe-error")
def fail_with_details() -> str:
    """This resource provides detailed error information."""
    # ResourceError contents are always sent back to clients,
    # regardless of mask_error_details setting
    raise ResourceError("Unable to retrieve data: file not found")

@mcp.resource("resource://masked-error")
def fail_with_masked_details() -> str:
    """This resource masks internal error details when mask_error_details=True."""
    # This message would be masked if mask_error_details=True
    raise ValueError("Sensitive internal file path: /etc/secrets.conf")
```

### Resource Decorator Parameters

- `uri`: URI for the resource (e.g., "resource://my-resource" or "resource://{param}")
- `name`: Optional name for the resource
- `description`: Optional description of the resource
- `mime_type`: Optional MIME type for the resource
- `tags`: Optional set of tags for categorizing the resource
- `annotations`: Optional annotations about the resource's behavior
- `meta`: Optional meta information about the resource

---

## Prompt Implementation

### Basic Prompt Returning String

```python
@mcp.prompt
def ask_about_topic(topic: str) -> str:
    """Generates a user message asking for an explanation of a topic."""
    return f"Can you please explain the concept of '{topic}'?"
```

### Prompt with Custom Configuration

```python
@mcp.prompt(
    name="data_analysis_request",
    description="Generates a prompt for analyzing numerical data",
    tags={"analysis", "data"}
)
def analyze_data_prompt(data_points: list[float], context: str = "") -> str:
    """Generates a data analysis request."""
    formatted_data = ", ".join(str(point) for point in data_points)
    prompt = f"Please analyze these data points: {formatted_data}"
    if context:
        prompt += f"\n\nContext: {context}"
    return prompt
```

### Prompt Decorator Parameters

- `name_or_fn`: Either a function (when used as @prompt), a string name, or None
- `name`: Optional name for the prompt (keyword-only)
- `description`: Optional description of what the prompt does
- `tags`: Optional set of tags for categorizing the prompt
- `meta`: Optional meta information about the prompt

---

## Custom Routes (HTTP Transport Only)

When using HTTP transport, you can add custom web routes alongside your MCP server:

```python
from fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import PlainTextResponse, JSONResponse

mcp = FastMCP("MyServer")

@mcp.custom_route("/health", methods=["GET"])
async def health_check(request: Request) -> PlainTextResponse:
    return PlainTextResponse("OK")

@mcp.custom_route("/status", methods=["GET"])
async def status_endpoint(request: Request) -> JSONResponse:
    return JSONResponse({
        "status": "healthy",
        "version": "1.0.0"
    })

@mcp.tool
def process(data: str) -> str:
    return f"Processed: {data}"

if __name__ == "__main__":
    mcp.run(transport="http")  # Health check at http://localhost:8000/health
```

---

## Running the Server

### STDIO Transport (Default)

```python
from fastmcp import FastMCP

mcp = FastMCP("MyServer")

@mcp.tool
def hello(name: str) -> str:
    return f"Hello, {name}!"

if __name__ == "__main__":
    mcp.run()  # Uses STDIO transport by default
```

### HTTP Transport (Streamable)

```python
from fastmcp import FastMCP

mcp = FastMCP("MyServer")

@mcp.tool
def hello(name: str) -> str:
    return f"Hello, {name}!"

if __name__ == "__main__":
    # Start an HTTP server on port 8000
    mcp.run(transport="http", host="127.0.0.1", port=8000)
```

### Using FastMCP CLI

```bash
# Basic run
fastmcp run server.py

# With options
fastmcp run server.py:mcp
fastmcp run server.py:mcp --transport http --port 8000
fastmcp run server.py:mcp --reload  # Auto-reload during development
fastmcp run server.py:mcp --python 3.11 --with httpx --with-requirements requirements.txt

# Pass arguments to server
fastmcp run config_server.py -- --config config.json
```

### Async Usage

```python
from fastmcp import FastMCP
import asyncio

mcp = FastMCP(name="MyServer")

@mcp.tool
def hello(name: str) -> str:
    return f"Hello, {name}!"

async def main():
    # Use run_async() in async contexts
    await mcp.run_async(transport="http", port=8000)

if __name__ == "__main__":
    asyncio.run(main())
```

---

## Complete Example

Here's a complete FastMCP server example demonstrating all major features:

```python
#!/usr/bin/env python3
"""
FastMCP Server for Example Service.

This server provides tools to interact with Example API, including user search,
project management, and data export capabilities.
"""

from typing import Optional, List, Dict, Any
from enum import Enum
from dataclasses import dataclass
from typing import Annotated
from pydantic import Field
import httpx
import json
from fastmcp import FastMCP, Context
from fastmcp.exceptions import ToolError
from fastmcp.tools.tool import ToolResult
from fastmcp.resources import ResourceResult, ResourceContent

# Initialize the server
mcp = FastMCP(
    name="example_mcp",
    strict_input_validation=False,
    mask_error_details=False,
    on_duplicate_tools="warn",
    instructions="""
        This server provides user management and data analysis tools.
        Use search_users to find users, get_user_profile for details.
    """
)

# Constants
API_BASE_URL = "https://api.example.com/v1"

# Enums
class ResponseFormat(str, Enum):
    MARKDOWN = "markdown"
    JSON = "json"

# Data models
@dataclass
class User:
    id: str
    name: str
    email: str
    team: Optional[str] = None

# Shared utility functions
async def _make_api_request(
    endpoint: str,
    method: str = "GET",
    **kwargs
) -> dict:
    """Reusable function for all API calls."""
    async with httpx.AsyncClient() as client:
        response = await client.request(
            method,
            f"{API_BASE_URL}/{endpoint}",
            timeout=30.0,
            **kwargs
        )
        response.raise_for_status()
        return response.json()

def _handle_api_error(e: Exception) -> str:
    """Consistent error formatting across all tools."""
    if isinstance(e, httpx.HTTPStatusError):
        if e.response.status_code == 404:
            return "Error: Resource not found. Please check the ID is correct."
        elif e.response.status_code == 403:
            return "Error: Permission denied. You don't have access to this resource."
        elif e.response.status_code == 429:
            return "Error: Rate limit exceeded. Please wait before making more requests."
        return f"Error: API request failed with status {e.response.status_code}"
    elif isinstance(e, httpx.TimeoutException):
        return "Error: Request timed out. Please try again."
    return f"Error: Unexpected error occurred: {type(e).__name__}"

# Tool definitions
@mcp.tool(
    name="example_add",
    tags={"utility", "math"},
    annotations={"readOnlyHint": True, "idempotentHint": True}
)
def add(a: int, b: int) -> int:
    """Adds two integer numbers together."""
    return a + b

@mcp.tool(
    name="example_search_users",
    tags={"users", "search"},
    annotations={
        "title": "Search Example Users",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": True
    },
    timeout=30.0
)
async def search_users(
    query: Annotated[str, Field(description="Search query", min_length=1)],
    limit: Annotated[int, Field(description="Max results", ge=1, le=100)] = 20,
    offset: Annotated[int, Field(description="Pagination offset", ge=0)] = 0,
    response_format: ResponseFormat = ResponseFormat.MARKDOWN
) -> ToolResult:
    """Search for users in the Example system by name or email."""
    try:
        data = await _make_api_request(
            "users/search",
            params={
                "q": query,
                "limit": limit,
                "offset": offset
            }
        )

        users = data.get("users", [])
        total = data.get("total", 0)

        if not users:
            return ToolResult(content=f"No users found matching '{query}'")

        if response_format == ResponseFormat.MARKDOWN:
            lines = [f"# User Search Results: '{query}'", ""]
            lines.append(f"Found {total} users (showing {len(users)})")
            lines.append("")

            for user in users:
                lines.append(f"## {user['name']} ({user['id']})")
                lines.append(f"- **Email**: {user['email']}")
                if user.get('team'):
                    lines.append(f"- **Team**: {user['team']}")
                lines.append("")

            content = "\n".join(lines)
        else:
            content = json.dumps({
                "total": total,
                "count": len(users),
                "offset": offset,
                "users": users
            }, indent=2)

        return ToolResult(
            content=content,
            structured_content={
                "total": total,
                "count": len(users),
                "offset": offset,
                "users": users
            }
        )

    except Exception as e:
        return ToolResult(content=_handle_api_error(e))

@mcp.tool(
    name="example_get_user",
    tags={"users"},
    annotations={"readOnlyHint": True}
)
async def get_user(user_id: str) -> User:
    """Get a user by ID with structured output."""
    if not user_id:
        raise ToolError("User ID is required")
    
    data = await _make_api_request(f"users/{user_id}")
    return User(
        id=data["id"],
        name=data["name"],
        email=data["email"],
        team=data.get("team")
    )

@mcp.tool(
    name="example_long_running",
    tags={"utility"}
)
async def long_running_task(duration_seconds: int, ctx: Context) -> str:
    """Simulates a long-running task with progress reporting."""
    import asyncio
    
    duration_seconds = max(1, min(10, duration_seconds))
    
    await ctx.info("Starting long-running task", {"duration": duration_seconds})
    
    steps = 10
    for i in range(steps):
        progress = (i + 1) / steps
        await ctx.report_progress(progress, f"Processing step {i + 1}/{steps}")
        await asyncio.sleep(duration_seconds / steps)
    
    await ctx.report_progress(1.0, "Complete!")
    await ctx.info("Task completed successfully")
    
    return f"✅ Task completed in {duration_seconds} seconds!"

# Resource definitions
@mcp.resource("config://app_settings")
def get_app_settings() -> dict:
    """Returns application configuration."""
    return {
        "version": "1.0.0",
        "api_version": "v1",
        "features": {
            "search": True,
            "notifications": True
        }
    }

@mcp.resource("user://{user_id}/profile")
async def get_user_profile(user_id: str) -> dict:
    """Retrieves a user's profile by ID."""
    try:
        return await _make_api_request(f"users/{user_id}")
    except Exception as e:
        return {"error": _handle_api_error(e)}

@mcp.resource("data://users")
def get_users_resource() -> ResourceResult:
    """Get users in multiple formats."""
    return ResourceResult(
        contents=[
            ResourceContent(
                content='[{"id": "1", "name": "Alice"}]',
                mime_type="application/json"
            ),
            ResourceContent(
                content="# Users\n\n1. Alice\n2. Bob",
                mime_type="text/markdown"
            ),
        ],
        meta={"total": 2}
    )

# Prompt definitions
@mcp.prompt(
    name="data_analysis",
    tags={"analysis"}
)
def analyze_data_prompt(data_points: list[float], context: str = "") -> str:
    """Generates a prompt for analyzing numerical data."""
    formatted_data = ", ".join(str(point) for point in data_points)
    prompt = f"Please analyze these data points: {formatted_data}"
    if context:
        prompt += f"\n\nContext: {context}"
    prompt += "\n\nPlease provide:\n1. Summary statistics\n2. Patterns\n3. Recommendations"
    return prompt

# Custom route (HTTP only)
@mcp.custom_route("/health", methods=["GET"])
async def health_check(request: Context) -> str:
    """Health check endpoint."""
    return "OK"

if __name__ == "__main__":
    print("Starting Example FastMCP Server...")
    print("Available tools: example_add, example_search_users, example_get_user, example_long_running")
    print("Available resources: config://app_settings, user://{user_id}/profile, data://users")
    print("Available prompts: data_analysis")
    print()
    print("Run with: python example_mcp.py")
    print("Or with HTTP: python example_mcp.py --transport http --port 8000")
    print()
    mcp.run()
```

---

## Best Practices

### Code Composability

1. **Extract Common Functionality**:
   - Create reusable helper functions
   - Build shared API clients
   - Centralize error handling
   - Extract business logic

2. **Avoid Duplication**:
   - Never copy-paste similar code between tools
   - Extract pagination, filtering, and formatting
   - Centralize authentication

### Type Hints

Always use type hints throughout:

```python
from typing import Optional, List, Dict, Any

async def get_user(user_id: str) -> Dict[str, Any]:
    data = await fetch_user(user_id)
    return {"id": data["id"], "name": data["name"]}
```

### Tool Docstrings

Every tool must have comprehensive docstrings.

---

## Quality Checklist

Before finalizing your FastMCP server implementation, ensure:

### Strategic Design
- [ ] Tools enable complete workflows, not just API endpoint wrappers
- [ ] Tool names reflect natural task subdivisions
- [ ] Response formats optimize for agent context efficiency
- [ ] Error messages guide agents toward correct usage

### Implementation Quality
- [ ] Most important and valuable tools implemented
- [ ] All tools have descriptive names and documentation
- [ ] Return types are consistent across similar operations
- [ ] Error handling is implemented for all external calls
- [ ] Server name follows format: `{service}_mcp`
- [ ] All network operations use async/await
- [ ] Common functionality is extracted into reusable functions

### Tool Configuration
- [ ] All tools use @mcp.tool decorator
- [ ] Annotations correctly set (readOnlyHint, destructiveHint, etc.)
- [ ] All tools have comprehensive docstrings
- [ ] Type hints are used for all parameters and return values
- [ ] Consider using structured outputs with return type annotations

### Advanced Features
- [ ] Context injection used for logging/progress where appropriate
- [ ] Resources registered for appropriate data endpoints
- [ ] Prompts defined for common LLM interactions
- [ ] Appropriate transport configured (stdio or http)
- [ ] Tag-based filtering used if needed
- [ ] Custom routes added for health checks if using HTTP

### Code Quality
- [ ] Pagination is properly implemented where applicable
- [ ] Filtering options are provided for large result sets
- [ ] All async functions are properly defined with `async def`
- [ ] HTTP client usage follows async patterns
- [ ] Type hints are used throughout the code
- [ ] Constants are defined at module level

### Testing
- [ ] Server runs successfully: `python {service}_mcp.py`
- [ ] All imports resolve correctly
- [ ] Sample tool calls work as expected
- [ ] Error scenarios handled gracefully
