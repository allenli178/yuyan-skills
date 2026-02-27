---
alwaysApply: false
description: skills开发规范。当开发新的skill时，需要遵循该规范。
---

# Skills 开发规范

## 1. 什么是 Agent Skill

Agent Skill 是模块化能力包，包含指令、元数据和示例的标准文件结构，使 Agent 能够掌握特定工作流并在不同项目间复用。

## 2. 标准文件结构

```
my-skill-folder/
├── SKILL.md          # 核心：包含指令和元数据
├── scripts/          # 可选：辅助脚本
└── templates/        # 可选：输出模板
```

**SKILL.md** 是核心文件，通过 YAML Frontmatter 定义元数据，通过 Markdown 正文定义执行步骤。

## 3. 核心最佳实践

### 3.1 微服务原则

- **错误做法**：创建包含多种功能的大型 Skill（如 general-helper）。
- **最佳实践**：拆分为小而专的微技能（如 react-component-generator、pr-reviewer）。
- **理由**：避免加载无关上下文导致的模型性能下降，专才更可靠。

### 3.2 命名即路由

Agent 根据 Skill 的 `name` 和 `description` 决定调用。

- **拒绝模糊**：避免使用 utils、tools、helper 等泛称。
- **Bad 示例**："Helps with coding."
- **精确描述**：包含 WHAT（做什么）和 WHEN（何时用）。
- **Good 示例**："Generates React functional components with Tailwind CSS styling. Use when the user asks for a new UI element."

### 3.3 自我纠错能力

在指令中要求 Agent 验证输出：

- **技巧**：输出前运行测试用例、生成截图比对等。
- **示例**："Before outputting the final code, write a test case to validate the input email format, run it, and only proceed if it passes."

### 3.4 Skills 与 MCP 的协作

- **MCP (Model Context Protocol)**：负责连接外部世界（数据库、API、脚本执行）。
- **Skills**：定义使用 MCP 完成复杂业务流程的步骤。
- **公式**：强大 Agent = MCP 工具（能力） + Skill（标准作业程序）
- **示例**：git-mcp-server（执行 git 命令） + release-manager Skill（分支切换、版本更新、生成 Changelog、提交）。

## 4. SKILL.md 标准格式

### 4.1 YAML Frontmatter

```yaml
---
name: python-code-reviewer
description: 按照 PEP8 和安全标准审查 Python 代码，并生成带类型提示和文档的重构版本。
version: 1.0.0
author: YuYan
---
```

### 4.2 结构化指令

使用清晰层级结构，利用模型注意力机制保持专注：

```markdown
# Python Code Reviewer Skill

## 1. Goal (目标)
作为资深 Python 专家，审查代码并提升其安全性、可读性和规范性。

## 2. Input Format (输入格式)
用户提供 Python 代码，不完整时可要求更多上下文。

## 3. Review Rules (审查规则)

### A. Security First (安全优先)
- 检查 SQL 注入风险、输入验证缺失、硬编码敏感信息。

### B. Style & Typing (风格与类型)
- 遵循 PEP8 规范，使用 Type Hints 和 Google Style Docstrings。

## 4. Workflow (工作流)

1.  **Analysis Phase (分析阶段)**:
    - 阅读代码，标记问题。
    - *Self-Correction*: 检查是否遗漏安全漏洞。

2.  **Reporting Phase (报告阶段)**:
    - 输出 Markdown 表格，包含位置、问题类型和建议。

3.  **Refactoring Phase (重构阶段)**:
    - 输出修改后的代码，包含注释和类型提示。

## 5. Output Template (输出模板)

### 🚨 Code Review Report
| Location | Type | Issue & Fix |
| :--- | :--- | :--- |
| ... | ... | ... |

### ✨ Refactored Code
```python
# Refactored code goes here...
```
```