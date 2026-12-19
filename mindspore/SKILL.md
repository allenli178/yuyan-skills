---
name: mindspore
description: MindSpore（昇思）2.11.0 开发总入口与子技能路由，包含五个子技能：mindspore-model-development（网络与训练闭环）、mindspore-data-processing（dataset 数据集加载、数据管道、sampler、数据增强、batch 组装）、mindspore-custom-operator（Ascend C 自定义算子、ops.Custom、msopgen）、mindspore-torch-migration（PyTorch 迁移、mindspore.mint）、mindspore-performance-tuning（图模式、混合精度、分布式并行、Profiler）。当用户提到 MindSpore、昇思、Ascend/NPU 训练、dataset 与数据管道、sampler、数据增强、CANN 自定义算子、msopgen、ops.Custom、torch 模型迁移昇腾、MindSpore 分布式并行或混合精度时使用。
version: 1.2.0
author: YuYan
license: MIT (完整条款见仓库根 LICENSE.md)
---

# MindSpore 2.11.0 开发技能

本技能是 MindSpore 相关任务的统一入口：先判定用户意图，再路由到对应的原子子技能（`skills/` 下），最后按子技能的工作流产出可运行的代码与验证方法。

## 1. 适用范围

**适用**

- 用 MindSpore 2.11.0（兼容 2.x 写法）编写训练/推理代码：`nn.Cell`、`value_and_grad`、`Model` 高阶接口、断点续训、导出 MINDIR / Lite 推理。
- 构建数据处理管道：数据集加载、变换增强、采样器、batch 组装、分布式分片与数据侧性能优化（`mindspore.dataset`）。
- 在昇腾（Ascend）平台上开发自定义算子：Ascend C kernel、算子原型 JSON、`msopgen` 工程、`ops.Custom` 调用、编译部署与报错定位。
- 把 PyTorch 模型/训练脚本迁移到 MindSpore：模块与 API 映射、训练循环改写、权重转换、数值对齐。
- 性能调优与分布式：图模式与 `jit_level`、图算融合、自动混合精度与 loss scale、Profiler 采集分析、内存优化、数据并行 / 半自动并行 / 自动并行、`msrun` 与 `mpirun` 启动。

**不适用（请转交其他技能）**

- 与 MindSpore 无关的通用 PyTorch/TensorFlow 开发问题。
- 仅需 MindSpore Lite 端侧集成、MindSpore Transformers（MindFormers）大模型套件的深度定制——本技能只给出入口级指引。
- CANN 驱动/固件安装、昇腾硬件故障诊断等基础设施问题。

## 2. 版本与环境基线

- 版本基线为 **MindSpore 2.11.0**（本文所有 API、命令与链接均以 r2.11.0 官方文档核对）。同一 API 在小版本间存在差异时，必须写明"自 x.y 起"或"x.y 起变更"。
- 昇腾配套 **CANN 9.0.x / 9.1.x / 9.2.x**，Python **3.10-3.12**，GCC 9.5.0-11.3.0。
- 默认后端为 **Ascend**，同时覆盖 GPU / CPU；涉及昇腾专属能力（Ascend C、HCCL、`device_context`）时会显式标注。
- 环境准备、版本配套、环境变量与安装校验见 [environment-and-versions.md](./references/environment-and-versions.md)。
- 无法从官方文档确认的 API、命令、参数，一律在文中用 **⚠️ 待核实** 标注，并在 [doc-sources.md](./references/doc-sources.md) 的待核实清单中登记，禁止臆造。

<a id="ver-diff"></a>

### 2.1 版本差异总表（2.11.0 相对 2.4/2.5）

**本节是整套技能唯一的"版本差异"真源**：各子技能与 references 只保留本技能必需的一句结论并链接回本节，不再重复展开。

2.11 做了一轮接口收敛：老接口大多保留但标注"将在后续版本中废弃"，图编译等级收敛为两级，自定义算子接口收窄。迁移旧代码或复现旧教程时按下表对照。

