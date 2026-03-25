# Advanced FastMCP Server Example

This example demonstrates advanced FastMCP features following official best practices.

## Features Demonstrated

### Middleware Stack (In Correct Order)

The middleware stack follows the recommended execution order:

1. **Error Handling** - Centralized error handling with traceback logging (executes first)
2. **Rate Limiting** - 5 requests/second with 10 burst capacity
3. **Timing** - Execution time tracking for all operations
4. **Logging** - Structured logging with payload truncation
5. **Caching** - Response caching for product operations (30s TTL, executes last)

```python
mcp.add_middleware(ErrorHandlingMiddleware(include_traceback=True))
mcp.add_middleware(RateLimitingMiddleware(max_requests_per_second=5.0, burst_capacity=10))
mcp.add_middleware(TimingMiddleware())
mcp.add_middleware(LoggingMiddleware(include_payloads=False, max_payload_length=500))
mcp.add_middleware(ResponseCachingMiddleware(
    list_tools_settings=ListToolsSettings(ttl=60),
    call_tool_settings=CallToolSettings(ttl=30, included_tools=["get_product", "search_products"])
))
```

**Why This Order Matters:**
- Error handling wraps everything to catch all exceptions
- Rate limiting protects against abuse before processing
- Timing measures actual execution time (excluding rate limiting delays)
- Logging captures request/response details
- Caching returns early when cache hits occur

### Middleware Configuration Details

#### ErrorHandlingMiddleware

```python
ErrorHandlingMiddleware(
    include_traceback=True,      # Include stack trace in logs (not sent to client)
    log_level="error",           # Logging level for errors
    mask_internal_errors=False   # Set True to hide all internal errors
)
```

**Configuration Options:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `include_traceback` | bool | `True` | Whether to include stack traces in server logs |
| `log_level` | str | `"error"` | Log level for error messages |
| `mask_internal_errors` | bool | `False` | Hide all internal errors (use with `mask_error_details=True`) |

**When to Use:**
- ✅ Always add as first middleware
- ✅ Set `include_traceback=True` in development
- ✅ Set `include_traceback=False` in production (logs are cleaner)

#### RateLimitingMiddleware

```python
RateLimitingMiddleware(
    max_requests_per_second=5.0,  # Sustained rate limit
    burst_capacity=10,            # Maximum burst size
    key_func=None                 # Custom key function for rate limiting
)
```

**Configuration Options:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `max_requests_per_second` | float | `10.0` | Sustained request rate |
| `burst_capacity` | int | `20` | Maximum concurrent requests allowed |
| `key_func` | callable | `None` | Function to extract rate limit key (default: per-client IP) |

**Custom Key Function Example:**
```python
def api_key_rate_limit(ctx: Context) -> str:
    """Rate limit by API key instead of IP."""
    api_key = ctx.headers.get("X-API-Key", "anonymous")
    return api_key

mcp.add_middleware(RateLimitingMiddleware(
    max_requests_per_second=100.0,  # Higher limit for authenticated users
    key_func=api_key_rate_limit
))
```

**Rate Limit Response:**
When rate limited, clients receive:
```json
{
  "error": {
    "code": "RATE_LIMITED",
    "message": "Rate limit exceeded. Please wait before making more requests.",
    "data": {
      "retry_after": 0.5  // Seconds to wait
    }
  }
}
```

#### TimingMiddleware

```python
TimingMiddleware(
    log_threshold=1.0,        # Log slow operations (>1 second)
    include_in_response=False # Include timing in response headers
)
```

**Configuration Options:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `log_threshold` | float | `1.0` | Log warning if execution exceeds this threshold (seconds) |
| `include_in_response` | bool | `False` | Add `X-Execution-Time` header to responses |

**Slow Query Logging:**
```python
# Automatically logs warnings for slow tools
# Output: ⚠️ Tool 'search_products' took 2.34s (threshold: 1.00s)
```

#### LoggingMiddleware

```python
LoggingMiddleware(
    include_payloads=False,       # Log request/response payloads
    max_payload_length=500,       # Truncate long payloads
    log_level="info",             # Default log level
    exclude_tools=None            # Tools to exclude from logging
)
```

