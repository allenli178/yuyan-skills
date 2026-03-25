# 同步工具线程池说明

## 概述

FastMCP 支持同步和异步两种工具定义方式。理解它们的执行模型对于构建高性能 MCP 服务器至关重要。

## 同步 vs 异步工具

### 同步工具

```python
@mcp.tool()
def add(a: int, b: int) -> int:
    """同步工具 - 在事件循环中直接执行"""
    return a + b
```

**特点**:
- ✅ 简单直观，适合 CPU 密集型操作
- ✅ 无需 async/await 语法
- ⚠️ 阻塞事件循环（对于长时间运行的操作）

### 异步工具

```python
@mcp.tool()
async def fetch_data(url: str) -> str:
    """异步工具 - 非阻塞 I/O 操作"""
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        return response.text
```

**特点**:
- ✅ 非阻塞，适合 I/O 密集型操作
- ✅ 支持并发执行
- ⚠️ 需要 async/await 语法

## 线程池执行器

### 问题：同步工具阻塞事件循环

当同步工具执行耗时操作时，会阻塞整个事件循环：

```python
@mcp.tool()
def slow_operation():
    """⚠️ 危险：阻塞事件循环 10 秒"""
    time.sleep(10)  # 阻塞！
    return "done"
```

**影响**:
- 其他工具无法处理请求
- 资源访问被阻塞
- 服务器响应变慢

### 解决方案：使用线程池

FastMCP 自动将同步工具卸载到线程池执行器：

```python
from concurrent.futures import ThreadPoolExecutor
import asyncio

# 配置线程池
executor = ThreadPoolExecutor(max_workers=10)

# FastMCP 内部使用类似机制
@mcp.tool()
def slow_operation():
    """✅ 安全：在线程池中执行"""
    time.sleep(10)  # 不阻塞主事件循环
    return "done"
```

## 最佳实践

### 1. I/O 密集型操作 → 使用异步

```python
# ✅ 推荐：异步 HTTP 请求
@mcp.tool()
async def fetch_api_data(endpoint: str):
    async with httpx.AsyncClient() as client:
        response = await client.get(f"https://api.example.com/{endpoint}")
        return response.json()

# ❌ 避免：同步 HTTP 请求（阻塞）
@mcp.tool()
def fetch_api_data_sync(endpoint: str):
    response = requests.get(f"https://api.example.com/{endpoint}")  # 阻塞！
    return response.json()
```

### 2. CPU 密集型操作 → 使用进程池

```python
from concurrent.futures import ProcessPoolExecutor

# CPU 密集型计算
@mcp.tool()
def compute_intensive_task(data: list):
    """CPU 密集型 - 考虑使用进程池"""
    # 大量计算...
    result = heavy_computation(data)
    return result

# 或者显式使用进程池
async def run_in_process(func, *args):
    loop = asyncio.get_event_loop()
    with ProcessPoolExecutor() as pool:
        return await loop.run_in_executor(pool, func, *args)
```

### 3. 混合使用同步和异步

```python
# 同步工具（简单计算）
@mcp.tool()
def calculate_stats(numbers: list[float]) -> dict:
    """CPU 密集型但在内存中快速完成"""
    return {
        "mean": sum(numbers) / len(numbers),
        "min": min(numbers),
        "max": max(numbers)
    }

# 异步工具（I/O 操作）
@mcp.tool()
async def get_user_data(user_id: str) -> dict:
    """I/O 密集型 - 数据库查询"""
    async with db_connection() as conn:
        return await conn.fetch_one("SELECT * FROM users WHERE id = $1", user_id)
```

## 线程池配置

### 默认配置

FastMCP 使用 Python 的默认线程池：

```python
# 默认线程数 = min(32, os.cpu_count() + 4)
import concurrent.futures
default_max_workers = min(32, os.cpu_count() + 4)
```

### 自定义线程池

```python
from fastmcp import FastMCP
from concurrent.futures import ThreadPoolExecutor

# 创建自定义线程池
custom_executor = ThreadPoolExecutor(
    max_workers=20,           # 最大工作线程
    thread_name_prefix="mcp"  # 线程名前缀
)

# 注意：FastMCP 目前使用默认线程池
# 未来版本可能支持自定义执行器
```

## 实际示例

### 示例 1: 文件读取（I/O 密集型）

```python
# ❌ 不好：同步文件读取阻塞事件循环
@mcp.tool()
def read_large_file(path: str) -> str:
    with open(path, 'r') as f:
        return f.read()  # 大文件会阻塞很久

# ✅ 好：异步文件读取
import aiofiles

@mcp.tool()
async def read_large_file_async(path: str) -> str:
    async with aiofiles.open(path, 'r') as f:
        return await f.read()
```

### 示例 2: 图像处理（CPU 密集型）