| 项 | 2.4/2.5 及更早 | 2.11.0 | 影响 |
|---|---|---|---|
| 上下文接口 | 全部塞进 `ms.set_context(...)` | `set_context` 整体弃用；拆分为 `ms.set_device()`、`ms.jit()`、`ms.runtime.set_memory()`、`ms.runtime.launch_blocking()`、`ms.set_deterministic()`、`ms.set_recursion_limit()`、`ms.device_context.*` | 新代码优先用新接口；旧写法仍可跑但会告警；逐参数替换清单见 [environment-and-versions.md](./references/environment-and-versions.md) 第 4 节 |
| 编译等级 | `jit_level` = `O0/O1/O2`（O2 图下沉） | `jit_level` 仅 `O0/O1`；`"O2"` 自 2.9.0 弃用；图下沉改由 `JitConfig(exc_mode="sink")` 控制 | 不要再用 `jit_level="O2"` |
| 静态图语法级别 | `set_context(jit_syntax_level=...)` | 用 `ms.jit(fullgraph=True/False)` 表达（`STRICT`/`LAX` 等价） | `JitConfig.jit_syntax_level` 仍可用 |
| `ops.Custom` | `Custom(func, bprop, out_dtype, func_type='hybrid', out_shape, reg_info)`；支持 `hybrid/akg/tbe/aot/pyfunc/julia/aicpu` | `Custom(func, out_shape=None, out_dtype=None, func_type='pyfunc', bprop=None, reg_info=None)`；`func_type` 仅 `aot`/`pyfunc`；`aot` 支持 Ascend/GPU/CPU | 按关键字传参，避免位置参数踩签名差异；旧取值是否仍兼容见 doc-sources 第 3 节 |
| Ascend C 接入 | 主要走 `ops.Custom` + `reg_info` | 仍走 `ops.Custom(func="算子名", func_type="aot")`，**无需 reg_info**；动态图推荐 `ops.CustomOpBuilder` | 动态图仅支持 Tensor 输入输出；C++ infer 时 `func="<infer.cc路径>:算子名"` |
| 混合精度等级 | `O0~O3` | `O0~O3` + 实验性 `auto`（算子级黑白名单 + promote） | `auto` 可能输出低精度，需手动转 dtype |
| 并行配置 | `set_auto_parallel_context` | 该接口弃用，推荐 `AutoParallel`；新增 `optimizer_level`、更多 pipeline scheduler | 新项目用 `AutoParallel(net, parallel_mode="semi_auto")`；`parallel_mode` 5 种取值不变 |
| Profiler | `ms.Profiler(output_path=...)` + `analyse()` | `ms.profiler.profile(...)` + `start()/step()/stop()`；`ms.Profiler` 弃用；离线解析 `ms.profiler.profiler.analyse()` | 可视化工具改为 MindStudio Insight |
| 图算融合 | `set_context(enable_graph_kernel=True)` | 该参数已不在 `set_context` 参数表；融合策略用环境变量 `MS_DEV_GRAPH_KERNEL_FLAGS` | 是否默认开启 ⚠️ 待核实 |
| 归一化/正则层 | `BatchNorm2d(momentum=0.9)`、`Dropout(keep_prob=)` | `Dropout` 已支持 `p`（丢弃率，与 PyTorch 同义）；`BatchNorm2d`/`Conv2d` 文档标注"2.9.0 之后将调整签名" | 显式传参与验证见 [api-mapping.md](./skills/torch-migration/references/api-mapping.md) |
| 模型导出 | `file_format` 支持 AIR/ONNX/MINDIR | AIR 已弃用将删除；仍支持 `ONNX`/`MINDIR`；`@ms.jit` 修饰的函数也可导出 MINDIR | MINDIR 不支持带字典属性的算子导出 |
| 训练高阶接口 | `Model.train` + `model.eval` 两段式 | 新增 `Model.fit(epoch, train_dataset, valid_dataset=None, valid_frequency=1, callbacks=None, dataset_sink_mode=False, valid_dataset_sink_mode=False, sink_size=-1, initial_epoch=0)` 做"边训练边推理" | `EarlyStopping` 的 `eval_loss` 监控只在 `fit()` 路径下记录 |
| 多卡启动 | `msrun --cluster_time_out` 默认 300 | 默认 **600** 秒；新增 `--tail_worker_log=<rank_id>`（配合 `--join=True` 只回显指定 worker 日志） | 显式写 300 更保守，便于快速失败 |
| 安装基线 | Python 3.9、CANN 8.x | Python **3.10-3.12**、GCC 9.5.0-11.3.0（优选 9.5.0）、CANN **9.0.x/9.1.x/9.2.x** | CANN 9.x 环境变量脚本在 `${LOCAL_ASCEND}/cann/set_env.sh`；`run_check` 前先 `set_device` |
| 迁移路径 | 手工对照映射表 | 新增 `mindspore.mint`（PyTorch-like API），官方映射表大量条目指向 mint；迁移指南移到 `tutorials/zh-CN/r2.11.0/model_migration/` | 能对上的优先用 mint，缺的再回退 `nn`/`ops` |
| 数据处理 | 教程分散在 `docs/.../dataset` | 明确分 **Pipeline 模式**（并发流水线，训练用）与 **轻量化模式**（单样本直接调用变换，调试/推理用） | 常用 `dataset` API 无破坏性变更，旧写法可直接用 |
| 文档与源码链接 | 教程在 `docs/zh-CN/<版本>/model_train/` 等；源码在 gitee | 教程改到 `tutorials/zh-CN/<版本>/` 下的 `custom_program/`、`parallel/`、`debug/`、`model_migration/`；源码改 atomgit | 旧 URL 会 404；Ascend C 教程与用例目录同步变更 |