**Configuration Options:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `include_payloads` | bool | `False` | Whether to log full request/response payloads |
| `max_payload_length` | int | `500` | Maximum characters to log before truncation |
| `log_level` | str | `"info"` | Default logging level |
| `exclude_tools` | list | `None` | List of tool names to skip logging |

**Security Best Practice:**
```python
# Don't log sensitive data
LoggingMiddleware(
    include_payloads=True,
    exclude_tools=["authenticate_user", "process_payment"]  # Skip sensitive tools
)
```

#### ResponseCachingMiddleware

```python
ResponseCachingMiddleware(
    list_tools_settings=ListToolsSettings(
        ttl=60,                    # Cache duration for list_tools (seconds)
        max_size=100               # Maximum cached responses
    ),
    call_tool_settings=CallToolSettings(
        ttl=30,                    # Default cache duration for call_tool
        included_tools=[           # Only cache these tools
            "get_product", 
            "search_products"
        ],
        excluded_tools=[           # Never cache these tools
            "update_inventory",
            "process_payment"
        ]
    )
)
```

**Configuration Options:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `list_tools_settings.ttl` | int | `60` | Cache duration for tool listings |
| `call_tool_settings.ttl` | int | `30` | Default cache duration for tool calls |
| `call_tool_settings.included_tools` | list | `None` | Whitelist of tools to cache |
| `call_tool_settings.excluded_tools` | list | `None` | Blacklist of tools to not cache |
| `call_tool_settings.max_size` | int | `1000` | Maximum cached responses |

**Cache Invalidation:**
```python
# Clear cache programmatically
from fastmcp.server.middleware.caching import clear_cache

@mcp.tool()
async def refresh_product_data(ctx: Context):
    """Refresh product data and clear cache."""
    await fetch_latest_products()
    clear_cache(tool_names=["get_product", "search_products"])
    return ToolResult(content="Cache cleared")
```

### Middleware Execution Flow

```
Request → [1.ErrorHandling] → [2.RateLimit] → [3.Timing] → [4.Logging] → [5.Caching]
                                                                        ↓
Response ← [1.ErrorHandling] ← [2.RateLimit] ← [3.Timing] ← [4.Logging] ← [Tool Execution]
```

**Example Request Flow:**

1. **ErrorHandling**: Wraps entire execution in try-catch
2. **RateLimit**: Checks if client exceeded rate limit (blocks if exceeded)
3. **Timing**: Records start time
4. **Logging**: Logs incoming request
5. **Caching**: Checks cache
   - **Hit**: Returns cached response immediately
   - **Miss**: Continues to tool execution
6. **Tool Execution**: Runs the actual tool logic
7. **Caching**: Stores response in cache (if cacheable)
8. **Logging**: Logs outgoing response
9. **Timing**: Calculates and logs execution duration
10. **ErrorHandling**: Catches any unhandled exceptions

### Common Middleware Configurations

#### Production Configuration

```python
# Production-ready middleware stack
mcp.add_middleware(ErrorHandlingMiddleware(
    include_traceback=False,  # Cleaner logs
    log_level="warning"       # Only log warnings and errors
))
mcp.add_middleware(RateLimitingMiddleware(
    max_requests_per_second=100.0,
    burst_capacity=50
))
mcp.add_middleware(TimingMiddleware(
    log_threshold=2.0,         # Alert on very slow queries
    include_in_response=True   # Help with debugging
))
mcp.add_middleware(LoggingMiddleware(
    include_payloads=False,    # Reduce log volume
    max_payload_length=200,
    exclude_tools=["health_check"]
))
mcp.add_middleware(ResponseCachingMiddleware(
    list_tools_settings=ListToolsSettings(ttl=300),  # 5 minutes
    call_tool_settings=CallToolSettings(
        ttl=60,
        included_tools=["get_*", "search_*"],  # Cache read operations
        excluded_tools=["update_*", "delete_*"]  # Never cache writes
    )
))
```

#### Development Configuration

