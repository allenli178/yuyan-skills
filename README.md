# yuyan-skills

## 项目概述

yuyan-skills 是一个包含多种技能的集合。

## Installation

```bash
pnpx skills add allenli178/skills --skill='*'
```

or to install all of them globally:

```bash
pnpx skills add allenli178/skills --skill='*' -g
```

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

- **examples/**: 可运行示例
  - `quickstart-train/`: 最小训练工程（`dataset.py` + `train.py` + `requirements.txt`），合成数据、自动降级 CPU，一行命令验证环境与写法

- **版本基线**: MindSpore 2.11.0（CANN 9.0.x/9.1.x/9.2.x，Python 3.10-3.12）


## License

Skills and the scripts in this repository are [MIT](LICENSE.md) licensed.

Vendored skills from external repositories retain their original licenses - see each skill directory for details.