**逐项细节（收敛自各子技能原文，避免遗漏）**

1. **`ms.jit` 签名**：`jit(function=None, *, capture_mode='ast', jit_level='O0', dynamic=0, fullgraph=False, backend='', **options)`；`capture_mode` 取 `ast/bytecode/trace`；`jit_level` 仅 `O0/O1` 且仅在 `ms_backend` 下生效；`backend="GE"` 自 2.9.0 弃用，`infer_boost` 自 2.10.0 弃用。`JitConfig` 现为 `JitConfig(jit_level="", exc_mode="auto", jit_syntax_level="", debug_level="RELEASE", infer_boost="off", **kwargs)`，`exc_mode` 取 `auto/sink/no_sink`（`sink` 仅昇腾）。
2. **精度模式入口**：`set_context(ascend_config={"precision_mode": ...})` 已标注弃用，新入口为 `ms.device_context.ascend.op_precision.precision_mode(...)`；r2.11 的 `set_context` API 页仍写该参数默认 `"force_fp16"`，与新入口默认值是否一致存疑。
   > ⚠️ 待核实：`precision_mode` 在新旧入口下的默认值（`force_fp16` vs `must_keep_origin_dtype`），doc-sources #38。
3. **编译缓存与存图**：`enable_compile_cache`/`compile_cache_path`/`save_graphs`/`save_graphs_path` 仍可用但官方建议改用环境变量 `MS_COMPILER_CACHE_ENABLE`、`MS_COMPILER_CACHE_PATH`、`MS_DEV_SAVE_GRAPHS`、`MS_DEV_SAVE_GRAPHS_PATH`。
4. **内存参数**：迁到 `ms.runtime.set_memory(init_size="2GB", increase_size="2GB", max_size="1024GB", optimize_level="O0", huge_page_reserve_size="0GB")`；`memory_optimize_level`/`max_device_memory`/`mempool_block_size` 仍可用但已弃用。
5. **`amp` 的 `auto` 等级**：`auto_whitelist` 转低精度、`auto_blacklist` 保 fp32、`promote_list` 提升到输入中最高浮点精度、其余沿用输入类型；Cell 上 `to_float` 优先于 `auto`；`Model`/`build_train_network` 训练已转换网络时须把 `amp_level`/`level` 设为 `O0` 避免重复转换。
6. **并行新增项**：`AutoParallel(network, parallel_mode="semi_auto")` 支持链式 `dataset_strategy`、`comm_fusion`、`enable_gradients_mean`、`enable_fp32_communication`、`hsdp`、`pipeline`、`save/load_param_strategy_file`；`parallel_optimizer_config.optimizer_level` 取 `level1`（切权重+优化器状态）/`level2`（再切梯度）/`level3`（反向前 allgather 权重）；`pipeline_scheduler` 支持 `gpipe/1f1b/seqpipe/seqvpp/seqsmartvpp/zero_bubble_v`。
7. **Profiler 细节**：`mindspore.profiler.profile(activities, with_stack, profile_memory, data_process, parallel_strategy, start_profile, hbm_ddr, pcie, sync_enable, record_shapes, schedule, on_trace_ready, experimental_config)`；配合 `schedule` 与 `step()` 做区间采集；`DynamicProfilerMonitor(cfg_path, output_path)` 与 `MS_PROFILER_OPTIONS`、mstx 为不改脚本的替代方案。
8. **`EarlyStopping` 类路径**：`mindspore.train.EarlyStopping(monitor='eval_loss', min_delta=0, patience=0, verbose=False, mode='auto', baseline=None, restore_best_weights=False)`；`monitor` 支持 `'loss'`、`'eval_loss'` 及 `Model` 的 metric 名，`train()` 路径下请用 `'loss'`。
9. **Ascend C 相关路径**：教程 `tutorials/zh-CN/r2.11.0/custom_program/operation/op_custom_ascendc.html`；用例目录 `atomgit.com/mindspore/mindspore/tree/v2.11.0/tests/st/custom/ops_custom/ascendc`；自研算子用 `custom_compiler` 离线编译部署，参数见 [ascendc-workflow.md](./skills/custom-operator/references/ascendc-workflow.md)。
10. **昇腾侧 `jit_level` 选择**：自定义算子官方样例使用 `ms.jit(jit_level="O0")`，避免优化阶段与自定义算子的 IR 定义冲突；`jit_level` 只有 `O0`/`O1`，不存在 `"O2"`。