```python
# Development-friendly middleware
mcp.add_middleware(ErrorHandlingMiddleware(
    include_traceback=True,    # Detailed debugging info
    log_level="debug"
))
mcp.add_middleware(RateLimitingMiddleware(
    max_requests_per_second=1000.0,  # High limit for testing
    burst_capacity=100
))
mcp.add_middleware(TimingMiddleware(
    log_threshold=0.1,         # Catch all slow queries
    include_in_response=True
))
mcp.add_middleware(LoggingMiddleware(
    include_payloads=True,     # Full request/response logging
    max_payload_length=2000
))
# No caching in development
```

#### API-Focused Configuration

```python
# For MCP servers exposing REST APIs
mcp.add_middleware(ErrorHandlingMiddleware(include_traceback=False))
mcp.add_middleware(RateLimitingMiddleware(
    max_requests_per_second=50.0,
    key_func=lambda ctx: ctx.headers.get("X-API-Key", "default")
))
mcp.add_middleware(LoggingMiddleware(
    include_payloads=True,
    exclude_tools=["health", "status"]
))
mcp.add_middleware(ResponseCachingMiddleware(
    call_tool_settings=CallToolSettings(
        ttl=300,  # 5 minutes for API responses
        included_tools=["get_*", "list_*", "search_*"]
    )
))
```

### Server Features

- **Custom Routes**: `/health` and `/status` endpoints for monitoring
- **Lifespan Management**: Startup/shutdown hooks for resource initialization
- **Context State**: Request-scoped state storage across tool calls
- **Production Configuration**: `mask_error_details=True` for security

### Component Types

- **Tools**: Product management with structured output (`ToolResult`)
- **Resources**: Product data access with `ResourceResult`
- **Prompts**: Product analysis templates with `PromptResult`

## Configuration Files

- `fastmcp.json`: Production configuration (STDIO transport)
- `fastmcp-dev.json`: Development configuration (HTTP transport with debug logging)

## Running the Server

### Using FastMCP CLI (Recommended)

```bash
# Auto-detect fastmcp.json
cd examples/advanced_mcp
fastmcp run

# Or specify configuration file
fastmcp run fastmcp-dev.json

# Skip environment setup if already installed
fastmcp run --skip-env
```

### Using Python Directly

```bash
# STDIO transport (default)
python advanced_mcp.py

# HTTP transport
python advanced_mcp.py --transport http --port 8000
```

## HTTP Endpoints

When running with HTTP transport, these endpoints are available:

- `GET /health` - Health check (returns "OK")
- `GET /status` - Detailed server status (JSON)
- `/mcp/` - MCP protocol endpoint

## Available Tools

| Tool | Description | Tags | Pagination |
|------|-------------|------|------------|
| `get_product` | Get product details by ID | products, read-only | No |
| `search_products` | Search products with filters | products, search, read-only | **Yes** |
| `update_inventory` | Update product stock status | inventory, write | No |
| `get_context_info` | Get current request context | utility, context | No |

### search_products with Pagination

The `search_products` tool demonstrates complete pagination support:

```python
# First page
search_products(query="electronics", limit=10, offset=0)

# Response includes:
{
  "total": 25,           # Total matching products
  "count": 10,           # Products in this response
  "offset": 0,           # Current offset
  "has_more": true,      # More results available
  "next_offset": 10,     # Offset for next page
  "products": [...]      # Product list
}

# Second page
search_products(query="electronics", limit=10, offset=10)
```

**Pagination Parameters:**
- `limit` (1-100): Maximum results to return (default: 20)
- `offset` (>=0): Number of results to skip (default: 0)

## Available Resources

| URI | Description |
|-----|-------------|
| `products://all` | Get all products as JSON and Markdown |
| `products://{product_id}/details` | Get product details by ID |

## Available Prompts

| Name | Description |
|------|-------------|
| `analyze_products_prompt` | Generate product analysis prompts (summary, pricing, inventory) |

## Best Practices Followed

### 1. Production Security Configuration

```python
mcp = FastMCP(
    name="advanced_mcp",
    mask_error_details=True,  # Hide internal errors in production
    on_duplicate="error"      # Prevent duplicate registrations
)
```

**Security Benefits:**
- Internal error details are hidden from clients
- Only generic error messages are returned
- Detailed errors are logged server-side
- Prevents information disclosure vulnerabilities

### 2. Comprehensive Error Handling

