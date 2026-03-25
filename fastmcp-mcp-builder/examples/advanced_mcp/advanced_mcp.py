#!/usr/bin/env python3
"""
Advanced FastMCP Server Example.

This example demonstrates advanced FastMCP features:
- Middleware (logging, timing, caching, rate limiting, error handling)
- Custom routes for health checks
- Context state management
- Lifespan for server startup/shutdown
- Comprehensive error handling
"""

from fastmcp import FastMCP, Context
from fastmcp.exceptions import ToolError, ResourceError
from fastmcp.tools.tool import ToolResult
from fastmcp.resources import ResourceResult, ResourceContent
from fastmcp.prompts import Message, PromptResult
from fastmcp.server.middleware import (
    LoggingMiddleware,
    TimingMiddleware,
    ErrorHandlingMiddleware,
    RateLimitingMiddleware,
    ResponseCachingMiddleware
)
from fastmcp.server.middleware.caching import CallToolSettings, ListToolsSettings
from starlette.requests import Request
from starlette.responses import PlainTextResponse, JSONResponse
from mcp.types import TextContent
from typing import List, Dict, Any, Annotated
from pydantic import Field
from dataclasses import dataclass
import json
import time
import asyncio

# Character limit for response truncation
# Prevents overwhelming LLM context with too much data
CHARACTER_LIMIT = 25000


@dataclass
class Product:
    """Product dataclass for structured output."""
    id: str
    name: str
    price: float
    category: str
    in_stock: bool


sample_products = [
    {"id": "1", "name": "Laptop Pro", "price": 1299.99, "category": "Electronics", "in_stock": True},
    {"id": "2", "name": "Wireless Mouse", "price": 49.99, "category": "Electronics", "in_stock": True},
    {"id": "3", "name": "Desk Chair", "price": 299.99, "category": "Furniture", "in_stock": False},
    {"id": "4", "name": "Monitor 27\"", "price": 399.99, "category": "Electronics", "in_stock": True},
]


async def lifespan():
    """Server lifespan: setup and teardown logic."""
    print("🚀 Starting Advanced FastMCP Server...")
    print("  - Initializing database connection...")
    await asyncio.sleep(0.1)
    print("  - Database connected!")
    print("  - Loading cache...")
    await asyncio.sleep(0.1)
    print("  - Cache loaded!")
    print("✅ Server startup complete!")
    yield
    print("\n🛑 Shutting down server...")
    print("  - Closing database connection...")
    await asyncio.sleep(0.1)
    print("  - Database closed!")
    print("  - Saving cache...")
    await asyncio.sleep(0.1)
    print("  - Cache saved!")
    print("✅ Server shutdown complete!")


mcp = FastMCP(
    name="advanced_mcp",
    instructions="""
        This is an advanced product management server with middleware.
        Features include: product search, inventory management,
        caching, rate limiting, logging, and timing.
        
        Use get_product to retrieve product details,
        search_products to find products,
        and update_inventory to modify stock levels.
    """,
    version="1.0.0",
    website_url="https://example.com/advanced-mcp",
    lifespan=lifespan,
    strict_input_validation=False,
    mask_error_details=True,  # Production: masks internal errors; set False for debugging
    on_duplicate="error"
)


mcp.add_middleware(ErrorHandlingMiddleware(include_traceback=True))
mcp.add_middleware(RateLimitingMiddleware(max_requests_per_second=5.0, burst_capacity=10))
mcp.add_middleware(TimingMiddleware())
mcp.add_middleware(LoggingMiddleware(include_payloads=False, max_payload_length=500))
mcp.add_middleware(ResponseCachingMiddleware(
    list_tools_settings=ListToolsSettings(ttl=60),
    call_tool_settings=CallToolSettings(ttl=30, included_tools=["get_product", "search_products"])
))


@mcp.custom_route("/health", methods=["GET"])
async def health_check(request: Request) -> PlainTextResponse:
    """Health check endpoint for monitoring."""
    return PlainTextResponse("OK")


@mcp.custom_route("/status", methods=["GET"])
async def server_status(request: Request) -> JSONResponse:
    """Detailed server status endpoint."""
    return JSONResponse({
        "status": "healthy",
        "server": mcp.name,
        "version": mcp.version,
        "timestamp": int(time.time())
    })


