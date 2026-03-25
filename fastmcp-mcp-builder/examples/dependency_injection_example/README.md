# 依赖注入示例

这个示例展示了如何在 FastMCP 服务器中使用**依赖注入 (Dependency Injection)**模式，实现可测试、可维护的 MCP 服务。

## 📦 安装

```bash
pip install -r requirements.txt
```

## 🚀 运行

```bash
python dependency_injection_example.py
```

## 🎯 核心概念

### 什么是依赖注入？

依赖注入是一种设计模式，通过将依赖项从外部传入而不是在内部创建，来实现:
- ✅ **解耦**: 组件之间低耦合
- ✅ **可测试性**: 轻松替换为模拟对象
- ✅ **可配置性**: 运行时切换不同实现
- ✅ **生命周期管理**: 统一管理和清理资源

### 三种注入方式

#### 1. Lifespan 钩子注入 (主要方式)

```python
@asynccontextmanager
async def lifespan(server: FastMCP):
    # 初始化阶段
    state = AppState()
    state.db_connection = DatabaseConnection(connection_id="main-db")
    state.api_client = httpx.AsyncClient(timeout=30.0)
    
    # 存储到服务器状态
    server.state.app_state = state
    
    yield
    
    # 清理阶段
    await state.cleanup()

mcp = FastMCP(
    name="di_example",
    lifespan=lifespan  # 注册 lifespan 钩子
)
```

**优点**:
- 服务器启动时自动初始化
- 服务器关闭时自动清理
- 所有工具共享同一套依赖

#### 2. 上下文对象访问

```python
@mcp.tool()
async def get_users(ctx: Context = None) -> ToolResult:
    # 从服务器状态获取注入的依赖
    app_state = mcp.state.app_state
    
    # 使用数据库连接
    results = await app_state.db_connection.query("SELECT * FROM users")
    
    return ToolResult(...)
```

**优点**:
- 按需访问依赖
- 支持日志记录和状态管理
- 类型安全的访问方式

#### 3. 闭包注入配置

```python
def create_tool_with_config(config: Dict[str, Any]):
    @mcp.tool()
    async def configured_tool():
        # 使用闭包中的配置
        api_key = config["api_key"]
        timeout = config["timeout"]
        # ...
    return configured_tool
```

**优点**:
- 灵活的配置传递
- 可以创建多个变体
- 适合工厂模式

## 🛠️ 工具说明

### `get_users` - 获取用户列表

使用注入的数据库连接和缓存服务。

#### 场景 1: 基本查询 (带缓存)
```python
# 第一次调用 - 缓存未命中
get_users(limit=10, offset=0)
# → 查询数据库，结果存入缓存

# 第二次调用 - 缓存命中
get_users(limit=10, offset=0)
# → 直接返回缓存结果 (更快)
```

#### 场景 2: 分页查询
```python
# 第一页
get_users(limit=5, offset=0)

# 第二页
get_users(limit=5, offset=5)

# 每次调用都有独立的缓存键
```

#### 场景 3: JSON 格式输出
```python
# 获取机器可读格式
get_users(response_format="json")

# 返回结构化数据便于程序处理
```

### `get_cache_stats` - 获取缓存统计

#### 场景 1: 监控缓存性能
```python
# 检查缓存命中率
get_cache_stats()

# 返回:
{
  "size": 10,
  "hits": 45,
  "misses": 5,
  "hit_rate": 0.90  # 90% 命中率
}
```

#### 场景 2: 调试缓存问题
```python
# 缓存命中率低？
# hits=10, misses=90 → hit_rate=10%
# 可能需要调整缓存策略或 TTL
```

#### 场景 3: 性能优化验证
```python
# 优化前：hit_rate = 0.30
# 优化后：hit_rate = 0.85
# 验证缓存改进效果
```

### `clear_cache` - 清除缓存

#### 场景 1: 清除所有缓存
```python
# 清空整个缓存
clear_cache(pattern="*")

# 返回：Cleared X cache entries
```

#### 场景 2: 按模式清除
```python
# 只清除用户相关缓存
clear_cache(pattern="users:")

# 保留其他数据的缓存
```

#### 场景 3: 数据更新后刷新
```python
# 更新用户数据后
update_user(id=1, name="New Name")

# 清除相关缓存避免脏读
clear_cache(pattern="users:1")
```

### `fetch_external_data` - 获取外部数据

#### 场景 1: GET 请求
```python
# 获取外部 API 数据
fetch_external_data(url="https://api.example.com/posts")

# 使用注入的 HTTP 客户端
# 自动处理连接池和超时
```

#### 场景 2: POST 请求
```python
# 提交数据到外部 API
fetch_external_data(
    url="https://api.example.com/posts",
    method="POST"
)
```

#### 场景 3: 自定义超时
```python
# 长耗时操作需要更长超时
fetch_external_data(
    url="https://api.example.com/large-export",
    timeout=60.0  # 60 秒超时
)
```