```python
from fastmcp.exceptions import ToolError, ResourceError

@mcp.tool
async def get_product(product_id: str, ctx: Context) -> ToolResult:
    """Get product details by ID."""
    await ctx.debug(f"Fetching product: {product_id}")
    
    for product in sample_products:
        if product["id"] == product_id:
            return ToolResult(...)
    
    raise ResourceError(f"Product with ID '{product_id}' not found")
```

**Error Handling Standards:**
- Use `ToolError` for business logic violations
- Use `ResourceError` for resource-not-found scenarios
- These errors bypass `mask_error_details` and are always sent
- Provide actionable messages with suggested fixes

### 3. Structured Output with ToolResult

```python
return ToolResult(
    content=[TextContent(type="text", text="Human-readable summary")],
    structured_content={"product_id": product_id, "in_stock": True},
    meta={"timestamp": int(time.time())}
)
```

**Output Structure:**
- `content`: Human-readable text for LLM consumption
- `structured_content`: Machine-readable data for parsing
- `meta`: Operation metadata (timing, source, etc.)

### 4. Context Usage for Logging and State

```python
@mcp.tool
async def update_inventory(product_id: str, in_stock: bool, ctx: Context) -> ToolResult:
    """Update product inventory status."""
    await ctx.info(f"Updating inventory for product {product_id}: in_stock={in_stock}")
    
    # Set state for later retrieval
    ctx.set_state("last_accessed_product", product_id)
    
    # ... operation logic ...
```

**Context Capabilities:**
- `ctx.info()`, `ctx.debug()`, `ctx.error()`: Logging at different levels
- `ctx.set_state()`, `ctx.get_state()`: Request-scoped state storage
- `ctx.report_progress()`: Progress reporting for long operations
- `ctx.read_resource()`: Access resources from within tools

### 5. Parameter Validation with Field Constraints

```python
from pydantic import Field
from typing import Annotated

@mcp.tool
async def search_products(
    query: Annotated[str, Field(description="Search query", min_length=1)],
    min_price: Annotated[float, "Minimum price filter"] = None,
    max_price: Annotated[float, "Maximum price filter"] = None,
    limit: Annotated[int, Field(description="Max results", ge=1, le=100)] = 20,
    offset: Annotated[int, Field(description="Pagination offset", ge=0)] = 0
) -> ToolResult:
    pass
```

**Validation Constraints:**
- `ge`, `le`: Numeric range validation
- `min_length`, `max_length`: String length validation
- `pattern`: Regex pattern matching
- Custom validators with `@field_validator`

### 6. Tag-Based Component Filtering

```python
@mcp.tool(tags={"products", "read-only"}, annotations={"readOnlyHint": True})
async def get_product(...) -> ToolResult:
    pass

@mcp.tool(tags={"inventory", "write"}, annotations={"destructiveHint": False})
async def update_inventory(...) -> ToolResult:
    pass
```

**Tag Benefits:**
- Categorize tools for selective exposure
- Enable/disable components by tag
- Help clients understand tool capabilities

### 7. Lifespan Management

```python
async def lifespan():
    """Server lifespan: setup and teardown logic."""
    print("🚀 Starting Advanced FastMCP Server...")
    print("  - Initializing database connection...")
    await asyncio.sleep(0.1)  # Simulate initialization
    print("  - Database connected!")
    
    yield  # Server runs here
    
    print("\n🛑 Shutting down server...")
    print("  - Closing database connection...")
    await asyncio.sleep(0.1)  # Simulate cleanup
    print("  - Database closed!")

mcp = FastMCP(name="advanced_mcp", lifespan=lifespan)
```

**Lifespan Use Cases:**
- Initialize database connections
- Load configuration files
- Set up caches
- Clean shutdown of resources

## Testing

### Product Search Tool Usage Scenarios

#### Scenario 1: Basic Product Search
```python
# Search for laptops
search_products(query="laptop", limit=5, offset=0)

# Output shows matching products with pagination
# Use offset to get more results if has_more=true
```

#### Scenario 2: Advanced Filtering
```python
# Find electronics within price range
search_products(
    query="",
    category="Electronics",
    min_price=100.0,
    max_price=500.0,
    in_stock_only=True,
    limit=10
)

# Filters applied:
# - Category: Electronics only
# - Price: $100 - $500
# - Stock: In stock items only
```

