# FastMCP API Integration Example

This example demonstrates how to integrate real external APIs into your FastMCP server using `httpx.AsyncClient` for async HTTP requests.

## What This Example Demonstrates

### Core Concepts

1. **Shared API Client** - Centralized HTTP client with consistent configuration
2. **Error Handling** - Comprehensive error handling with user-friendly messages
3. **Pagination** - Full pagination implementation with metadata
4. **Response Formats** - Dual support for JSON and Markdown formats
5. **Input Validation** - Pydantic Field constraints for parameter validation
6. **Production Configuration** - Security settings for production deployment

### Key Files

- `api_integration_example.py` - Main server implementation
- `requirements.txt` - Python dependencies

## Installation

```bash
pip install -r requirements.txt
```

## Running the Server

### STDIO Transport (Default)

```bash
python api_integration_example.py
```

### HTTP Transport

```bash
python api_integration_example.py --transport http --port 8000
```

### Using FastMCP CLI

```bash
# Auto-detect configuration
fastmcp run api_integration_example.py

# With HTTP transport
fastmcp run api_integration_example.py:mcp --transport http --port 8000
```

## Available Tools

### 1. api_get_posts

Fetch blog posts from the API with pagination support.

**Parameters:**
- `limit` (int, 1-100): Maximum results to return (default: 20)
- `offset` (int, >=0): Number of results to skip (default: 0)
- `response_format` (enum): 'markdown' or 'json' (default: 'markdown')

**Example Usage:**
```python
# First page
api_get_posts(limit=20, offset=0)

# Second page
api_get_posts(limit=20, offset=20)
```

**Response includes:**
- `total`: Total number of posts available
- `count`: Number of posts in this response
- `offset`: Current offset
- `has_more`: Whether more posts are available
- `next_offset`: Offset for the next page (if available)
- `posts`: List of post objects

### 2. api_get_post_by_id

Fetch a specific blog post by its ID.

**Parameters:**
- `post_id` (int, >=1): ID of the post to retrieve
- `response_format` (enum): 'markdown' or 'json'

**Example Usage:**
```python
api_get_post_by_id(post_id=1)
```

**Error Handling:**
- Returns error if post not found (404)
- Returns error if network error occurs

### 3. api_get_user_posts

Fetch all blog posts by a specific user ID.

**Parameters:**
- `user_id` (int, >=1): ID of the user
- `limit` (int, 1-100): Maximum posts to return (default: 20)
- `offset` (int, >=0): Pagination offset (default: 0)
- `response_format` (enum): 'markdown' or 'json'

**Example Usage:**
```python
# Get first 10 posts from user 5
api_get_user_posts(user_id=5, limit=10, offset=0)
```

**Multi-step Operation:**
This tool performs two API calls:
1. Fetches user information
2. Fetches all posts by that user

## Available Resources

### api://status

Check API availability status.

**Usage:**
```
Read resource: api://status
```

**Returns:**
```json
{
  "status": "healthy",
  "api_url": "https://jsonplaceholder.typicode.com"
}
```

## Best Practices Followed

### 1. Shared API Client

```python
async def _make_api_request(
    endpoint: str,
    method: str = "GET",
    params: Optional[Dict[str, Any]] = None,
    timeout: float = 30.0
) -> Any:
    """Reusable function for all API calls."""
    async with httpx.AsyncClient() as client:
        response = await client.request(...)
        response.raise_for_status()
        return response.json()
```

**Benefits:**
- Consistent timeout configuration
- Centralized error handling
- Easy to add authentication headers
- Single place to modify HTTP client settings

### 2. Error Handling

```python
def _format_api_error(error: Exception, context: str = "") -> str:
    """Format API errors into user-friendly messages."""
    if isinstance(error, httpx.HTTPStatusError):
        # Handle different status codes
    elif isinstance(error, httpx.TimeoutException):
        # Handle timeouts
    # ...
```

**Key Points:**
- Specific error messages for different error types
- Actionable suggestions for users
- No exposure of internal implementation details

### 3. Pagination Implementation

```python
@mcp.tool
async def api_get_posts(
    limit: Annotated[int, Field(ge=1, le=100)] = 20,
    offset: Annotated[int, Field(ge=0)] = 0
) -> ToolResult:
    # Calculate pagination metadata
    has_more = offset + len(results) < total_count
    next_offset = offset + len(results) if has_more else None
    
    return ToolResult(
        structured_content={
            "total": total_count,
            "count": len(results),
            "offset": offset,
            "has_more": has_more,
            "next_offset": next_offset,
            "posts": results
        }
    )
```

**Pagination Standards:**
- Always respect `limit` parameter
- Return `has_more` boolean
- Return `next_offset` for cursor-based pagination
- Include `total_count` when feasible

### 4. Response Format Support

```python
class ResponseFormat(str, Enum):
    MARKDOWN = "markdown"
    JSON = "json"

if response_format == ResponseFormat.MARKDOWN:
    # Human-readable formatted text
else:
    # Machine-readable JSON
```

**When to Use Each:**
- **Markdown**: Human readability, LLM consumption
- **JSON**: Programmatic processing, data extraction

### 5. Input Validation

