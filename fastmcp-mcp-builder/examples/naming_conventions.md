# Python 命名约定指南

本指南基于 [PEP 8](https://pep8.org/) Python 编码规范，适用于 FastMCP MCP 服务器开发。

## 命名风格总览

| 类型 | 命名风格 | 示例 |
|------|---------|------|
| 常量 | UPPER_CASE | `MAX_RESULTS`, `API_TIMEOUT` |
| 变量 | snake_case | `user_name`, `total_count` |
| 函数 | snake_case | `get_user()`, `calculate_total()` |
| 类 | PascalCase | `UserService`, `TaskManager` |
| 方法 | snake_case | `get_data()`, `update_status()` |
| 模块/文件 | snake_case | `user_service.py`, `task_manager.py` |
| 包/目录 | snake_case | `services/`, `utils/` |

## 常量命名 (UPPER_CASE)

### 模块级常量

```python
# ✅ 正确
MAX_RESULTS = 100
DEFAULT_PAGE_SIZE = 20
API_TIMEOUT = 30.0
CHARACTER_LIMIT = 25000

# ❌ 错误
maxResults = 100  # camelCase
Max_Results = 100  # PascalCase
max_results = 100  # snake_case (用于变量)
```

### 类级常量

```python
class Config:
    # ✅ 正确
    DATABASE_URL = "postgresql://localhost/mydb"
    REDIS_HOST = "localhost"
    REDIS_PORT = 6379
    
    # ❌ 错误
    databaseUrl = "..."  # 实例变量应该用 snake_case
```

### 枚举值

```python
from enum import Enum

class Status(Enum):
    # ✅ 正确
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    
    # ❌ 错误
    Pending = "pending"  # 不推荐
    pending = "pending"  # 可以但不符合传统
```

## 变量命名 (snake_case)

### 局部变量

```python
# ✅ 正确
user_count = 0
total_price = 100.50
is_active = True
user_names = []

# ❌ 错误
UserCount = 0  # PascalCase
userCount = 0  # camelCase
USER-COUNT = 0  # 包含连字符
```

### 实例变量

```python
class UserService:
    def __init__(self):
        # ✅ 正确
        self.user_cache = {}
        self.db_connection = None
        self._private_var = "internal"  # 单下划线表示内部使用
        
        # ❌ 错误
        self.UserCache = {}
        self.usercache = {}  # 缺少分隔符
```

### 受保护的变量

```python
class InternalState:
    def __init__(self):
        # ✅ 正确
        self._internal_counter = 0  # 单下划线：建议不要外部访问
        self.__private_data = {}     # 双下划线：名称修饰
        
        # 特殊用途
        self._ = "unused"  # 占位符变量
```

## 函数和方法命名 (snake_case)

### 普通函数

```python
# ✅ 正确
def get_user(user_id: str) -> User:
    pass

def calculate_total(items: list) -> float:
    pass

def is_valid_email(email: str) -> bool:
    pass

# ❌ 错误
def getUser(user_id: str):  # camelCase
def GetTotal(items: list):  # PascalCase
```

### 异步函数

```python
# ✅ 正确
async def fetch_data(url: str) -> dict:
    pass

async def process_request(request: Request) -> Response:
    pass

# ❌ 错误
async def fetchData(url: str):  # camelCase
```

### 私有方法

```python
class DataProcessor:
    # ✅ 正确
    def _internal_helper(self, data):
        """单下划线：内部使用"""
        pass
    
    def __name_mangled(self):
        """双下划线：名称修饰（避免子类覆盖）"""
        pass
    
    # 特殊方法
    def __str__(self):
        """双下划线前后：Python 特殊方法"""
        pass
```

## 类命名 (PascalCase)

### 普通类

```python
# ✅ 正确
class UserService:
    pass

class TaskManager:
    pass

class HTTPClient:
    pass

# ❌ 错误
class userService:  # camelCase
class user_service:  # snake_case
class USER_SERVICE:  # UPPER_CASE
```

### 异常类

```python
# ✅ 正确
class APIError(Exception):
    pass

class ValidationError(Exception):
    pass

# ❌ 错误
class api_error(Exception):  # snake_case
```

## MCP 特定命名

### 工具名称

```python
# ✅ 正确 - 使用 snake_case
@mcp.tool(name="get_user_posts")
async def get_user_posts(user_id: str):
    pass

@mcp.tool(name="search_products")
def search_products(query: str):
    pass

# ⚠️ 可选 - 使用短横线（某些 MCP 客户端偏好）
@mcp.tool(name="get-user-posts")
async def get_user_posts_v2(user_id: str):
    pass

# ❌ 错误
@mcp.tool(name="getUserPosts")  # camelCase 可能不兼容所有客户端
```

### 资源 URI

```python
# ✅ 正确 - 使用小写和连字符
@mcp.resource("users://{user_id}/profile")
@mcp.resource("config://app_settings")
@mcp.resource("files://{path}")

# ✅ 正确 - 查询参数
@mcp.resource("data://{id}{?format,limit}")
@mcp.resource("search://{query}{?type,sort}")

# ❌ 错误
@mcp.resource("Users://{user_id}")  # 大写
@mcp.resource("userPosts://{id}")   # camelCase
```

### 提示模板名称

```python
# ✅ 正确
@mcp.prompt(name="code_review")
@mcp.prompt(name="analyze_data")
@mcp.prompt(name="generate_summary")

# ❌ 错误
@mcp.prompt(name="CodeReview")  # PascalCase
@mcp.prompt(name="codeReview")  # camelCase
```

## 文件和目录命名

### Python 文件

```bash
# ✅ 正确
user_service.py
task_manager.py
api_client.py

# ❌ 错误
UserService.py  # PascalCase
user-service.py  # 连字符（不是有效的 Python 模块名）
```

### 目录

```bash
# ✅ 正确
examples/
dependency_injection_example/
class_based_tools_example/

# ❌ 错误
Examples/  # 大写
dependency-injection-example/  # 连字符
```

## 特殊命名模式

### 带类型的变量

```python
# ✅ 正确
user_list: List[str] = []
user_dict: Dict[str, User] = {}
callback_fn: Callable[[int], str]
optional_user: Optional[User] = None

# 清晰的类型提示
users: list[User]
user_map: dict[str, User]
```

### 缩写词

```python
# ✅ 正确
api_client = APIClient()  # 类名保持缩写大写
get_api_key()  # 函数名全小写
API_TIMEOUT = 30  # 常量全大写

# 常见缩写
id = "user_123"      # identity
url = "https://..."  # Uniform Resource Locator
http = ...           # HyperText Transfer Protocol
json = {...}         # JavaScript Object Notation
```

### 布尔变量

```python
# ✅ 正确
is_active = True
has_permission = False
can_edit = True
should_update = False

# 常用前缀
# is_ - 状态
# has_ - 拥有
# can_ - 能力
# should_ - 应该
# will_ - 将要
```

## 实际示例

### FastMCP 服务器完整示例

```python
#!/usr/bin/env python3
"""用户管理 MCP 服务器示例"""

from typing import List, Optional
from fastmcp import FastMCP, Context

# 常量 (UPPER_CASE)
MAX_USERS = 1000
DEFAULT_LIMIT = 20
API_VERSION = "v1"


class UserService:
    """用户服务类 (PascalCase)"""
    
    def __init__(self):
        # 实例变量 (snake_case)
        self.user_cache = {}
        self._connection_pool = None
    
    # 公共方法 (snake_case)
    def get_user(self, user_id: str) -> Optional[dict]:
        """获取用户信息"""
        return self.user_cache.get(user_id)
    
    # 私有方法 (单下划线 + snake_case)
    def _validate_user_id(self, user_id: str) -> bool:
        """验证用户 ID 格式"""
        return len(user_id) > 0


# 创建 MCP 服务器
mcp = FastMCP(
    name="user_management",
    version="1.0.0"
)


@mcp.tool(name="list_users", tags={"users", "read-only"})
def list_users(
    limit: int = DEFAULT_LIMIT,
    offset: int = 0,
    ctx: Optional[Context] = None
) -> dict:
    """列出用户 (工具函数使用 snake_case)"""
    if ctx:
        ctx.info(f"Listing users with limit={limit}")
    
    return {
        "limit": limit,
        "offset": offset,
        "users": []
    }


@mcp.resource("users://{user_id}/profile")
def get_user_profile(user_id: str) -> str:
    """用户资源 (snake_case)"""
    return f"Profile for user {user_id}"


@mcp.prompt(name="analyze_user_activity")
def analyze_user_activity_prompt(user_id: str) -> str:
    """分析用户活动的提示模板"""
    return f"Analyze the activity of user {user_id}..."
```

## 检查清单

在提交代码前检查：

- [ ] 常量是否使用 UPPER_CASE？
- [ ] 变量、函数、方法是否使用 snake_case？
- [ ] 类名是否使用 PascalCase？
- [ ] 文件名是否与模块名一致（snake_case）？
- [ ] 工具名称是否清晰且使用 snake_case？
- [ ] 资源 URI 是否使用小写？
- [ ] 是否避免了驼峰命名法？
- [ ] 缩写词是否在适当位置大写？

## 参考资源

- [PEP 8 - Python 编码风格指南](https://pep8.org/)
- [Google Python 风格指南](https://google.github.io/styleguide/pyguide.html)
- [Real Python 命名约定](https://realpython.com/python-pep8/#naming-styles)