#### Scenario 3: Combined Search and Filter
```python
# Search wireless products under $50
search_products(
    query="wireless",
    category="Electronics",
    max_price=50.0,
    in_stock_only=True
)

# Combines text search with structured filters
# Useful for e-commerce product discovery
```

### Get Product Tool

#### Scenario 1: Get Product Details
```python
# Fetch specific product by ID
get_product(product_id="1")

# Returns full product details in structured format
```

#### Scenario 2: Handle Not Found
```python
# Try to get non-existent product
get_product(product_id="999")

# Raises ResourceError with helpful message
# Error is always sent to clients (bypasses mask_error_details)
```

#### Scenario 3: JSON Format Response
```python
# Get machine-readable format
get_product(product_id="2", response_format="json")

# Returns structured JSON for programmatic processing
```

### Update Inventory Tool

#### Scenario 1: Mark as In Stock
```python
# Restock a product
update_inventory(product_id="1", in_stock=True)

# Returns confirmation of update
```

#### Scenario 2: Mark as Out of Stock
```python
# Mark product as unavailable
update_inventory(product_id="3", in_stock=False)

# Updates inventory status
```

#### Scenario 3: Handle Invalid Product
```python
# Try to update non-existent product
update_inventory(product_id="invalid")

# Raises ToolError: Product not found
```

### Context Info Tool

#### Scenario 1: Debug Request Context
```python
# Get current request information
get_context_info()

# Returns:
# - Request ID for tracing
# - Last accessed product from state
```

#### Scenario 2: Track User Journey
```python
# Multiple tool calls share context state
get_product(product_id="1")  # Sets last_accessed_product
get_context_info()            # Shows "1"
```

#### Scenario 3: Cross-Tool State
```python
# State persists across tool calls in same session
update_inventory(product_id="2", in_stock=True)
get_context_info()  # Shows "2" as last product
```

### Middleware Testing

#### Scenario 1: Test Rate Limiting
```python
# Make rapid requests to trigger rate limiting
for i in range(20):
    get_product(product_id="1")

# After burst capacity exceeded, receives 429 error
# Error includes retry_after delay
```

#### Scenario 2: Test Caching
```python
# First call - cache miss
get_product(product_id="1")  # Executes tool

# Second call within TTL - cache hit
get_product(product_id="1")  # Returns cached response (faster)
```

#### Scenario 3: Monitor Timing
```python
# Slow operations are logged
search_products(query="")  # If takes >1s, logs warning

# Check server logs for:
# ⚠️ Tool 'search_products' took 2.34s (threshold: 1.00s)
```

### Resource Access Scenarios

#### Scenario 1: List All Products
```
URI: products://all

Returns complete product catalog in both JSON and Markdown formats
```

#### Scenario 2: Get Product Details
```
URI: products://1/details

Returns formatted details for specific product
```

#### Scenario 3: Health Check
```
GET /health

Returns: OK
```

### Prompt Template Scenarios

#### Scenario 1: Product Summary Analysis
```python
analyze_products_prompt(analysis_type="summary")

# Generated prompt asks LLM to:
# 1. List all products with key features
# 2. Identify pricing tiers
# 3. Summarize stock availability
```

#### Scenario 2: Pricing Strategy Review
```python
analyze_products_prompt(analysis_type="pricing")

# Generated prompt requests:
# 1. Price distribution analysis
# 2. Competitive positioning
# 3. Discount recommendations
```

#### Scenario 3: Inventory Optimization
```python
analyze_products_prompt(analysis_type="inventory")

# Generated prompt covers:
# 1. Stock level assessment
# 2. Reorder recommendations
# 3. Dead stock identification
```

## Next Steps

- Review the [api_integration_example](../api_integration_example/) for real HTTP API integration
- Read the [FastMCP documentation](https://gofastmcp.com) for advanced features
- See [MCP best practices](../../mcp-builder/reference/mcp_best_practices.md) for standards
- Check [evaluation guidelines](../../mcp-builder/reference/evaluation.md) for testing
