#!/usr/bin/env python3
"""
FastMCP 类方法工具示例

这个示例展示了如何使用类和方法来组织 MCP 服务器的工具、资源和提示模板。

使用类的好处:
- 更好的代码组织和复用
- 支持依赖注入和状态管理
- 便于单元测试
- 支持继承和多态
"""

from typing import Optional, List, Dict, Any, Annotated
from dataclasses import dataclass, field
from enum import Enum
import json
import time

from fastmcp import FastMCP, Context
from fastmcp.exceptions import ToolError, ResourceError
from fastmcp.tools.tool import ToolResult
from fastmcp.resources import ResourceResult, ResourceContent
from fastmcp.prompts import Message, PromptResult
from pydantic import Field
from mcp.types import TextContent


# =============================================================================
# 配置常量
# =============================================================================

MAX_RESULTS = 100
DEFAULT_PAGE_SIZE = 20


# =============================================================================
# 数据模型类
# =============================================================================

@dataclass
class Task:
    """任务数据模型"""
    id: str
    title: str
    description: str
    status: str  # pending, in_progress, completed
    priority: int  # 1-5
    assignee: Optional[str] = None
    tags: List[str] = field(default_factory=list)


@dataclass
class Project:
    """项目数据模型"""
    id: str
    name: str
    description: str
    owner: str
    tasks: List[str] = field(default_factory=list)  # Task IDs


# =============================================================================
# 服务类 - 封装业务逻辑
# =============================================================================

