# Simple FastMCP Server Example

This is a basic example of an MCP server built with FastMCP, following official best practices.

## Installation

```bash
pip install -r requirements.txt
```

## Running the Server

### STDIO Transport (Default)

```bash
python simple_mcp.py
```

### HTTP Transport

```bash
python simple_mcp.py --transport http --port 8000
```

## Features

### Tools

1. **add** - Add two numbers
2. **multiply** - Multiply two float numbers
3. **simple_search_users** - Search users by name, email, or team with pagination
4. **long_running_task** - Simulate a long-running task with progress reporting
5. **delete_user** - Delete a user (demonstrates error handling)

### Resources

1. **config://app_settings** - Get application configuration
2. **user://{user_id}/profile** - Get a user's profile by ID
3. **data://{id}{?format,limit}** - Get data with query parameters
4. **files://\*** - Wildcard resource to access any file path (demonstrates wildcard pattern)
5. **search://{query}{?type,limit}** - Search resources with query parameters (demonstrates dynamic search)

### Prompts

1. **analyze_data_prompt** - Generate a data analysis prompt
2. **code_review** - Generate a code review prompt

## Usage Examples

### Math Tools

#### Example 1: Basic Addition
```python
# Simple integer addition
add(a=5, b=3)

# Output:
8
```

#### Example 2: Decimal Addition
```python
# Works with decimals too
add(a=10.5, b=20.7)

# Output:
31.2
```

#### Example 3: Chained Operations
```python
# Chain multiple operations
result = add(a=multiply(a=2, b=3), b=10)

# Output:
16  (2*3 + 10 = 16)
```

### User Search Tool

#### Example 1: Search by Name
```python
# Find users by name
simple_search_users(query="Alice", response_format="markdown")

# Output:
# User Search Results: 'Alice'
# 
# Found 1 user(s) total (showing 1 from offset 0)
# 
# ## Alice Johnson (1)
# - **Email**: alice@example.com
# - **Team**: Engineering
```

#### Example 2: Search by Team with Pagination
```python
# First page - Engineering team
simple_search_users(query="Engineering", limit=2, offset=0)

# Second page - Get more results
simple_search_users(query="Engineering", limit=2, offset=2)

# Check has_more in structured_content to know if more pages exist
```

#### Example 3: Machine-Readable JSON Format
```python
# Get structured data for programmatic processing
simple_search_users(query="bob", response_format="json")

# Output:
{
  "total": 1,
  "count": 1,
  "offset": 0,
  "has_more": false,
  "next_offset": null,
  "users": [
    {
      "id": "2",
      "name": "Bob Smith",
      "email": "bob@example.com",
      "team": "Marketing"
    }
  ]
}
```

### Long Running Task

#### Example 1: Short Task
```python
# Quick task with 2 seconds duration
long_running_task(duration_seconds=2)

# Progress updates sent during execution:
# 0% → 10% → 20% → ... → 100%
```

#### Example 2: Monitoring Progress
```python
# Monitor progress in real-time
# Each step reports: "Processing step X/10"
# Final report: "Complete!"

# Useful for:
# - Data processing jobs
# - Report generation
# - Batch operations
```

#### Example 3: Error Handling
```python
# Task with invalid duration (will fail validation)
long_running_task(duration_seconds=15)

# Raises validation error (max is 10 seconds)
```

### Resource Access

#### Example 1: Configuration Resource
```
# Access application settings
URI: config://app_settings

Returns:
{
  "version": "2.0.0",
  "name": "Simple MCP Server",
  "features": {
    "search": true,
    "notifications": true,
    "dark_mode": false
  }
}
```

#### Example 2: User Profile Resource
```
# Get specific user profile
URI: user://1/profile

Returns:
{
  "id": "1",
  "name": "Alice Johnson",
  "email": "alice@example.com",
  "team": "Engineering"
}
```

#### Example 3: Dynamic Data Resource
```
# Data with query parameters
URI: data://mydata?format=json&limit=5

Returns:
{
  "id": "mydata",
  "format": "json",
  "limit": 5,
  "data": ["item_0", "item_1", "item_2", "item_3", "item_4"]
}
```

#### Example 4: Wildcard File Resource
```
# Access any file path using wildcard pattern
URI: files://documents/report.pdf

Returns:
Content-Type: text/plain
Content: Content of file at path: documents/report.pdf
```

#### Example 5: Wildcard with JSON File
```
# Access JSON file (auto-detects MIME type)
URI: files://config/settings.json

Returns:
{
  "path": "config/settings.json",
  "content": "simulated json"
}
```

#### Example 6: Wildcard with Markdown File
```
# Access markdown file
URI: files://docs/readme.md

Returns:
# File: docs/readme.md

This is a markdown file content.
```

