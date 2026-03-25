"""
依赖注入示例 - 展示如何在 FastMCP 服务器中使用依赖注入模式

这个示例演示了三种依赖注入方式:
1. 使用 lifespan 钩子注入数据库连接
2. 使用上下文对象共享服务实例
3. 使用闭包注入配置和客户端
"""

import asyncio
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from enum import Enum

import httpx
from fastmcp import FastMCP, Context
from fastmcp.exceptions import ToolError, ResourceError
from fastmcp.utilities.types import ToolResult
from fastmcp.server.http import TextContent


# ============================================================================
# 数据模型和服务类
# ============================================================================

@dataclass
class DatabaseConnection:
    """模拟数据库连接"""
    connection_id: str
    is_connected: bool = True
    
    async def query(self, sql: str, params: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """执行数据库查询"""
        if not self.is_connected:
            raise RuntimeError("Database connection is closed")
        
        # 模拟数据库查询延迟
        await asyncio.sleep(0.01)
        
        # 模拟返回数据
        return [
            {"id": 1, "name": "Alice", "email": "alice@example.com"},
            {"id": 2, "name": "Bob", "email": "bob@example.com"},
            {"id": 3, "name": "Charlie", "email": "charlie@example.com"}
        ]
    
    async def close(self):
        """关闭数据库连接"""
        self.is_connected = False
        print(f"Database connection {self.connection_id} closed")


@dataclass
class CacheService:
    """缓存服务 - 使用内存缓存"""
    _cache: Dict[str, Any] = field(default_factory=dict)
    _hit_count: int = 0
    _miss_count: int = 0
    
    async def get(self, key: str) -> Optional[Any]:
        """从缓存获取数据"""
        if key in self._cache:
            self._hit_count += 1
            return self._cache[key]
        self._miss_count += 1
        return None
    
    async def set(self, key: str, value: Any, ttl: int = 300) -> None:
        """设置缓存数据"""
        self._cache[key] = value
    
    async def delete(self, key: str) -> bool:
        """删除缓存数据"""
        if key in self._cache:
            del self._cache[key]
            return True
        return False
    
    def get_stats(self) -> Dict[str, int]:
        """获取缓存统计"""
        return {
            "size": len(self._cache),
            "hits": self._hit_count,
            "misses": self._miss_count,
            "hit_rate": self._hit_count / (self._hit_count + self._miss_count) 
                       if (self._hit_count + self._miss_count) > 0 else 0
        }


class ResponseFormat(Enum):
    """响应格式枚举"""
    JSON = "json"
    MARKDOWN = "markdown"


# ============================================================================
# 应用状态管理
# ============================================================================

@dataclass
class AppState:
    """应用全局状态"""
    db_connection: Optional[DatabaseConnection] = None
    cache_service: Optional[CacheService] = None
    api_client: Optional[httpx.AsyncClient] = None
    config: Dict[str, Any] = field(default_factory=dict)
    
    def initialize(self, config: Dict[str, Any]):
        """初始化应用状态"""
        self.config = config
        self.cache_service = CacheService()
        print(f"AppState initialized with config: {config}")
    
    async def cleanup(self):
        """清理应用状态"""
        if self.db_connection:
            await self.db_connection.close()
        if self.api_client:
            await self.api_client.aclose()
        print("AppState cleaned up")


# ============================================================================
# 创建 FastMCP 服务器
# ============================================================================

# 定义中间件函数
async def timing_middleware(call_next, ctx):
    """记录工具执行时间的中间件"""
    import time
    start_time = time.time()
    try:
        result = await call_next()
        duration = time.time() - start_time
        ctx.info(f"Tool execution time: {duration:.3f}s")
        return result
    except Exception as e:
        duration = time.time() - start_time
        ctx.error(f"Tool failed after {duration:.3f}s: {str(e)}")
        raise


@asynccontextmanager
async def lifespan(server: FastMCP):
    """
    Lifespan 钩子 - 用于初始化和清理资源
    
    这是主要的依赖注入机制，在服务器启动时创建资源，
    在服务器关闭时清理资源。
    """
    # 初始化阶段
    state = AppState()
    
    # 从环境变量或配置文件加载配置
    config = {
        "database_url": "postgresql://localhost:5432/mydb",
        "cache_enabled": True,
        "api_timeout": 30.0,
        "max_connections": 10
    }
    
    state.initialize(config)
    
    # 创建数据库连接 (模拟)
    state.db_connection = DatabaseConnection(connection_id="main-db")
    print(f"Database connected: {state.db_connection.connection_id}")
    
    # 创建 HTTP 客户端
    state.api_client = httpx.AsyncClient(timeout=config["api_timeout"])
    
    # 将状态存储到服务器状态中
    server.state.app_state = state
    
    print("Server starting up...")
    yield
    
    # 清理阶段
    print("Server shutting down...")
    await state.cleanup()


# 创建 MCP 服务器实例
mcp = FastMCP(
    name="dependency_injection_example",
    instructions="""
    依赖注入示例服务器
    
    这个服务器展示了如何在 FastMCP 中使用依赖注入模式:
    1. 通过 lifespan 钩子注入数据库连接和缓存服务
    2. 通过 Context 对象访问共享状态
    3. 使用闭包注入配置参数
    
    所有工具都使用注入的依赖而不是硬编码实例。
    """,
    version="1.0.0",
    website_url="https://example.com/di-example",
    lifespan=lifespan,
    strict_input_validation=True,
    mask_error_details=True,
    on_duplicate="error"
)

# 添加中间件
mcp.add_middleware(timing_middleware, name="timing")


# ============================================================================
# 工具实现 - 使用依赖注入
# ============================================================================

@mcp.tool(
    tags={"users", "database", "read-only"},
    annotations={"readOnlyHint": True}
)
async def get_users(
    response_format: ResponseFormat = ResponseFormat.MARKDOWN,
    limit: int = 10,
    offset: int = 0,
    ctx: Context = None
) -> ToolResult:
    """
    获取用户列表 - 使用注入的数据库连接
    
    Args:
        response_format: 响应格式 (JSON 或 Markdown)
        limit: 最大结果数
        offset: 偏移量
        ctx: 上下文对象
        
    Returns:
        用户列表
    """
    # 从服务器状态获取注入的依赖
    app_state = mcp.state.app_state
    
    try:
        ctx.info(f"Fetching users with limit={limit}, offset={offset}")
        
        # 尝试从缓存获取
        cache_key = f"users:{limit}:{offset}"
        cached_result = await app_state.cache_service.get(cache_key)
        
        if cached_result:
            ctx.info("Cache hit!")
            return ToolResult(
                content=[TextContent(type="text", text=str(cached_result))],
                structured_content=cached_result,
                meta={"source": "cache"}
            )
        
        # 缓存未命中，查询数据库
        ctx.info("Cache miss, querying database...")
        
        # 使用注入的数据库连接
        results = await app_state.db_connection.query(
            "SELECT * FROM users LIMIT %s OFFSET %s",
            {"limit": limit, "offset": offset}
        )
        
        # 存入缓存
        await app_state.cache_service.set(cache_key, results, ttl=60)
        
        # 格式化响应
        if response_format == ResponseFormat.JSON:
            content_text = f"Found {len(results)} users"
        else:
            content_lines = [f"# Users ({len(results)} results)", ""]
            for user in results:
                content_lines.append(f"- **{user['name']}** ({user['email']})")
            content_text = "\n".join(content_lines)
        
        return ToolResult(
            content=[TextContent(type="text", text=content_text)],
            structured_content={"users": results, "count": len(results)},
            meta={
                "source": "database",
                "cache_stats": app_state.cache_service.get_stats()
            }
        )
        
    except Exception as e:
        ctx.error(f"Failed to get users: {str(e)}")
        raise ToolError(f"获取用户失败：{str(e)}")


@mcp.tool(tags={"cache", "admin"})
async def get_cache_stats(ctx: Context = None) -> ToolResult:
    """
    获取缓存统计信息 - 使用注入的缓存服务
    
    Returns:
        缓存统计数据
    """
    app_state = mcp.state.app_state
    
    try:
        stats = app_state.cache_service.get_stats()
        
        content_text = (
            f"# Cache Statistics\n\n"
            f"- **Size**: {stats['size']} items\n"
            f"- **Hits**: {stats['hits']}\n"
            f"- **Misses**: {stats['misses']}\n"
            f"- **Hit Rate**: {stats['hit_rate']:.2%}"
        )
        
        return ToolResult(
            content=[TextContent(type="text", text=content_text)],
            structured_content=stats,
            meta={"timestamp": asyncio.get_event_loop().time()}
        )
        
    except Exception as e:
        ctx.error(f"Failed to get cache stats: {str(e)}")
        raise ToolError(f"获取缓存统计失败：{str(e)}")


@mcp.tool(tags={"cache", "admin"})
async def clear_cache(
    pattern: str = "*",
    ctx: Context = None
) -> ToolResult:
    """
    清除缓存 - 使用注入的缓存服务
    
    Args:
        pattern: 清除模式 (支持通配符)
        ctx: 上下文对象
        
    Returns:
        清除结果
    """
    app_state = mcp.state.app_state
    
    try:
        if pattern == "*":
            # 清除所有缓存
            cleared_count = len(app_state.cache_service._cache)
            app_state.cache_service._cache.clear()
        else:
            # 按模式清除 (简化实现)
            cleared_count = 0
            keys_to_delete = [k for k in app_state.cache_service._cache.keys() 
                            if pattern in k]
            for key in keys_to_delete:
                await app_state.cache_service.delete(key)
                cleared_count += 1
        
        content_text = f"Cleared {cleared_count} cache entries with pattern '{pattern}'"
        
        return ToolResult(
            content=[TextContent(type="text", text=content_text)],
            structured_content={"cleared_count": cleared_count, "pattern": pattern},
            meta={"operation": "clear_cache"}
        )
        
    except Exception as e:
        ctx.error(f"Failed to clear cache: {str(e)}")
        raise ToolError(f"清除缓存失败：{str(e)}")


@mcp.tool(
    tags={"http", "external", "read-only"},
    annotations={"readOnlyHint": True}
)
async def fetch_external_data(
    url: str,
    method: str = "GET",
    timeout: float = 10.0,
    ctx: Context = None
) -> ToolResult:
    """
    获取外部数据 - 使用注入的 HTTP 客户端
    
    Args:
        url: 要请求的 URL
        method: HTTP 方法
        timeout: 请求超时时间
        ctx: 上下文对象
        
    Returns:
        外部数据响应
    """
    app_state = mcp.state.app_state
    
    try:
        ctx.info(f"Fetching {method} {url} with timeout={timeout}s")
        
        # 使用注入的 HTTP 客户端
        response = await app_state.api_client.request(method, url, timeout=timeout)
        response.raise_for_status()
        
        data = response.json()
        
        content_text = f"Successfully fetched data from {url}\n\n"
        content_text += f"Status: {response.status_code}\n"
        content_text += f"Data preview: {str(data)[:200]}..."
        
        return ToolResult(
            content=[TextContent(type="text", text=content_text)],
            structured_content={
                "status_code": response.status_code,
                "data": data,
                "url": url
            },
            meta={"source": "external_api"}
        )
        
    except httpx.HTTPStatusError as e:
        ctx.error(f"HTTP error: {str(e)}")
        if e.response.status_code == 404:
            raise ToolError(f"资源不存在：{url}")
        elif e.response.status_code == 429:
            raise ToolError("请求频率超限，请稍后重试")
        else:
            raise ToolError(f"HTTP 错误：{e.response.status_code}")
            
    except httpx.TimeoutException as e:
        ctx.error(f"Request timeout: {str(e)}")
        raise ToolError(f"请求超时：{timeout}秒")
        
    except Exception as e:
        ctx.error(f"Failed to fetch external data: {str(e)}")
        raise ToolError(f"获取外部数据失败：{str(e)}")


# ============================================================================
# 资源实现 - 使用依赖注入
# ============================================================================

@mcp.resource("di://health")
async def get_health_status() -> str:
    """
    健康检查端点 - 检查所有依赖的状态
    
    Returns:
        健康状态报告
    """
    app_state = mcp.state.app_state
    
    health_report = {
        "status": "healthy",
        "components": {}
    }
    
    # 检查数据库连接
    if app_state.db_connection and app_state.db_connection.is_connected:
        health_report["components"]["database"] = "connected"
    else:
        health_report["components"]["database"] = "disconnected"
        health_report["status"] = "degraded"
    
    # 检查缓存服务
    if app_state.cache_service:
        stats = app_state.cache_service.get_stats()
        health_report["components"]["cache"] = {
            "status": "operational",
            "size": stats["size"],
            "hit_rate": f"{stats['hit_rate']:.2%}"
        }
    else:
        health_report["components"]["cache"] = "not_initialized"
    
    # 检查 HTTP 客户端
    if app_state.api_client:
        health_report["components"]["http_client"] = "initialized"
    else:
        health_report["components"]["http_client"] = "not_initialized"
    
    import json
    return json.dumps(health_report, indent=2)


@mcp.resource("di://config")
def get_config() -> str:
    """
    获取当前配置
    
    Returns:
        配置信息
    """
    app_state = mcp.state.app_state
    import json
    return json.dumps(app_state.config, indent=2)


# ============================================================================
# 主入口
# ============================================================================

if __name__ == "__main__":
    # 运行服务器
    mcp.run()
