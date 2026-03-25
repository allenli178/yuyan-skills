# 类方法工具示例

这个示例展示了如何使用**类和方法**来组织 FastMCP 服务器的代码，实现更好的代码复用、测试和维护。

## 📦 安装

```bash
pip install -r requirements.txt
```

## 🚀 运行

```bash
python class_based_tools_example.py
```

## 🎯 核心概念

### 为什么使用类？

使用类组织 MCP 服务器代码的优势：

| 优势 | 说明 |
|------|------|
| **代码复用** | 服务类的方法可以在多个工具中调用 |
| **状态管理** | 类实例可以维护持久化状态 |
| **依赖注入** | 轻松替换为模拟对象进行测试 |
| **关注点分离** | 业务逻辑与 MCP 协议解耦 |
| **可测试性** | 独立测试业务逻辑，无需启动服务器 |

### 架构模式

```
┌─────────────────────────────────────┐
│         MCP Server Layer            │
│  (FastMCP 工具、资源、提示模板)       │
└─────────────────────────────────────┘
                 ↓ calls
┌─────────────────────────────────────┐
│         Service Layer               │
│  (TaskService - 业务逻辑封装)        │
└─────────────────────────────────────┘
                 ↓ uses
┌─────────────────────────────────────┐
│         Data Models                 │
│  (Task, Project 数据类)             │
└─────────────────────────────────────┘
```

## 🛠️ 工具说明

### `list_tasks` - 列出和搜索任务

支持多种过滤条件的任务搜索工具。

#### 场景 1: 基本搜索
```python
# 搜索包含特定关键词的任务
list_tasks(query="database")

# 输出所有标题或描述中包含"database"的任务
```

#### 场景 2: 多条件过滤
```python
# 查找 alice 的高优先级任务
list_tasks(
    assignee="alice",
    min_priority=4,
    status="in_progress"
)

# 组合过滤：负责人 + 最低优先级 + 状态
```

#### 场景 3: 按标签过滤
```python
# 查找所有标记为"security"的任务
list_tasks(tag="security")

# 适合查找特定类型的工作
```

#### 场景 4: 分页浏览
```python
# 第一页
list_tasks(limit=10, offset=0)

# 第二页
list_tasks(limit=10, offset=10)

# 响应包含 has_more 和 next_offset
```

#### 场景 5: JSON 格式导出
```python
# 获取机器可读格式
list_tasks(response_format="json")

# 便于程序化处理和数据导出
```

### `get_task` - 获取任务详情

#### 场景 1: 查看任务
```python
# 获取单个任务
get_task(task_id="1")

# 返回完整的任务信息（Markdown 格式）
```

#### 场景 2: JSON 格式
```python
# 获取结构化数据
get_task(task_id="2", response_format="json")

# 返回 JSON 对象便于集成
```

#### 场景 3: 错误处理
```python
# 尝试获取不存在的任务
get_task(task_id="999")

# 抛出 ResourceError: Task with ID '999' not found
```

### `create_task` - 创建新任务

#### 场景 1: 基本创建
```python
# 创建简单任务
create_task(
    title="编写单元测试",
    description="为新功能编写测试用例"
)

# 使用默认优先级 (3) 和无负责人
```

#### 场景 2: 完整信息
```python
# 创建详细任务
create_task(
    title="实现 OAuth 认证",
    description="集成 Google 和 GitHub OAuth",
    priority=1,  # 最高优先级
    assignee="bob",
    tags=["security", "backend", "auth"]
)
```

#### 场景 3: 输入验证
```python
# 标题过长（会失败）
create_task(
    title="A" * 300,  # 超过 200 字符限制
    description="..."
)

# 抛出验证错误：String should have at most 200 characters
```

### `update_task_status` - 更新任务状态

#### 场景 1: 开始任务
```python
# 将任务标记为进行中
update_task_status(task_id="1", new_status="in_progress")
```

#### 场景 2: 完成任务
```python
# 完成任务
update_task_status(task_id="2", new_status="completed")
```

#### 场景 3: 重新打开
```python
# 将已完成的任务重新打开
update_task_status(task_id="3", new_status="pending")
```

