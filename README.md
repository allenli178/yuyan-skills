# yuyan-skills

## 项目概述

yuyan-skills 是一个包含多种技能的集合。

## Installation

需要 **Node.js ≥ 22.20**，安装通过 [skills](https://github.com/vercel-labs/skills) CLI 完成（命令为 `npx skills`）。

```bash
# 整仓安装：fastmcp-mcp-builder、mindspore、tech-evaluator、cpui
npx skills add allenli178/yuyan-skills --skill '*'

# 只装 MindSpore 技能（含其 references、5 个子技能与 examples）
npx skills add allenli178/yuyan-skills --skill mindspore

# 只装 CPUI 技能（单一技能，含 SKILL.md 与 13 篇 references）
npx skills add allenli178/yuyan-skills --skill cpui
```

- 默认装到**当前项目**（`./<agent>/skills/<name>`；未指定 Agent 时先落到 `./.agents/skills/` 再向各 Agent 目录建符号链接），加 `-g` 装到**用户目录**（`~/<agent>/skills/`，跨项目可用）。
- `-a` 指定 Agent（如 `-a claude-code -a codex`，`-a '*'` 为全部 Agent）；`-y` 跳过确认，便于 CI。
- 只看有哪些技能、不安装：`npx skills add allenli178/yuyan-skills --list`。
- 装到全局并指定 Agent：

```bash
npx skills add allenli178/yuyan-skills --skill mindspore -g -a claude-code -y
```

**关于 5 个子技能**：`mindspore-model-development`、`mindspore-data-processing`、`mindspore-custom-operator`、`mindspore-torch-migration`、`mindspore-performance-tuning` 都**随主技能 `mindspore` 一起安装**（位于安装目录的 `skills/` 下），GitHub 源不会单独发现它们。需要单独安装子技能时，用**本地路径源**：

```bash
# 先克隆仓库，再按名字或通配选中子技能
git clone https://github.com/allenli178/yuyan-skills.git
npx skills add ./yuyan-skills --skill 'mindspore-*'
npx skills add ./yuyan-skills --skill mindspore-data-processing
```

- 固定版本（需仓库先打 tag）：`npx skills add allenli178/yuyan-skills@v1.2.0 --skill mindspore`；也可写完整 40 位 commit sha，短 sha 会被当作技能名而匹配失败。
- 安装后核对：`npx skills list` 查看已装技能；项目内会生成 `skills-lock.json`，`npx skills check` 可检查上游更新或本地改动。

Learn more about the CLI usage at [skills](https://github.com/vercel-labs/skills).

## 目录结构

### 1. fastmcp-mcp-builder

MCP 服务器构建工具，提供了多个示例和参考文档，帮助开发者使用fastmcp快速构建高质量的 MCP 服务器。

- **examples/**: 包含多个 MCP 服务器实现示例
  - `advanced_mcp/`: 高级 MCP 服务器实现
  - `api_integration_example/`: API 集成示例
  - `class_based_tools_example/`: 基于类的工具示例
  - `dependency_injection_example/`: 依赖注入示例
  - `simple_mcp/`: 简单 MCP 服务器实现
  - `evaluation_example.xml`: 评估示例
  - `naming_conventions.md`: 命名约定
  - `thread_pool_guide.md`: 线程池使用指南

- **references/**: 参考文档
  - `best_practices.md`: 最佳实践
  - `server_implementation.md`: 服务器实现指南

- **SKILL.md**: 技能说明文档

### 2. tech-evaluator

技术评估工具集合，提供多种技能模块，用于评估和分析各种技术相关内容。

- **references/**: 参考文档
  - `evaluation-dimensions.md`: 评估维度

- **skills/**: 技能模块
  - `community-analyzer/`: 社区分析器
  - `doc-reader/`: 文档阅读器
  - `github-researcher/`: GitHub 研究器
  - `report-writer/`: 报告生成器
  - `requirement-parser/`: 需求解析器

- **SKILL.md**: 技能说明文档

### 3. mindspore

MindSpore（昇思）开发技能集合，涵盖模型开发与训练、数据处理、Ascend C 自定义算子、PyTorch 迁移、性能调优与分布式训练，内容以 MindSpore 2.11.0 官方文档为准。

- **references/**: 参考文档
  - `environment-and-versions.md`: 安装方式、版本配套、环境变量与冒烟验证
  - `graph-mode-constraints.md`: 图模式与 `construct` 写法约束
  - `doc-sources.md`: 官方资料索引、已核对记录与待核实清单

- **skills/**: 技能模块
  - `model-development/`: 模型开发与训练（网络、训练闭环、评估、ckpt、MINDIR/Lite 导出）
  - `data-processing/`: 数据处理（数据集加载、transform、sampler、batch 组装、数据侧性能）
  - `custom-operator/`: Ascend C 自定义算子（msopgen、ops.Custom、CustomOpBuilder、编译部署与调试）
  - `torch-migration/`: PyTorch → MindSpore 迁移（API 映射、训练循环改写、权重转换、数值对齐）
  - `performance-tuning/`: 性能调优与分布式（图模式、混合精度、Profiler、并行策略）

- **SKILL.md**: 技能说明文档（总入口与子技能路由）

- **examples/**: 可运行示例（每个子目录自带 `requirements.txt` 与一行运行命令，合成数据、CPU 可跑）
  - `quickstart-train/`: 最小训练工程（`dataset.py` + `train.py`），自动降级 CPU，验证环境与 2.11 写法
  - `data-pipeline/`: 数据加载、变换、采样器、分片覆盖校验、batch 与吞吐测量（`pipeline.py`）
  - `custom-ops/`: `ops.Custom(pyfunc)` 前向与梯度校验，`--mode aot` 打印 Ascend C 完整步骤（`custom_op_demo.py`）
  - `torch-migrate/`: 结构/逐层/单步 loss/权重回灌四段对齐，`torch` 可选对拍（`migrate_linear.py`）
  - `perf-tuning/`: 基线 step time 与吞吐、`jit_level=O0/O1` 对比、AMP/Profiler/多卡命令开关（`bench.py`）

- **版本基线**: MindSpore 2.11.0（CANN 9.0.x/9.1.x/9.2.x，Python 3.10-3.12）

### 4. cpui

CPUI（DEEIX-AI/cpui）原生 Rust 桌面 GUI 框架开发技能，采用**单一技能结构**（不设 `skills/` 子技能目录）：顶层 `SKILL.md` 负责标准流程、意图识别与主题索引，`references/` 按主题承载完整工作流、代码模板与核实记录。内容覆盖应用骨架与立即模式帧模型、组件表单、布局、主题国际化、数据集合、弹层动作、桌面集成、自绘与无障碍、测试、打包分发与性能，以 CPUI 0.4.3 官方指南、crates.io 元数据与仓库 `v0.4.3` tag 源码为准（2026-12-25 完成第一轮签名复核，仅余 1 项真实 Linux 桌面实测，见 cpui/references/doc-sources.md）。

- **SKILL.md**: 单一技能入口（执行流程、10 个主题的索引表、通用约定、组合场景与自检清单）

- **CHANGELOG.md**: 技能包变更记录（1.0.0 首版，含单一技能结构调整与两层验证/签名修正记录）

- **references/**: 参考文档（共 13 篇）
  - 共享参考：
    - `core-concepts.md`: 帧模型、App/Ui/Response、状态所有权、组件身份与核心原则
    - `ecosystem-and-versioning.md`: 版本基线、crate 生态、feature、平台矩阵与 0.x 版本策略
    - `doc-sources.md`: 官方资料索引、已核对记录与待核实清单
  - 主题参考（由主题工作流与深度速查合并）：
    - `app-fundamentals.md`: 应用骨架、App::ui/run/Options、更新模型、状态归属、后台线程与 Waker
    - `widgets-forms.md`: 40+ 组件、Response 交互结果、值绑定、表单校验与富文本
    - `layout.md`: row/column/flow/grid/scroll、尺寸间距对齐、溢出与滚动
    - `theme-i18n.md`: Theme/Style 令牌、深浅色、字体密度动效、Fluent 国际化
    - `data-collections.md`: key 身份、虚拟列表、表格、树、筛选、排序与拖放
    - `overlays-actions.md`: 对话框/菜单/气泡/Toast/Tooltip、actions! 与 Keymap 快捷键
    - `windows-desktop.md`: 多窗口、后台驻留、文件对话框/剪贴板/拖放、cpui-desktop 与 cpui-notify
    - `custom-ui.md`: Widget trait、canvas/Painter 自绘、动画、组件本地状态与无障碍
    - `testing.md`: cpui-test Harness、模拟输入、虚拟时钟、快照与 Offscreen
    - `delivery.md`: cargo-packager、签名公证、Linux/macOS/Windows 打包、iOS/Android 工程、性能与升级

- **版本基线**: CPUI 0.4.3（Rust ≥ 1.89，edition 2024；macOS 13+/Windows 10+/Linux glibc 2.28+ 已验证，iOS 16+/Android 8 实验性）

## License

Skills and the scripts in this repository are [MIT](LICENSE.md) licensed.

Vendored skills from external repositories retain their original licenses - see each skill directory for details.