```python
from PIL import Image
import io

# 同步但可接受（如果图像不大）
@mcp.tool()
def resize_image(image_data: bytes, width: int, height: int) -> bytes:
    """调整图像大小 - CPU 密集型"""
    img = Image.open(io.BytesIO(image_data))
    resized = img.resize((width, height))
    
    output = io.BytesIO()
    resized.save(output, format='PNG')
    return output.getvalue()

# 对于大图，考虑使用进程池
@mcp.tool()
async def resize_image_large(image_data: bytes, width: int, height: int) -> bytes:
    """大图处理 - 使用进程池"""
    loop = asyncio.get_event_loop()
    
    def _resize():
        img = Image.open(io.BytesIO(image_data))
        resized = img.resize((width, height))
        output = io.BytesIO()
        resized.save(output, format='PNG')
        return output.getvalue()
    
    with ProcessPoolExecutor() as pool:
        return await loop.run_in_executor(pool, _resize)
```

### 示例 3: 数据库操作

```python
# ❌ 不好：同步数据库查询
@mcp.tool()
def get_users_sync():
    conn = sqlite3.connect('database.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users")
    return cursor.fetchall()  # 阻塞！

# ✅ 好：异步数据库查询
import aiosqlite

@mcp.tool()
async def get_users_async():
    async with aiosqlite.connect('database.db') as db:
        async with db.execute("SELECT * FROM users") as cursor:
            return await cursor.fetchall()
```

## 性能对比

| 场景 | 同步工具 | 异步工具 | 推荐方案 |
|------|---------|---------|---------|
| 简单计算 (<1ms) | ✅ 优秀 | ⚠️ 过度设计 | 同步 |
| 文件读取 (100MB) | ⚠️ 阻塞 | ✅ 非阻塞 | 异步 + aiofiles |
| HTTP 请求 | ⚠️ 阻塞 | ✅ 非阻塞 | 异步 + httpx |
| 数据库查询 | ⚠️ 阻塞 | ✅ 非阻塞 | 异步 + aiosqlite |
| 图像处理 | ⚠️ 阻塞 CPU | ⚠️ 阻塞 CPU | 进程池 |
| 机器学习推理 | ⚠️ 阻塞 CPU | ⚠️ 阻塞 CPU | 进程池/GPU |

## 调试技巧

### 检测阻塞操作

```python
import asyncio
import time

@mcp.tool()
async def check_blocking():
    """检测是否有阻塞操作"""
    start = time.time()
    
    # 模拟耗时操作
    await asyncio.sleep(1)
    
    elapsed = time.time() - start
    print(f"Operation took {elapsed:.2f}s")
    
    # 如果远大于 1s，说明有阻塞
```

### 监控线程池状态

```python
import threading
import concurrent.futures

# 获取当前线程信息
current_thread = threading.current_thread()
print(f"Running in thread: {current_thread.name}")

# 检查是否在主事件循环
loop = asyncio.get_event_loop()
print(f"Loop is running: {loop.is_running()}")
```

## 常见陷阱

### 陷阱 1: 在异步函数中使用同步阻塞调用

```python
# ❌ 错误
@mcp.tool()
async def bad_example():
    result = requests.get("https://api.example.com/data")  # 阻塞整个事件循环！
    return result.json()

# ✅ 正确
@mcp.tool()
async def good_example():
    async with httpx.AsyncClient() as client:
        response = await client.get("https://api.example.com/data")
        return response.json()
```

### 陷阱 2: 忘记 await

```python
# ❌ 错误
@mcp.tool()
async def missing_await():
    coro = some_async_function()  # 没有 await，coroutine 不会执行
    return "done"

# ✅ 正确
@mcp.tool()
async def with_await():
    result = await some_async_function()
    return "done"
```

### 陷阱 3: 混用同步和异步锁

```python
# ❌ 错误
lock = threading.Lock()

@mcp.tool()
async def bad_lock():
    with lock:  # 同步锁在异步上下文中
        await do_something()  # 阻塞其他协程

# ✅ 正确
lock = asyncio.Lock()

@mcp.tool()
async def good_lock():
    async with lock:
        await do_something()
```

## 总结建议

1. **优先使用异步**: 对于所有 I/O 操作（网络、文件、数据库）
2. **接受同步**: 对于简单的 CPU 计算（<10ms）
3. **使用进程池**: 对于繁重的 CPU 计算（图像处理、ML）
4. **避免阻塞**: 永远不要在异步函数中使用同步阻塞调用
5. **测试性能**: 使用负载测试验证并发性能

## 参考资源

- [Python asyncio 文档](https://docs.python.org/3/library/asyncio.html)
- [concurrent.futures 文档](https://docs.python.org/3/library/concurrent.futures.html)
- [FastMCP 性能指南](https://gofastmcp.com/docs/performance)