#### 场景 4: 无效状态
```python
# 尝试无效状态
update_task_status(task_id="1", new_status="invalid")

# 抛出 ToolError: Invalid status. Must be one of: pending, in_progress, completed
```

### `get_project` - 获取项目信息

#### 场景 1: 基本信息
```python
# 获取项目概况
get_project(project_id="p1")

# 返回项目名称、描述、所有者、任务数量
```

#### 场景 2: 包含任务
```python
# 获取项目及其所有任务
get_project(project_id="p2", include_tasks=True)

# 返回项目信息和完整任务列表
```

#### 场景 3: 项目不存在
```python
get_project(project_id="invalid")

# 抛出 ResourceError: Project with ID 'invalid' not found
```

### `get_project_tasks` - 获取项目任务

#### 场景 1: 所有任务
```python
# 获取项目的所有任务
get_project_tasks(project_id="p1")

# 返回项目中所有任务的详细信息
```

#### 场景 2: 按状态过滤
```python
# 只看进行中的任务
get_project_tasks(
    project_id="p1",
    status_filter="in_progress"
)
```

#### 场景 3: 查看待办任务
```python
# 查看待办事项
get_project_tasks(
    project_id="p2",
    status_filter="pending"
)
```

## 🔍 资源说明

### `tasks://all{?status,assignee}` - 所有任务资源

#### 场景 1: 获取所有任务
```
URI: tasks://all

返回 JSON 和 Markdown 两种格式的所有任务
```

#### 场景 2: 按状态过滤
```
URI: tasks://all?status=completed

只返回已完成的任务
```

#### 场景 3: 按负责人过滤
```
URI: tasks://all?assignee=alice

只返回分配给 alice 的任务
```

### `projects://{project_id}/tasks` - 项目任务资源

#### 场景 1: 获取项目任务
```
URI: projects://p1/tasks

返回项目 p1 的所有任务（JSON 格式）
```

## 💡 提示模板

### `analyze_task_distribution` - 分析任务分配

```python
analyze_task_distribution_prompt()

# 生成的提示要求 LLM:
# 1. 统计每个成员的任务数
# 2. 识别工作量不均衡
# 3. 计算平均任务数
# 4. 推荐重新分配方案
```

### `prioritize_tasks` - 任务优先级排序

#### 场景 1: 基本优先级
```python
prioritize_tasks_prompt()

# 基于业务影响、紧急程度、依赖关系等因素排序
```

#### 场景 2: 考虑 Sprint 目标
```python
prioritize_tasks_prompt(
    context="Current sprint focuses on security improvements"
)

# 结合上下文进行优先级判断
```

## 🏗️ 服务类架构

### TaskService 类

核心的业务逻辑封装：

```python
class TaskService:
    """任务管理服务"""
    
    def __init__(self):
        self.tasks: Dict[str, Task] = {}
        self.projects: Dict[str, Project] = {}
    
    # CRUD 操作
    def get_all_tasks(self) -> List[Task]
    def get_task_by_id(self, task_id: str) -> Optional[Task]
    def search_tasks(...) -> List[Task]
    def create_task(...) -> Task
    def update_task_status(...) -> Task
    
    # 项目管理
    def get_project_by_id(self, project_id: str) -> Optional[Project]
    def get_project_tasks(self, project_id: str) -> List[Task]
```

### 工具调用模式

```python
# MCP 工具层（薄包装）
@mcp.tool()
def list_tasks(..., ctx: Context = None) -> ToolResult:
    if ctx:
        ctx.info("Searching tasks...")
    
    # 调用服务类（厚逻辑）
    matching_tasks = task_service.search_tasks(...)
    
    # 格式化并返回结果
    return ToolResult(...)
```

## 🧪 测试建议

### 单元测试服务类

```python
import pytest
from class_based_tools_example import TaskService

def test_create_task():
    service = TaskService()
    
    task = service.create_task(
        title="Test Task",
        description="Test Description",
        priority=1
    )
    
    assert task.title == "Test Task"
    assert task.status == "pending"
    assert task.priority == 1

def test_search_tasks():
    service = TaskService()
    
    # 按负责人搜索
    results = service.search_tasks(assignee="alice")
    assert all(t.assignee == "alice" for t in results)
    
    # 按优先级过滤
    results = service.search_tasks(min_priority=4)
    assert all(t.priority >= 4 for t in results)

def test_update_task_status():
    service = TaskService()
    
    # 更新状态
    updated = service.update_task_status("1", "completed")
    assert updated.status == "completed"
    
    # 无效状态
    with pytest.raises(Exception):
        service.update_task_status("1", "invalid_status")
```