@mcp.tool(tags={"products", "read-only"}, annotations={"readOnlyHint": True})
async def get_product(
    product_id: Annotated[str, "ID of the product to retrieve"],
    ctx: Context
) -> ToolResult:
    """Get product details by ID with caching support."""
    await ctx.debug(f"Fetching product: {product_id}")
    ctx.set_state("last_accessed_product", product_id)
    
    for product in sample_products:
        if product["id"] == product_id:
            product_data = Product(**product)
            return ToolResult(
                content=[TextContent(type="text", text=json.dumps(product_data.__dict__, indent=2))],
                structured_content=product_data.__dict__,
                meta={"cached": False, "source": "database"}
            )
    
    raise ResourceError(f"Product with ID '{product_id}' not found")


@mcp.tool(tags={"products", "search", "read-only"}, annotations={"readOnlyHint": True})
async def search_products(
    query: Annotated[str, Field(description="Search query for products", min_length=1)],
    category: Annotated[str, "Filter by category (optional)"] = None,
    min_price: Annotated[float, "Minimum price filter (optional)"] = None,
    max_price: Annotated[float, "Maximum price filter (optional)"] = None,
    in_stock_only: Annotated[bool, "Only show in-stock products"] = False,
    limit: Annotated[int, Field(description="Maximum results to return", ge=1, le=100)] = 20,
    offset: Annotated[int, Field(description="Number of results to skip for pagination", ge=0)] = 0,
    ctx: Context = None
) -> ToolResult:
    """Search products with multiple filters and pagination support.
    
    This tool supports comprehensive filtering and pagination.
    Always respect the limit parameter and return pagination metadata.
    
    Args:
        query: Search query for product names or categories
        category: Filter by category (optional, e.g., 'Electronics', 'Furniture')
        min_price: Minimum price filter (optional)
        max_price: Maximum price filter (optional)
        in_stock_only: Only show in-stock products (default: False)
        limit: Maximum results to return (1-100, default: 20)
        offset: Number of results to skip for pagination (default: 0)
        ctx: FastMCP context for logging
    
    Returns:
        ToolResult with both human-readable and structured content.
        Structured content includes pagination metadata: total, count, offset, has_more, next_offset
    
    Pagination Example:
        - First page: limit=20, offset=0
        - Second page: limit=20, offset=20
        - Check has_more to determine if additional pages exist
    """
    if ctx:
        await ctx.info(f"Searching products with query: '{query}'")
    
    query_lower = query.lower()
    all_matches = []
    
    # Find all matching products first
    for product in sample_products:
        if query_lower not in product["name"].lower() and query_lower not in product["category"].lower():
            continue
        
        if category and product["category"].lower() != category.lower():
            continue
        
        if min_price is not None and product["price"] < min_price:
            continue
        
        if max_price is not None and product["price"] > max_price:
            continue
        
        if in_stock_only and not product["in_stock"]:
            continue
        
        all_matches.append(Product(**product))
    
    total_count = len(all_matches)
    
    # Apply pagination to get only the requested slice
    paginated_results = all_matches[offset:offset + limit]
    
    # Calculate pagination metadata
    has_more = offset + len(paginated_results) < total_count
    next_offset = offset + len(paginated_results) if has_more else None
    
    markdown_lines = [f"# Product Search Results: '{query}'", ""]
    if not paginated_results:
        markdown_lines.append("No products found matching your criteria.")
    else:
        markdown_lines.append(f"Found {total_count} product(s) total (showing {len(paginated_results)} from offset {offset})")
        if has_more:
            markdown_lines.append(f"*Use offset={next_offset} to see more results*")
        markdown_lines.append("")
        for product in paginated_results:
            stock_status = "✅ In Stock" if product.in_stock else "❌ Out of Stock"
            markdown_lines.append(f"## {product.name} (ID: {product.id})")
            markdown_lines.append(f"- **Price**: ${product.price:.2f}")
            markdown_lines.append(f"- **Category**: {product.category}")
            markdown_lines.append(f"- **Status**: {stock_status}")
            markdown_lines.append("")
    
    # Join and apply character limit truncation
    content_text = "\n".join(markdown_lines)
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
            "products": [p.__dict__ for p in paginated_results]
        },
        meta={
            "query": query,
            "filters_applied": any([category, min_price, max_price, in_stock_only]),
            "pagination": {
                "total": total_count,
                "returned": len(paginated_results),
                "offset": offset,
                "has_more": has_more
            }
        }
    )