## 🔍 资源说明

### `di://health` - 健康检查

检查所有依赖组件的状态:

```text
di://health
```

返回:
```json
{
  "status": "healthy",
  "components": {
    "database": "connected",
    "cache": {
      "status": "operational",
      "size": 5,
      "hit_rate": "85.00%"
    },
    "http_client": "initialized"
  }
}
```

### `di://config` - 查看配置

```text
di://config
```

## 📊 依赖关系图

```
┌─────────────────┐
│   FastMCP Server │
│                  │
│  ┌────────────┐  │
│  │ AppState   │  │
│  │            │  │
│  │ - db_conn  │──┼──> DatabaseConnection
│  │ - cache    │──┼──> CacheService
│  │ - client   │──┼──> httpx.AsyncClient
│  │ - config   │  │
│  └────────────┘  │
└─────────────────┘
         ↑
         │ 通过 mcp.state.app_state 访问
         │
┌─────────────────┐
│     Tools       │
│                 │
│ - get_users     │
│ - get_cache_stats│
│ - clear_cache   │
│ - fetch_external│
└─────────────────┘
```

## 🎓 最佳实践

### 1. 使用 lifespan 管理资源

```python
✅ 正确:
@asynccontextmanager
async def lifespan(server: FastMCP):
    resource = create_resource()
    server.state.resource = resource
    yield
    await resource.cleanup()

❌ 错误:
# 在工具内部创建和销毁资源
@mcp.tool()
async def bad_tool():
    resource = create_resource()  # 每次都创建新实例
    result = use(resource)
    await resource.cleanup()  # 无法复用
```

### 2. 集中管理依赖

```python
✅ 正确:
class AppState:
    def __init__(self):
        self.db = Database()
        self.cache = Cache()
        self.client = HttpClient()

server.state.app_state = AppState()

❌ 错误:
# 分散在各个工具中
@mcp.tool()
async def tool1():
    db = Database()  # 硬编码

@mcp.tool()
async def tool2():
    db = Database()  # 重复创建
```

### 3. 使用上下文记录日志

```python
✅ 正确:
@mcp.tool()
async def good_tool(ctx: Context = None):
    ctx.info("Starting operation...")
    try:
        result = await do_work()
        ctx.info(f"Completed: {result}")
        return result
    except Exception as e:
        ctx.error(f"Failed: {e}")
        raise

❌ 错误:
@mcp.tool()
async def bad_tool():
    print("Starting...")  # 不使用上下文
    # 无法追踪工具执行
```

### 4. 优雅处理依赖缺失

```python
✅ 正确:
@mcp.tool()
async def safe_tool(ctx: Context = None):
    app_state = getattr(mcp.state, 'app_state', None)
    
    if not app_state or not app_state.db_connection:
        raise ToolError("数据库未初始化")
    
    return await app_state.db_connection.query(...)

❌ 错误:
@mcp.tool()
async def unsafe_tool():
    # 可能抛出 AttributeError
    return await mcp.state.app_state.db_connection.query(...)
```

## 🧪 测试建议

依赖注入让测试更简单:

```python
import pytest
from unittest.mock import AsyncMock, MagicMock

async def test_get_users():
    # 创建模拟依赖
    mock_db = AsyncMock()
    mock_db.query.return_value = [{"id": 1, "name": "Test"}]
    
    mock_cache = AsyncMock()
    mock_cache.get.return_value = None  # 缓存未命中
    
    # 注入模拟对象
    test_state = AppState()
    test_state.db_connection = mock_db
    test_state.cache_service = mock_cache
    
    # 调用工具
    from dependency_injection_example import get_users
    result = await get_users(limit=1)
    
    # 验证
    assert result.structured_content["users"][0]["name"] == "Test"
    mock_db.query.assert_called_once()
```

## 🔗 参考资源

- [FastMCP Lifespan Hooks](https://gofastmcp.com/docs/server/lifespan)
- [Dependency Injection Pattern](https://en.wikipedia.org/wiki/Dependency_injection)
- [Context Management in Python](https://docs.python.org/3/library/contextlib.html)

## 📝 适用场景

| 场景 | 推荐注入方式 | 理由 |
|------|------------|------|
| 数据库连接 | Lifespan | 需要持久化连接 |
| HTTP 客户端 | Lifespan | 连接池复用 |
| 缓存服务 | Lifespan | 全局共享状态 |
| API Key/配置 | 闭包 | 灵活配置 |
| 日志记录器 | Context | 每个请求独立 |

## ⚠️ 注意事项

1. **线程安全**: 如果支持并发请求，确保依赖是线程安全的
2. **连接池**: 数据库和 HTTP 客户端应使用连接池
3. **超时设置**: 为所有外部依赖设置合理的超时
4. **错误恢复**: 实现重试机制和降级策略
5. **资源限制**: 监控内存使用，避免缓存无限增长
