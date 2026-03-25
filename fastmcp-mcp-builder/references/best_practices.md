# FastMCP 官方最佳实践指南

本文档基于 FastMCP 官方文档整理，涵盖所有核心最佳实践和高级配置指南。

## 目录

1. [服务器配置最佳实践](#服务器配置最佳实践)
2. [工具开发最佳实践](#工具开发最佳实践)
3. [资源开发最佳实践](#资源开发最佳实践)
4. [提示开发最佳实践](#提示开发最佳实践)
5. [中间件使用指南](#中间件使用指南)
6. [安全最佳实践](#安全最佳实践)
7. [性能优化指南](#性能优化指南)
8. [部署最佳实践](#部署最佳实践)

---

## 服务器配置最佳实践

### 基础配置

```python
from fastmcp import FastMCP

mcp = FastMCP(
    name="MyProductionServer",
    instructions="""
        Clear instructions for clients on how to use this server.
        Explain what tools are available and when to use them.
    """,
    version="1.0.0",
    website_url="https://example.com/my-server",
    strict_input_validation=False,
    mask_error_details=True,
    on_duplicate="error"
)
```

### 配置参数详解

| 参数 | 推荐值 | 说明 |
|------|--------|------|
| `name` | 必填 | 服务器名称，显示在客户端中 |
| `instructions` | 推荐 | 清晰的使用说明，帮助客户端理解服务器功能 |
| `version` | 推荐 | 语义化版本号 |
| `website_url` | 可选 | 服务器相关网站链接 |
| `strict_input_validation` | `False` (默认) | 默认灵活模式更好兼容 LLM 客户端 |
| `mask_error_details` | 生产环境 `True` | 隐藏敏感错误信息 |
| `on_duplicate` | `"error"` | 开发时防止重复注册 |

---

## 工具开发最佳实践

### 基础工具结构

```python
from typing import Annotated
from pydantic import Field
from fastmcp import FastMCP, Context
from fastmcp.tools.tool import ToolResult
from fastmcp.exceptions import ToolError
from mcp.types import TextContent

mcp = FastMCP("ToolBestPractices")

@mcp.tool(
    tags={"category", "read-only"},
    annotations={
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True
    },
    timeout=30.0
)
async def my_tool(
    required_param: Annotated[str, Field(description="Required parameter description", min_length=1)],
    optional_param: Annotated[int, Field(description="Optional parameter", ge=1, le=100)] = 10,
    ctx: Context = None
) -> ToolResult:
    """Clear, concise description of what the tool does.
    
    Explain the purpose, expected inputs, and typical outputs.
    """
    if ctx:
        await ctx.info(f"Executing my_tool with: {required_param}")
    
    try:
        result = process_data(required_param, optional_param)
        
        return ToolResult(
            content=[TextContent(type="text", text=f"Result: {result}")],
            structured_content={"result": result, "success": True},
            meta={"execution_time_ms": 123}
        )
    except Exception as e:
        raise ToolError(f"Failed to process: {str(e)}")
```

### 参数描述方式

#### 简单字符串描述 (推荐用于简单情况)

```python
from typing import Annotated

@mcp.tool
def process_image(
    image_url: Annotated[str, "URL of the image to process"],
    resize: Annotated[bool, "Whether to resize the image"] = False
) -> dict:
    pass
```

#### 高级 Field 元数据 (推荐用于验证约束)

```python
from typing import Annotated
from pydantic import Field

@mcp.tool
def process_image(
    image_url: Annotated[str, Field(description="URL of the image to process")],
    width: Annotated[int, Field(description="Target width", ge=1, le=2000)] = 800
) -> dict:
    pass
```

### 结构化输出 (ToolResult)

```python
from fastmcp.tools.tool import ToolResult
from mcp.types import TextContent, ImageContent

@mcp.tool
def advanced_tool() -> ToolResult:
    """Tool with full control over output."""
    return ToolResult(
        content=[
            TextContent(type="text", text="Human-readable summary"),
            ImageContent(type="image", data="base64...", mimeType="image/png")
        ],
        structured_content={"data": "value", "count": 42},
        meta={"execution_time_ms": 145}
    )
```

### 错误处理

```python
from fastmcp.exceptions import ToolError

@mcp.tool
def divide(a: float, b: float) -> float:
    """Divide a by b with proper error handling."""
    if b == 0:
        raise ToolError("Division by zero is not allowed.")
    return a / b
```

---

## 资源开发最佳实践

### 基础资源结构

```python
from fastmcp import FastMCP
from fastmcp.resources import ResourceResult, ResourceContent
from fastmcp.exceptions import ResourceError

mcp = FastMCP("ResourceBestPractices")

@mcp.resource(
    uri="data://app_settings",
    tags={"config", "read-only"},
    annotations={"readOnlyHint": True, "idempotentHint": True}
)
def get_app_settings() -> ResourceResult:
    """Returns application configuration with multiple formats."""
    config_data = {"version": "1.0.0", "theme": "dark"}
    
    return ResourceResult(
        contents=[
            ResourceContent(content=json.dumps(config_data, indent=2), mime_type="application/json"),
            ResourceContent(content="# App Config", mime_type="text/markdown")
        ],
        meta={"generated_at": int(time.time())}
    )
```

### 资源模板 (带路径参数)

```python
@mcp.resource("user://{user_id}/profile")
def get_user_profile(user_id: str) -> User:
    """Retrieves a user's profile by ID."""
    user = find_user(user_id)
    if not user:
        raise ResourceError(f"User {user_id} not found")
    return user
```

### 带查询参数的资源

```python
@mcp.resource("data://{id}{?format,limit}")
def get_data_with_query_params(
    id: str,
    format: str = "json",
    limit: int = 10
) -> dict:
    """Retrieves data with query parameters support."""
    return {"id": id, "format": format, "limit": limit}
```

---

## 提示开发最佳实践

### 基础提示结构

```python
from fastmcp import FastMCP
from fastmcp.prompts import Message, PromptResult
from typing import List

mcp = FastMCP("PromptBestPractices")

@mcp.prompt(
    tags={"analysis", "data"},
    name="analyze_data"
)
def analyze_data_prompt(
    data_points: List[float],
    context: str = ""
) -> PromptResult:
    """Generates a prompt for analyzing numerical data."""
    formatted_data = ", ".join(str(point) for point in data_points)
    user_message = f"Please analyze: {formatted_data}"
    
    if context:
        user_message += f"\n\nContext: {context}"
    
    return PromptResult(
        messages=[
            Message(user_message, role="user"),
            Message("I'll analyze this carefully.", role="assistant")
        ],
        description="Data analysis prompt",
        meta={"data_point_count": len(data_points)}
    )
```

---

## 中间件使用指南

### 中间件执行顺序

```python
from fastmcp import FastMCP
from fastmcp.server.middleware import (
    ErrorHandlingMiddleware,
    RateLimitingMiddleware,
    TimingMiddleware,
    LoggingMiddleware,
    ResponseCachingMiddleware
)
from fastmcp.server.middleware.caching import CallToolSettings, ListToolsSettings

mcp = FastMCP("MiddlewareDemo")

# 推荐顺序：错误处理 → 速率限制 → 计时 → 日志 → 缓存
mcp.add_middleware(ErrorHandlingMiddleware(include_traceback=True))
mcp.add_middleware(RateLimitingMiddleware(max_requests_per_second=5.0, burst_capacity=10))
mcp.add_middleware(TimingMiddleware())
mcp.add_middleware(LoggingMiddleware(include_payloads=False, max_payload_length=500))
mcp.add_middleware(ResponseCachingMiddleware(
    list_tools_settings=ListToolsSettings(ttl=60),
    call_tool_settings=CallToolSettings(ttl=30, included_tools=["expensive_tool"])
))
```

### 各中间件说明

| 中间件 | 用途 | 配置建议 |
|--------|------|----------|
| `ErrorHandlingMiddleware` | 集中错误处理 | 生产环境 `include_traceback=False` |
| `RateLimitingMiddleware` | 速率限制 | 根据实际负载调整 |
| `TimingMiddleware` | 执行时间追踪 | 开发和生产都推荐使用 |
| `LoggingMiddleware` | 请求日志 | 生产环境 `include_payloads=False` |
| `ResponseCachingMiddleware` | 响应缓存 | 对只读操作启用 |

---

## 安全最佳实践

### 生产环境配置

```python
mcp = FastMCP(
    name="SecureServer",
    mask_error_details=True,
    strict_input_validation=False,
    on_duplicate="error"
)
```

### 错误信息掩码

```python
from fastmcp.exceptions import ToolError

@mcp.tool
def sensitive_operation() -> str:
    """Tool with controlled error messages."""
    try:
        result = do_sensitive_work()
        return result
    except Exception as e:
        raise ToolError("Operation failed. Please try again later.")
```

### 使用 ToolError 进行显式错误控制

```python
from fastmcp.exceptions import ToolError, ResourceError

@mcp.tool
def delete_user(user_id: str) -> str:
    """Delete a user with explicit error messages."""
    if user_id == "admin":
        raise ToolError("Cannot delete admin user")
    if not user_exists(user_id):
        raise ResourceError(f"User {user_id} not found")
    return f"User {user_id} deleted"
```

---

## 性能优化指南

### 使用缓存

```python
from fastmcp.server.middleware import ResponseCachingMiddleware
from fastmcp.server.middleware.caching import CallToolSettings

mcp.add_middleware(ResponseCachingMiddleware(
    call_tool_settings=CallToolSettings(
        ttl=30,
        included_tools=["get_product", "search_products"]
    )
))
```

### 超时设置

```python
@mcp.tool(timeout=30.0)
def long_running_operation() -> str:
    """Tool with timeout."""
    return do_work()
```

### 异步工具

```python
@mcp.tool
async def fetch_data(url: str) -> dict:
    """Async tool for I/O bound operations."""
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as response:
            return await response.json()
```

---

## 部署最佳实践

### 使用 fastmcp.json 配置文件

**生产环境配置 (fastmcp.json):**
```json
{
  "$schema": "https://gofastmcp.com/public/schemas/fastmcp.json/v1.json",
  "source": {
    "path": "server.py",
    "entrypoint": "mcp"
  },
  "environment": {
    "python": ">=3.10",
    "requirements": "requirements/production.txt"
  },
  "deployment": {
    "transport": "stdio",
    "log_level": "INFO"
  }
}
```

**开发环境配置 (fastmcp-dev.json):**
```json
{
  "$schema": "https://gofastmcp.com/public/schemas/fastmcp.json/v1.json",
  "source": {
    "path": "server.py",
    "entrypoint": "mcp"
  },
  "environment": {
    "python": ">=3.10",
    "dependencies": ["fastmcp>=2.0", "pytest"],
    "editable": ["."]
  },
  "deployment": {
    "transport": "http",
    "host": "127.0.0.1",
    "port": 8000,
    "log_level": "DEBUG",
    "env": {
      "DEBUG": "true"
    }
  }
}
```

### 使用 FastMCP CLI 运行

```bash
# 自动检测 fastmcp.json
fastmcp run

# 指定配置文件
fastmcp run fastmcp-dev.json

# 跳过环境设置
fastmcp run --skip-env

# 开发模式
fastmcp dev
```

### 自定义路由 (健康检查)

```python
from fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import PlainTextResponse, JSONResponse

mcp = FastMCP("HealthCheckServer")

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
```

---

## 快速检查清单

在部署到生产环境前，请确认：

- [ ] 服务器配置了 `mask_error_details=True`
- [ ] 使用了 `fastmcp.json` 配置文件
- [ ] 添加了错误处理中间件
- [ ] 添加了速率限制中间件
- [ ] 添加了日志中间件
- [ ] 敏感工具使用 `ToolError` 进行错误控制
- [ ] 长时间运行的工具设置了 `timeout`
- [ ] 只读工具标记了 `readOnlyHint=True`
- [ ] 所有组件都有清晰的描述和文档
- [ ] 健康检查端点已配置

---

## 更多资源

- [官方文档](https://gofastmcp.com)
- [FastMCP GitHub](https://github.com/PrefectHQ/fastmcp)
- [MCP 协议规范](https://modelcontextprotocol.io)