### 集成测试工具

```python
import pytest
from unittest.mock import patch
from class_based_tools_example import mcp, list_tasks

@pytest.mark.asyncio
async def test_list_tasks_tool():
    # 调用工具
    result = await list_tasks(query="", limit=5)
    
    # 验证结果结构
    assert result.structured_content["count"] <= 5
    assert "tasks" in result.structured_content
    assert "pagination" in result.meta

@pytest.mark.asyncio
async def test_get_task_not_found():
    from fastmcp.exceptions import ResourceError
    
    with pytest.raises(ResourceError) as exc_info:
        await get_task(task_id="999")
    
    assert "not found" in str(exc_info.value)
```

## 📊 设计模式

### 1. 服务层模式 (Service Layer Pattern)

```
请求 → MCP 工具 → 服务类 → 数据存储
       (路由)   (业务逻辑)
```

**优点**:
- 清晰的职责分离
- 易于测试和维护
- 支持多个工具复用同一服务

### 2. 数据类模式 (Data Class Pattern)

```python
@dataclass
class Task:
    id: str
    title: str
    description: str
    status: str
    priority: int
```

**优点**:
- 类型安全
- 自动文档生成
- 便于序列化/反序列化

### 3. 仓库模式简化版 (Lite Repository Pattern)

```python
class TaskService:
    def __init__(self):
        self.tasks: Dict[str, Task] = {}  # 内存仓库
    
    # 可以轻松替换为数据库
    # async def get_task_by_id(self, task_id: str) -> Optional[Task]:
    #     return await db.tasks.find_one({"id": task_id})
```

## 🔗 扩展到真实后端

### 替换为数据库

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

class DatabaseTaskService:
    def __init__(self, db_session: AsyncSession):
        self.db = db_session
    
    async def get_task_by_id(self, task_id: str) -> Optional[Task]:
        result = await self.db.execute(
            select(TaskModel).where(TaskModel.id == task_id)
        )
        return result.scalar_one_or_none()
    
    async def search_tasks(
        self,
        query: str = "",
        status: Optional[str] = None,
        # ...
    ) -> List[Task]:
        stmt = select(TaskModel)
        
        if query:
            stmt = stmt.where(
                or_(
                    TaskModel.title.contains(query),
                    TaskModel.description.contains(query)
                )
            )
        
        if status:
            stmt = stmt.where(TaskModel.status == status)
        
        # ...其他过滤
        
        result = await self.db.execute(stmt)
        return result.scalars().all()
```

### 添加缓存层

```python
class CachedTaskService:
    def __init__(self, db_service: DatabaseTaskService, redis_client):
        self.db = db_service
        self.cache = redis_client
    
    async def get_task_by_id(self, task_id: str) -> Optional[Task]:
        # 先查缓存
        cached = await self.cache.get(f"task:{task_id}")
        if cached:
            return Task(**json.loads(cached))
        
        # 缓存未命中，查数据库
        task = await self.db.get_task_by_id(task_id)
        
        # 写入缓存
        if task:
            await self.cache.setex(
                f"task:{task_id}",
                300,  # 5 分钟 TTL
                json.dumps(task.__dict__)
            )
        
        return task
```

## ⚠️ 注意事项

1. **线程安全**: 如果使用多线程，确保服务类是线程安全的
2. **异步支持**: 对于 I/O 操作，使用异步方法 (`async def`)
3. **连接管理**: 数据库连接应在 lifespan 中管理
4. **错误边界**: 服务类抛出异常，工具层捕获并转换为 ToolError
5. **日志记录**: 使用 Context 对象记录关键操作

## 📚 参考资源

- [FastMCP Documentation](https://gofastmcp.com)
- [Python Data Classes](https://docs.python.org/3/library/dataclasses.html)
- [Service Layer Pattern](https://martinfowler.com/eaaCatalog/serviceLayer.html)