@mcp.tool(tags={"inventory", "write"}, annotations={"destructiveHint": False})
async def update_inventory(
    product_id: Annotated[str, "ID of the product to update"],
    in_stock: Annotated[bool, "Whether the product is in stock"],
    ctx: Context
) -> ToolResult:
    """Update product inventory status."""
    await ctx.info(f"Updating inventory for product {product_id}: in_stock={in_stock}")
    
    for product in sample_products:
        if product["id"] == product_id:
            product["in_stock"] = in_stock
            return ToolResult(
                content=[TextContent(type="text", text=f"Inventory updated for product {product_id}: {'In Stock' if in_stock else 'Out of Stock'}")],
                structured_content={"product_id": product_id, "in_stock": in_stock, "updated": True},
                meta={"timestamp": int(time.time())}
            )
    
    raise ToolError(f"Product with ID '{product_id}' not found")


@mcp.tool(tags={"utility", "context"})
async def get_context_info(ctx: Context) -> ToolResult:
    """Get information about the current request context."""
    last_product = ctx.get_state("last_accessed_product", "None")
    
    return ToolResult(
        content=[TextContent(
            type="text", 
            text=f"Context Info:\n- Request ID: {ctx.request_id}\n- Last Product: {last_product}"
        )],
        structured_content={
            "request_id": ctx.request_id,
            "last_accessed_product": last_product
        }
    )


@mcp.resource(uri="products://all", tags={"products", "read-only"})
async def get_all_products() -> ResourceResult:
    """Get all products as a resource."""
    products_data = [Product(**p).__dict__ for p in sample_products]
    
    return ResourceResult(
        contents=[
            ResourceContent(content=json.dumps(products_data, indent=2), mime_type="application/json"),
            ResourceContent(content=f"# All Products\n\nTotal: {len(products_data)}", mime_type="text/markdown")
        ],
        meta={"total": len(products_data), "generated_at": int(time.time())}
    )


@mcp.resource("products://{product_id}/details")
async def get_product_resource(product_id: str) -> Product:
    """Get product details as a resource with structured output."""
    for product in sample_products:
        if product["id"] == product_id:
            return Product(**product)
    raise ResourceError(f"Product with ID '{product_id}' not found")


@mcp.prompt(tags={"products", "analysis"})
async def analyze_products_prompt(
    products: List[Dict[str, Any]],
    analysis_type: str = "summary"
) -> PromptResult:
    """Generate a prompt for product analysis."""
    products_json = json.dumps(products, indent=2)
    
    user_message = f"Please analyze these products:\n\n{products_json}\n\n"
    
    if analysis_type == "summary":
        user_message += "Provide a summary including:\n1. Total number of products\n2. Price range\n3. Category breakdown\n4. Stock status summary"
    elif analysis_type == "pricing":
        user_message += "Focus on pricing analysis:\n1. Average price\n2. Most expensive product\n3. Cheapest product\n4. Price distribution by category"
    elif analysis_type == "inventory":
        user_message += "Focus on inventory analysis:\n1. In-stock vs out-of-stock count\n2. Recommendations for restocking\n3. Category-wise stock status"
    
    return PromptResult(
        messages=[
            Message(user_message, role="user"),
            Message("I'll analyze these products thoroughly.", role="assistant")
        ],
        description=f"Product {analysis_type} analysis prompt",
        meta={"product_count": len(products), "analysis_type": analysis_type}
    )


if __name__ == "__main__":
    print("=" * 70)
    print("🚀 Advanced FastMCP Server")
    print("=" * 70)
    print("Features:")
    print("  - Error Handling Middleware")
    print("  - Rate Limiting (5 req/sec)")
    print("  - Timing Middleware")
    print("  - Logging Middleware")
    print("  - Response Caching (30s for product tools)")
    print("  - Custom Health Check Routes")
    print("  - Lifespan Management")
    print("  - Context State Management")
    print()
    print("HTTP Endpoints (when running with --transport http):")
    print("  - /health - Health check")
    print("  - /status - Server status")
    print()
    print("Run modes:")
    print("  - STDIO (default): python advanced_mcp.py")
    print("  - HTTP: python advanced_mcp.py --transport http --port 8000")
    print("=" * 70)
    print()
    
    mcp.run()