class TaskService:
    """任务管理服务类
    
    这个类展示了如何将业务逻辑封装到服务类中，
    然后在 MCP 工具中调用这些方法。
    """
    
    def __init__(self):
        self.tasks: Dict[str, Task] = {}
        self.projects: Dict[str, Project] = {}
        self._initialize_sample_data()
    
    def _initialize_sample_data(self):
        """初始化示例数据"""
        # 创建示例任务
        sample_tasks = [
            Task(id="1", title="设计数据库架构", description="设计用户和任务表的 ER 图", 
                 status="completed", priority=3, assignee="alice", tags=["database", "design"]),
            Task(id="2", title="实现用户认证", description="实现 JWT 认证中间件", 
                 status="in_progress", priority=1, assignee="bob", tags=["security", "backend"]),
            Task(id="3", title="编写 API 文档", description="使用 OpenAPI 规范编写文档", 
                 status="pending", priority=2, assignee="carol", tags=["documentation"]),
            Task(id="4", title="性能优化", description="优化数据库查询性能", 
                 status="pending", priority=1, assignee="alice", tags=["performance", "database"]),
            Task(id="5", title="代码审查", description="审查 PR #42 的代码质量", 
                 status="pending", priority=3, assignee="bob", tags=["review"]),
        ]
        
        for task in sample_tasks:
            self.tasks[task.id] = task
        
        # 创建示例项目
        sample_projects = [
            Project(id="p1", name="网站重构", description="重新设计公司官网", 
                    owner="alice", tasks=["1", "2"]),
            Project(id="p2", name="移动应用", description="开发 iOS 和 Android 应用", 
                    owner="bob", tasks=["3", "4", "5"]),
        ]
        
        for project in sample_projects:
            self.projects[project.id] = project
    
    def get_all_tasks(self) -> List[Task]:
        """获取所有任务"""
        return list(self.tasks.values())
    
    def get_task_by_id(self, task_id: str) -> Optional[Task]:
        """根据 ID 获取任务"""
        return self.tasks.get(task_id)
    
    def search_tasks(
        self,
        query: str = "",
        status: Optional[str] = None,
        assignee: Optional[str] = None,
        min_priority: Optional[int] = None,
        tag: Optional[str] = None
    ) -> List[Task]:
        """搜索任务（支持多条件过滤）"""
        results = []
        
        for task in self.tasks.values():
            # 文本搜索
            if query and query.lower() not in task.title.lower() and \
               query.lower() not in task.description.lower():
                continue
            
            # 状态过滤
            if status and task.status != status:
                continue
            
            # 负责人过滤
            if assignee and task.assignee != assignee:
                continue
            
            # 优先级过滤
            if min_priority and task.priority < min_priority:
                continue
            
            # 标签过滤
            if tag and tag not in task.tags:
                continue
            
            results.append(task)
        
        return results
    
    def create_task(
        self,
        title: str,
        description: str,
        priority: int = 3,
        assignee: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> Task:
        """创建新任务"""
        # 生成新 ID
        new_id = str(max([int(k) for k in self.tasks.keys()], default=0) + 1)
        
        task = Task(
            id=new_id,
            title=title,
            description=description,
            status="pending",
            priority=priority,
            assignee=assignee,
            tags=tags or []
        )
        
        self.tasks[new_id] = task
        return task
    
    def update_task_status(self, task_id: str, new_status: str) -> Task:
        """更新任务状态"""
        task = self.tasks.get(task_id)
        if not task:
            raise ResourceError(f"Task with ID '{task_id}' not found")
        
        valid_statuses = ["pending", "in_progress", "completed"]
        if new_status not in valid_statuses:
            raise ToolError(f"Invalid status. Must be one of: {', '.join(valid_statuses)}")
        
        task.status = new_status
        return task
    
    def get_project_by_id(self, project_id: str) -> Optional[Project]:
        """根据 ID 获取项目"""
        return self.projects.get(project_id)
    
    def get_project_tasks(self, project_id: str) -> List[Task]:
        """获取项目的所有任务"""
        project = self.projects.get(project_id)
        if not project:
            return []
        
        return [self.tasks[tid] for tid in project.tasks if tid in self.tasks]


# =============================================================================
# MCP 服务器初始化
# =============================================================================

# 创建全局服务实例
task_service = TaskService()


def _format_task_markdown(task: Task) -> str:
    """将任务格式化为 Markdown"""
    status_emoji = {
        "pending": "⏳",
        "in_progress": "🔄",
        "completed": "✅"
    }
    
    priority_stars = "⭐" * task.priority
    
    lines = [
        f"### {status_emoji.get(task.status, '❓')} {task.title}",
        f"- **ID**: {task.id}",
        f"- **Description**: {task.description}",
        f"- **Status**: {task.status}",
        f"- **Priority**: {priority_stars} ({task.priority}/5)",
        f"- **Assignee**: {task.assignee or 'Unassigned'}",
        f"- **Tags**: {', '.join(task.tags) if task.tags else 'None'}",
        ""
    ]
    
    return "\n".join(lines)


# 创建 MCP 服务器
mcp = FastMCP(
    name="class_based_tools_example",
    instructions="""
    基于类的工具示例服务器
    
    这个服务器展示了如何使用类来组织 MCP 服务器的代码:
    - TaskService 类封装了所有任务管理逻辑
    - 工具方法调用服务类的方法
    - 支持任务的 CRUD 操作和项目关联
    
    可用工具:
    - list_tasks: 列出所有任务（支持过滤和分页）
    - get_task: 获取单个任务详情
    - create_task: 创建新任务
    - update_task_status: 更新任务状态
    - get_project: 获取项目信息
    - get_project_tasks: 获取项目的任务列表
    """,
    version="1.0.0",
    website_url="https://example.com/class-based-example",
    strict_input_validation=True,
    mask_error_details=True,
    on_duplicate="error"
)


# =============================================================================
# 工具定义 - 使用类方法
# =============================================================================

@mcp.tool(
    name="list_tasks",
    tags={"tasks", "search", "read-only"},
    annotations={"readOnlyHint": True}
)
def list_tasks(
    query: Annotated[str, Field(description="Search query for title and description", min_length=0)] = "",
    status: Annotated[Optional[str], "Filter by status (pending, in_progress, completed)"] = None,
    assignee: Annotated[Optional[str], "Filter by assignee username"] = None,
    min_priority: Annotated[Optional[int], Field(description="Minimum priority (1-5)", ge=1, le=5)] = None,
    tag: Annotated[Optional[str], "Filter by tag"] = None,
    limit: Annotated[int, Field(description="Maximum results to return", ge=1, le=MAX_RESULTS)] = DEFAULT_PAGE_SIZE,
    offset: Annotated[int, Field(description="Number of results to skip", ge=0)] = 0,
    response_format: Annotated[str, "Response format (markdown or json)"] = "markdown",
    ctx: Optional[Context] = None
) -> ToolResult:
    """
    列出和搜索任务
    
    支持多种过滤条件：
    - 文本搜索（标题和描述）
    - 状态过滤
    - 负责人过滤
    - 优先级过滤
    - 标签过滤
    
    结果支持分页和多种输出格式
    """
    if ctx:
        ctx.info(f"Searching tasks with query='{query}', status={status}, assignee={assignee}")
    
    # 调用服务类方法进行搜索
    matching_tasks = task_service.search_tasks(
        query=query,
        status=status,
        assignee=assignee,
        min_priority=min_priority,
        tag=tag
    )
    
    total_count = len(matching_tasks)
    
    # 应用分页
    paginated_tasks = matching_tasks[offset:offset + limit]
    has_more = offset + len(paginated_tasks) < total_count
    next_offset = offset + len(paginated_tasks) if has_more else None
    
    # 格式化响应
    if response_format == "json":
        content_text = json.dumps({
            "total": total_count,
            "count": len(paginated_tasks),
            "offset": offset,
            "has_more": has_more,
            "next_offset": next_offset,
            "tasks": [t.__dict__ for t in paginated_tasks]
        }, indent=2, ensure_ascii=False)
    else:
        lines = [f"# Task Search Results", ""]
        lines.append(f"**Filters applied:**")
        if query:
            lines.append(f"- Query: `{query}`")
        if status:
            lines.append(f"- Status: {status}")
        if assignee:
            lines.append(f"- Assignee: {assignee}")
        if min_priority:
            lines.append(f"- Min Priority: {min_priority}")
        if tag:
            lines.append(f"- Tag: {tag}")
        lines.append("")
        lines.append(f"Found {total_count} task(s) total (showing {len(paginated_tasks)} from offset {offset})")
        
        if has_more:
            lines.append(f"\n*Use offset={next_offset} to see more results*")
        
        lines.append("")
        
        if not paginated_tasks:
            lines.append("No tasks found matching your criteria.")
        else:
            for task in paginated_tasks:
                lines.append(_format_task_markdown(task))
        
        content_text = "\n".join(lines)
    
    return ToolResult(
        content=[TextContent(type="text", text=content_text)],
        structured_content={
            "total": total_count,
            "count": len(paginated_tasks),
            "offset": offset,
            "has_more": has_more,
            "next_offset": next_offset,
            "tasks": [t.__dict__ for t in paginated_tasks]
        },
        meta={
            "filters": {
                "query": query,
                "status": status,
                "assignee": assignee,
                "min_priority": min_priority,
                "tag": tag
            },
            "pagination": {
                "total": total_count,
                "returned": len(paginated_tasks),
                "offset": offset,
                "has_more": has_more
            }
        }
    )


@mcp.tool(
    name="get_task",
    tags={"tasks", "read-only"},
    annotations={"readOnlyHint": True}
)
def get_task(
    task_id: Annotated[str, "ID of the task to retrieve"],
    response_format: Annotated[str, "Response format (markdown or json)"] = "markdown",
    ctx: Optional[Context] = None
) -> ToolResult:
    """
    获取单个任务的详细信息
    
    Args:
        task_id: 任务 ID
        response_format: 响应格式
        ctx: 上下文对象
    """
    if ctx:
        ctx.info(f"Fetching task {task_id}")
    
    # 调用服务类方法
    task = task_service.get_task_by_id(task_id)
    
    if not task:
        raise ResourceError(f"Task with ID '{task_id}' not found")
    
    if response_format == "json":
        content_text = json.dumps(task.__dict__, indent=2, ensure_ascii=False)
    else:
        content_text = _format_task_markdown(task)
    
    return ToolResult(
        content=[TextContent(type="text", text=content_text)],
        structured_content=task.__dict__,
        meta={"source": "task_service"}
    )


@mcp.tool(
    name="create_task",
    tags={"tasks", "write"},
    annotations={"destructiveHint": False}
)
def create_task(
    title: Annotated[str, Field(description="Task title", min_length=1, max_length=200)],
    description: Annotated[str, Field(description="Task description", min_length=1, max_length=2000)],
    priority: Annotated[int, Field(description="Priority level (1-5, 5 is highest)", ge=1, le=5)] = 3,
    assignee: Annotated[Optional[str], "Username to assign the task to"] = None,
    tags: Annotated[Optional[List[str]], "Comma-separated list of tags"] = None,
    ctx: Optional[Context] = None
) -> ToolResult:
    """
    创建新任务
    
    Args:
        title: 任务标题（必填，1-200 字符）
        description: 任务描述（必填，1-2000 字符）
        priority: 优先级 1-5，默认 3
        assignee: 负责人用户名（可选）
        tags: 标签列表（可选）
    """
    if ctx:
        ctx.info(f"Creating task: {title}, priority={priority}, assignee={assignee}")
    
    # 调用服务类方法创建任务
    new_task = task_service.create_task(
        title=title,
        description=description,
        priority=priority,
        assignee=assignee,
        tags=tags or []
    )
    
    content_text = (
        f"# Task Created Successfully\n\n"
        f"## ✅ {new_task.title}\n\n"
        f"- **ID**: {new_task.id}\n"
        f"- **Status**: {new_task.status}\n"
        f"- **Priority**: {'⭐' * new_task.priority}\n"
        f"- **Assignee**: {new_task.assignee or 'Unassigned'}\n"
        f"- **Tags**: {', '.join(new_task.tags) if new_task.tags else 'None'}"
    )
    
    return ToolResult(
        content=[TextContent(type="text", text=content_text)],
        structured_content={
            "success": True,
            "task_id": new_task.id,
            "task": new_task.__dict__
        },
        meta={"operation": "create_task"}
    )


@mcp.tool(
    name="update_task_status",
    tags={"tasks", "write"},
    annotations={"destructiveHint": False, "idempotentHint": True}
)
def update_task_status(
    task_id: Annotated[str, "ID of the task to update"],
    new_status: Annotated[str, "New status (pending, in_progress, completed)"],
    ctx: Optional[Context] = None
) -> ToolResult:
    """
    更新任务状态
    
    Args:
        task_id: 任务 ID
        new_status: 新状态 (pending, in_progress, completed)
    """
    if ctx:
        ctx.info(f"Updating task {task_id} status to {new_status}")
    
    # 调用服务类方法更新状态
    updated_task = task_service.update_task_status(task_id, new_status)
    
    status_emoji = {
        "pending": "⏳",
        "in_progress": "🔄",
        "completed": "✅"
    }
    
    content_text = (
        f"# Task Status Updated\n\n"
        f"## {status_emoji.get(new_status, '❓')} {updated_task.title}\n\n"
        f"- **Previous Status**: → **{new_status}**\n"
        f"- **ID**: {updated_task.id}\n"
        f"- **Assignee**: {updated_task.assignee or 'Unassigned'}"
    )
    
    return ToolResult(
        content=[TextContent(type="text", text=content_text)],
        structured_content={
            "success": True,
            "task_id": updated_task.id,
            "old_status": updated_task.status,
            "new_status": new_status
        },
        meta={"operation": "update_status"}
    )


@mcp.tool(
    name="get_project",
    tags={"projects", "read-only"},
    annotations={"readOnlyHint": True}
)
def get_project(
    project_id: Annotated[str, "ID of the project to retrieve"],
    include_tasks: Annotated[bool, "Whether to include task details"] = False,
    ctx: Optional[Context] = None
) -> ToolResult:
    """
    获取项目信息
    
    Args:
        project_id: 项目 ID
        include_tasks: 是否包含任务详情
    """
    if ctx:
        ctx.info(f"Fetching project {project_id}, include_tasks={include_tasks}")
    
    project = task_service.get_project_by_id(project_id)
    
    if not project:
        raise ResourceError(f"Project with ID '{project_id}' not found")
    
    result = {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "owner": project.owner,
        "task_count": len(project.tasks)
    }
    
    if include_tasks:
        project_tasks = task_service.get_project_tasks(project_id)
        result["tasks"] = [t.__dict__ for t in project_tasks]
    
    content_lines = [
        f"# Project: {project.name}",
        "",
        f"- **ID**: {project.id}",
        f"- **Description**: {project.description}",
        f"- **Owner**: {project.owner}",
        f"- **Tasks**: {len(project.tasks)}",
        ""
    ]
    
    if include_tasks and project_tasks:
        content_lines.append("## Tasks\n")
        for task in project_tasks:
            content_lines.append(f"- {task.title} ({task.status})")
    
    content_text = "\n".join(content_lines)
    
    return ToolResult(
        content=[TextContent(type="text", text=content_text)],
        structured_content=result,
        meta={"source": "task_service"}
    )


@mcp.tool(
    name="get_project_tasks",
    tags={"projects", "tasks", "read-only"},
    annotations={"readOnlyHint": True}
)
def get_project_tasks(
    project_id: Annotated[str, "ID of the project"],
    status_filter: Annotated[Optional[str], "Filter tasks by status"] = None,
    ctx: Optional[Context] = None
) -> ToolResult:
    """
    获取项目的所有任务
    
    Args:
        project_id: 项目 ID
        status_filter: 按状态过滤任务（可选）
    """
    if ctx:
        ctx.info(f"Fetching tasks for project {project_id}")
    
    project = task_service.get_project_by_id(project_id)
    if not project:
        raise ResourceError(f"Project with ID '{project_id}' not found")
    
    all_tasks = task_service.get_project_tasks(project_id)
    
    # 应用状态过滤
    if status_filter:
        filtered_tasks = [t for t in all_tasks if t.status == status_filter]
    else:
        filtered_tasks = all_tasks
    
    content_lines = [
        f"# Tasks for Project: {project.name}",
        "",
        f"**Total Tasks**: {len(filtered_tasks)}",
        ""
    ]
    
    if status_filter:
        content_lines.insert(3, f"**Filter**: status={status_filter}")
        content_lines.insert(4, "")
    
    if not filtered_tasks:
        content_lines.append("No tasks found matching the criteria.")
    else:
        for task in filtered_tasks:
            content_lines.append(_format_task_markdown(task))
    
    return ToolResult(
        content=[TextContent(type="text", text="\n".join(content_lines))],
        structured_content={
            "project_id": project_id,
            "project_name": project.name,
            "total_tasks": len(all_tasks),
            "filtered_count": len(filtered_tasks),
            "tasks": [t.__dict__ for t in filtered_tasks]
        },
        meta={"source": "task_service"}
    )


# =============================================================================
# 资源定义 - 使用类方法
# =============================================================================

@mcp.resource("tasks://all{?status,assignee}")
def get_all_tasks_resource(
    status: Optional[str] = None,
    assignee: Optional[str] = None
) -> ResourceResult:
    """
    获取所有任务的资源端点
    
    支持查询参数:
    - status: 按状态过滤
    - assignee: 按负责人过滤
    """
    tasks = task_service.search_tasks(status=status, assignee=assignee)
    
    return ResourceResult(
        contents=[
            ResourceContent(
                content=json.dumps([t.__dict__ for t in tasks], indent=2, ensure_ascii=False),
                mime_type="application/json"
            ),
            ResourceContent(
                content="# All Tasks\n\n" + "\n".join([_format_task_markdown(t) for t in tasks]),
                mime_type="text/markdown"
            )
        ],
        meta={
            "count": len(tasks),
            "filters": {"status": status, "assignee": assignee}
        }
    )


@mcp.resource("projects://{project_id}/tasks")
def get_project_tasks_resource(project_id: str) -> ResourceResult:
    """获取项目任务的资源端点"""
    project = task_service.get_project_by_id(project_id)
    if not project:
        raise ResourceError(f"Project '{project_id}' not found")
    
    tasks = task_service.get_project_tasks(project_id)
    
    return ResourceResult(
        contents=[
            ResourceContent(
                content=json.dumps([t.__dict__ for t in tasks], indent=2, ensure_ascii=False),
                mime_type="application/json"
            )
        ],
        meta={"project_id": project_id, "task_count": len(tasks)}
    )


# =============================================================================
# 提示模板 - 使用类方法
# =============================================================================

@mcp.prompt(
    name="analyze_task_distribution",
    description="Generate a prompt to analyze task distribution across the team",
    tags={"analysis", "tasks"}
)
def analyze_task_distribution_prompt() -> str:
    """生成任务分配分析提示"""
    return """Please analyze the current task distribution across the team:

1. Count tasks by assignee
2. Identify workload imbalances
3. Calculate average tasks per person
4. Recommend redistribution if needed

Consider factors like:
- Current workload
- Task priorities
- Skill匹配度"""


@mcp.prompt(
    name="prioritize_tasks",
    description="Generate a prompt to prioritize tasks based on multiple factors",
    tags={"planning", "tasks"}
)
def prioritize_tasks_prompt(
    context: Annotated[str, "Additional context for prioritization (e.g., sprint goals, deadlines)"] = ""
) -> PromptResult:
    """生成任务优先级排序提示"""
    user_message = """Please help prioritize the following tasks based on:
1. Business impact
2. Urgency/deadlines
3. Dependencies
4. Effort required
5. Risk level

"""
    
    if context:
        user_message += f"Context: {context}\n\n"
    
    user_message += """Provide:
- Top 3 high-priority tasks with justification
- Tasks that can be deferred
- Recommended execution order"""
    
    return PromptResult(
        messages=[
            Message(user_message, role="user")
        ],
        description="Task prioritization prompt",
        meta={"context": context}
    )


# =============================================================================
# 主入口
# =============================================================================

if __name__ == "__main__":
    print("Starting Class-Based Tools Example Server v1.0...")
    print("=" * 60)
    print(f"Server Name: {mcp.name}")
    print(f"Version: {mcp.version()}")
    print()
    print("Available tools:")
    print("  - list_tasks: Search and list tasks with filters")
    print("  - get_task: Get single task details")
    print("  - create_task: Create new task")
    print("  - update_task_status: Update task status")
    print("  - get_project: Get project information")
    print("  - get_project_tasks: Get project's tasks")
    print()
    print("Available resources:")
    print("  - tasks://all{?status,assignee}: All tasks with optional filters")
    print("  - projects://{project_id}/tasks: Project tasks")
    print()
    print("Available prompts:")
    print("  - analyze_task_distribution: Team workload analysis")
    print("  - prioritize_tasks: Task prioritization")
    print("=" * 60)
    
    mcp.run()