#### Example 7: Search Resource
```
# Search for documents
URI: search://python?type=document&limit=5

Returns (JSON):
{
  "query": "python",
  "type": "document",
  "limit": 5,
  "results": [
    {"title": "Result 0 for 'python'", "type": "document", "relevance": 1.0},
    ...
  ]
}
```

#### Example 8: Search with Filters
```
# Search images with limit
URI: search://logo?type=image&limit=3

Returns (Markdown):
# Search Results for 'logo'

**Type**: image
**Limit**: 3

Found 3 results:

- Result 0 for 'logo' (relevance: 1.00)
- Result 1 for 'logo' (relevance: 0.90)
- Result 2 for 'logo' (relevance: 0.80)
```

### Prompt Templates

#### Example 1: Data Analysis
```python
# Generate analysis prompt
analyze_data_prompt(
    data_points=[23.5, 45.2, 67.8, 12.3, 89.1],
    context="Monthly sales figures for Q1 2024"
)

# Generated prompt asks for:
# 1. Summary statistics (mean, median, min, max)
# 2. Notable patterns or trends
# 3. Recommendations for further analysis
```

#### Example 2: Code Review
```python
# Generate code review prompt
code_review_prompt(
    code="""
def calculate_total(items):
    return sum(item.price for item in items)
""",
    language="Python"
)

# Generated prompt requests feedback on:
# 1. Code quality and readability
# 2. Potential bugs or issues
# 3. Best practices compliance
# 4. Suggestions for improvement
```

#### Example 3: Multi-Turn Conversation
```python
# analyze_data_prompt creates a multi-turn conversation:
# Message 1 (User): "Please analyze these data points..."
# Message 2 (Assistant): "I'll analyze this data carefully."

# This primes the LLM to provide structured analysis
```

## Best Practices Demonstrated

### Production Configuration

This example uses production-safe settings:

```python
mcp = FastMCP(
    name="simple_mcp",
    mask_error_details=True,  # Hides internal errors from clients
    on_duplicate="warn"
)
```

**Why `mask_error_details=True`?**
- Prevents exposure of sensitive internal information
- Returns generic error messages to clients
- Logs detailed errors server-side for debugging
- Set to `False` only during development for detailed debugging

### Pagination Implementation

The `simple_search_users` tool demonstrates proper pagination:

```python
def search_users(
    query: str,
    limit: int = 20,   # Respects limit parameter
    offset: int = 0    # Supports pagination
) -> ToolResult:
    # Returns pagination metadata
    return ToolResult(
        structured_content={
            "total": total_count,
            "count": len(results),
            "offset": offset,
            "has_more": has_more,      # Whether more results exist
            "next_offset": next_offset  # Offset for next page
        }
    )
```

**Pagination Standards:**
- Always respect the `limit` parameter (1-100)
- Return `has_more` boolean to indicate if more results exist
- Return `next_offset` for cursor-based pagination
- Include `total` count when feasible

### Error Handling with ToolError and ResourceError

```python
from fastmcp.exceptions import ToolError, ResourceError

@mcp.tool
def delete_user(user_id: str) -> str:
    """Delete a user (demonstrates error handling)."""
    if user_id == "admin":
        raise ToolError("Cannot delete admin user")  # Always sent to clients
    if not any(u["id"] == user_id for u in sample_users):
        raise ResourceError(f"User with ID '{user_id}' not found")  # Always sent
    return f"User {user_id} deleted successfully"
```

**Key Points:**
- Use `ToolError` for business logic errors
- Use `ResourceError` for resource-not-found errors
- These errors are always sent to clients, even when `mask_error_details=True`
- Provide actionable error messages with suggested next steps

### Structured Output with ToolResult

```python
return ToolResult(
    content=[TextContent(type="text", text="Human-readable summary")],
    structured_content={"total": 1, "users": [...]},  # Machine-readable
    meta={"query": query, "execution_time_ms": 123}
)
```

**Benefits:**
- `content`: Human-readable text for LLM consumption
- `structured_content`: Machine-readable data for programmatic processing
- `meta`: Additional metadata about the operation

## Configuration Reference

| Setting | Value | Purpose |
|---------|-------|---------|
| `mask_error_details` | `True` | Hide internal errors in production |
| `strict_input_validation` | `False` | Allow flexible type coercion for LLMs |
| `on_duplicate` | `"warn"` | Warn on duplicate tool registration |

## Testing

Test the pagination feature:

```python
# Test with small limit
simple_search_users(query="", limit=2, offset=0)
simple_search_users(query="", limit=2, offset=2)

# Test JSON format
simple_search_users(query="alice", response_format="json")

# Test error handling
delete_user(user_id="999")  # Should raise ResourceError
```

## Next Steps

- Check out the [advanced_mcp example](../advanced_mcp/) for middleware and advanced features
- Review the [api_integration_example](../api_integration_example/) for real API integration
- Read the [FastMCP documentation](https://gofastmcp.com) for more features
- See [MCP best practices](../../mcp-builder/reference/mcp_best_practices.md) for standards