```python
post_id: Annotated[int, Field(description="ID of the post", ge=1)]
limit: Annotated[int, Field(description="Max results", ge=1, le=100)]
```

**Validation Constraints:**
- `ge`, `le`: Greater/less than or equal
- `gt`, `lt`: Greater/less than
- `min_length`, `max_length`: String length constraints
- `pattern`: Regex pattern matching

### 6. Production Configuration

```python
mcp = FastMCP(
    name="api_integration_example",
    mask_error_details=True,  # Hide internal errors in production
    on_duplicate="error",     # Prevent duplicate tool registration
    strict_input_validation=False  # Flexible type coercion for LLMs
)
```

## Error Handling Examples

### 404 Not Found

```python
try:
    post_data = await _make_api_request(f"posts/{post_id}")
except httpx.HTTPStatusError as e:
    if e.response.status_code == 404:
        raise ToolError(f"Post with ID {post_id} not found. Please check the ID is correct.")
```

### Rate Limiting

```python
elif status == 429:
    return "Error: Rate limit exceeded. Please wait before making more requests."
```

### Timeout

```python
elif isinstance(error, httpx.TimeoutException):
    return "Error: Request timed out. Please try again or reduce the limit parameter."
```

## Testing the Example

### Post Retrieval Tool Usage Scenarios

#### Scenario 1: Fetch Recent Posts
```python
# Get first page of posts
api_get_posts(limit=10, offset=0)

# Returns 10 most recent posts with pagination metadata
# Check has_more to see if more pages exist
```

#### Scenario 2: Paginate Through All Posts
```python
# Page 1
api_get_posts(limit=20, offset=0)
# → has_more=true, next_offset=20

# Page 2
api_get_posts(limit=20, offset=20)
# → has_more=true, next_offset=40

# Continue until has_more=false
```

#### Scenario 3: JSON Format for Processing
```python
# Get machine-readable format
api_get_posts(response_format="json", limit=5)

# Returns structured JSON for programmatic parsing
# Useful for automated workflows
```

### Single Post Retrieval Scenarios

#### Scenario 1: Get Specific Post
```python
# Fetch post by ID
api_get_post_by_id(post_id=1)

# Returns full post details including title, body, userId
```

#### Scenario 2: Handle Missing Post
```python
# Try to get non-existent post
api_get_post_by_id(post_id=99999)

# Returns error: "Error: Resource not found. Please check the ID is correct."
```

#### Scenario 3: Markdown Format for Reading
```python
# Get human-readable format
api_get_post_by_id(post_id=1, response_format="markdown")

# Returns formatted content for easy reading
```

### User Posts Retrieval Scenarios

#### Scenario 1: Get User's Posts
```python
# Fetch all posts by user 1
api_get_user_posts(user_id=1, limit=10)

# Returns up to 10 posts by that user
```

#### Scenario 2: Pagination for Prolific Users
```python
# User with many posts - Page 1
api_get_user_posts(user_id=1, limit=10, offset=0)

# Page 2
api_get_user_posts(user_id=1, limit=10, offset=10)
```

#### Scenario 3: Handle Invalid User
```python
# Try non-existent user
api_get_user_posts(user_id=99999)

# Returns error message (graceful handling)
```

### Error Handling Scenarios

#### Scenario 1: Network Timeout
```python
# API slow to respond
api_get_posts(limit=100)  # Large request may timeout

# Returns: "Error: Request timed out. Please try again or reduce the limit parameter."
```

#### Scenario 2: Rate Limiting
```python
# Too many rapid requests
# API returns 429

# Returns: "Error: Rate limit exceeded. Please wait before making more requests."
```

#### Scenario 3: Server Error
```python
# API experiencing issues (500 error)

# Returns: "Error: Internal server error. Please try again later."
```

### Complete Workflow Example

```python
# Step 1: List recent posts
posts_result = api_get_posts(limit=5)

# Step 2: Get details of first post
first_post_id = posts_result.structured_content["posts"][0]["id"]
api_get_post_by_id(post_id=first_post_id)

# Step 3: Get author's other posts
author_id = posts_result.structured_content["posts"][0]["userId"]
api_get_user_posts(user_id=author_id, limit=5)
```

## Adapting to Your API

To use this example with your own API:

1. **Update Configuration**
   ```python
   API_BASE_URL = "https://your-api.com/v1"
   API_TIMEOUT = 30.0
   ```

2. **Add Authentication**
   ```python
   async def _make_api_request(...):
       async with httpx.AsyncClient() as client:
           client.headers["Authorization"] = f"Bearer {API_KEY}"
           # ...
   ```

3. **Define Your Data Models**
   ```python
   @dataclass
   class YourResource:
       id: str
       name: str
       # ...
   ```

4. **Implement Your Tools**
   - Follow the same pattern as `api_get_posts`
   - Add proper pagination
   - Support both response formats
   - Implement comprehensive error handling

## Next Steps

- Check out the [FastMCP documentation](https://gofastmcp.com) for more features
- Review `simple_mcp` and `advanced_mcp` examples for other FastMCP features
- Read the [MCP best practices guide](../../mcp-builder/reference/mcp_best_practices.md)