> 上述变化同时意味着：**网上大量 2.4/2.5 教程不能直接照抄**。遇到示例与本文冲突时，以 r2.11.0 文档为准，并在结论里说明版本前提。


## 3. 意图识别与子技能路由

按下表判定主意图；一个问题可能命中多个子技能，按"主意图先行、关联技能补充"的顺序处理。

| 用户意图 / 关键词 | 子技能 | 入口 | 典型交付物 |
|---|---|---|---|
| 写训练脚本、定义网络、训练/评估/推理、保存加载 ckpt、导出 MINDIR | `mindspore-model-development` | [skills/model-development/SKILL.md](./skills/model-development/SKILL.md) | 可运行的 `train.py`、ckpt 读写与导出命令 |
| 搭数据管道、写 Dataset/GeneratorDataset、数据增强、采样器、batch 组装、多卡分片、数据加载慢 | `mindspore-data-processing` | [skills/data-processing/SKILL.md](./skills/data-processing/SKILL.md) | 可运行的 `create_dataset()`、变换/采样配置、数据侧吞吐结论 |
| 内置算子不够用、写 Ascend C kernel、`msopgen`、算子原型 JSON、`ops.Custom`、自定义算子报错 | `mindspore-custom-operator` | [skills/custom-operator/SKILL.md](./skills/custom-operator/SKILL.md) | 算子工程骨架、kernel/host 实现、编译部署与调用代码、排错结论 |
| 从 PyTorch 迁移、torch 代码改写、`torch.nn` 对应什么、权重转换、精度对不齐 | `mindspore-torch-migration` | [skills/torch-migration/SKILL.md](./skills/torch-migration/SKILL.md) | 逐模块改写方案、API 映射表、权重转换脚本、数值对齐报告 |
| 训练慢、吞吐低、显存/内存不够、多卡跑不起来、混合精度、图模式、Profiler、并行策略 | `mindspore-performance-tuning` | [skills/performance-tuning/SKILL.md](./skills/performance-tuning/SKILL.md) | 瓶颈定位结论、调优参数组合、并行改造代码、启动命令 |

**快速判定规则**

1. 出现 `torch`/`pytorch` 且目标是 MindSpore → 迁移技能；若同时要求提速，迁移完成后再进性能技能。
2. 出现"算子""kernel""Ascend C""msopgen" → 自定义算子技能。
3. 只涉及"数据集/DataLoader/数据增强/sampler/batch 组装/数据加载慢" → 数据处理技能。
4. 只描述"模型 + 训练流程"→ 模型开发技能。
5. 已能跑通但"慢/爆内存/多卡异常" → 性能调优技能。
6. 从零建项目时，先用模型开发技能跑通单卡单 step，再按需叠加数据处理/算子/迁移/性能技能。

## 4. 跨子技能通用约定

1. **先确认环境再写代码**：先确认 MindSpore 版本、`device_target`、CANN 版本（昇腾）；不确定时给出 `python -c "import mindspore;print(mindspore.__version__)"` 之类的自查命令。
2. **上下文接口按 2.11 写法**：设备用 `ms.set_device("Ascend", 0)`，执行模式仍用 `ms.set_context(mode=ms.GRAPH_MODE)`，编译等级用 `ms.jit(jit_level="O0"/"O1")`；不要写 1.x 的 `context.set_context`、`TensorAdd` 等旧接口。`set_context` 的其余参数（内存、同步、精度模式、编译选项）在 2.11 已给出新入口，见 [environment-and-versions.md](./references/environment-and-versions.md) 第 4 节。
3. **`O2` 的写法约定**：全文凡是"混合精度等级"的 `O2`，一律写成 `amp_level="O2"`（`build_train_network` 写 `level="O2"`，`Model` 写 `amp_level="O2"`）；`jit_level` 自 2.11 起只有 `O0`/`O1`，`"O2"` 已弃用，出现"无 O2"的表述时都指编译等级。
4. **图模式约束优先**：任何在 `construct` 内使用 NumPy、Python 打印、依赖 Tensor 数值的分支、in-place 修改的写法都有风险，统一按 [graph-mode-constraints.md](./references/graph-mode-constraints.md) 校验。
5. **代码必须可运行**：给完整可复制片段时，包含 import、context 设置、形状/数据类型假设；伪代码要显式标注。
6. **区分三种正确性**：能跑通（不报错）、数值正确（与参考实现对齐）、性能达标（有 profiling 数据）。不要把"能跑"当成"正确"。
7. **标注不确定项**：`⚠️ 待核实` + 说明"需查哪一版文档的哪一节"，而不是给一个看似确定的答案。
8. **最小改动**：迁移或调优时优先改配置与调用方式，不要一上来重写网络结构。

## 5. 共享参考（跨子技能复用）

| 参考 | 用途 |
|---|---|
| [environment-and-versions.md](./references/environment-and-versions.md) | 安装方式、版本配套、环境变量、冒烟验证、常见安装报错 |
| [graph-mode-constraints.md](./references/graph-mode-constraints.md) | 图模式 / PyNative 差异、`construct` 写法禁忌、`@ms.jit` 用法 |
| [doc-sources.md](./references/doc-sources.md) | 官方文档/样例索引，以及全局"待核实"清单 |
| [dynamic-shape.md](./references/dynamic-shape.md) | 动态 shape 全链路：数据侧可变 batch → `jit(dynamic=1)` → 导出 → Lite |
| [skills/data-processing/SKILL.md](./skills/data-processing/SKILL.md) | 数据加载、transform、sampler、batch 组装、数据侧性能与多卡分片 |
| [skills/torch-migration/references/api-mapping.md](./skills/torch-migration/references/api-mapping.md) | PyTorch ↔ MindSpore API 映射总表（迁移与日常开发均可查） |
| [examples/](./examples/) | 可运行示例总索引：每个子目录自带依赖清单与一行运行命令 |
| [examples/quickstart-train/](./examples/quickstart-train/) | 最小训练工程（model-development）：合成数据，无昇腾时自动降级 CPU |
| [examples/data-pipeline/](./examples/data-pipeline/) | 最小数据管道（data-processing）：加载、变换、采样器、分片、batch、吞吐 |
| [examples/custom-ops/](./examples/custom-ops/) | 最小自定义算子（custom-operator）：CPU 用 pyfunc 验证语义/梯度，`--mode aot` 打印 Ascend C 步骤 |
| [examples/torch-migrate/](./examples/torch-migrate/) | 最小迁移验收（torch-migration）：结构/逐层/单步 loss/权重回灌四段对齐 |
| [examples/perf-tuning/](./examples/perf-tuning/) | 最小性能基准（performance-tuning）：基线 step time、`jit_level` 对比、AMP/Profiler/多卡开关 |

## 6. 典型组合场景

**场景 A：PyTorch 模型迁到昇腾并提速**

1. `torch-migration`：模块/API 映射 → 训练循环改写 → 权重转换 → 单步数值对齐。
2. `data-processing`：数据管道与多卡分片（可复用原 DataLoader 的切分语义）。
3. `model-development`：ckpt 管理、导出与训练闭环。
4. `performance-tuning`：图模式 + 混合精度 → Profiler 定位 → 多卡并行。

**场景 B：内置算子性能不满足，需要自定义算子**

1. `model-development`：先用等价算子组合跑通基线并记录耗时。
2. `custom-operator`：Ascend C 算子开发 → 编译部署 → `ops.Custom` 接入。
3. `performance-tuning`：对比自定义算子与基线耗时，确认收益再推广。

**场景 C：从零搭一个 MindSpore 训练工程**

1. `model-development`：Cell + dataset + 单 step 训练闭环。
2. 按需接入 `performance-tuning`（单机多卡 → 混合精度 → 图下沉）。

## 7. 回答与交付规范

输出按以下结构组织，避免只贴代码不给验证方式：

1. **结论先行**：用 1~3 句说明推荐做法与关键风险。
2. **前置条件**：MindSpore/CANN 版本、`device_target`、依赖包。
3. **代码/命令**：可直接复制，含必要的 import 与 context 配置。
4. **验证方式**：如何确认跑通、如何确认数值/性能达标（具体命令或断言）。
5. **待核实项**：列出文中 `⚠️ 待核实` 的条目及核实途径。

## 8. 自检清单

- [ ] 意图已路由到正确的子技能，并加载了该子技能的 SKILL.md。
- [ ] 所有 API 均为 2.x（基线 2.11.0）写法，未混入 1.x 接口。
- [ ] 代码片段包含 context 设置与形状/数据类型说明。
- [ ] 已给出验证方式（跑通 / 数值 / 性能至少覆盖其一）。
- [ ] 不确定内容已标注 `⚠️ 待核实` 并登记到 doc-sources.md。
- [ ] 未改动仓库既有技能目录（`fastmcp-mcp-builder`、`tech-evaluator`）。
