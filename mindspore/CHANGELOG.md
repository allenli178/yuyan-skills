# 变更记录（mindspore 技能）

本文件记录 `mindspore/` 技能包的版本变更。约定：

- 版本号对应**技能包版本**，并在条目里注明对齐的 MindSpore 官方文档版本。
- 每次改动按 `适配 / API 变化 / 新增 / 修改 / 待核实` 分类追加，新的写在最上面。
- 待核实项用 doc-sources 的编号引用（`#n`），便于回溯；已解决的条目要写明结论并同步移到 [doc-sources.md](./references/doc-sources.md) 第 2 节。
- 每条变更尽量给出"改了什么 + 为什么 + 涉及文件"，不接受只写"优化文档"。

## 1.2.0 — 2026-12-19（对齐 MindSpore 2.11.0，示例补齐）

### 适配

- 无 API 变化：本版只补示例与入口，技能包与 MindSpore 2.11.0 的对应关系不变。

### 新增

- `examples/data-pipeline/`：最小数据管道示例（`pipeline.py` + `requirements.txt`）。覆盖 `GeneratorDataset` → `map` 变换 → Random/Weighted/Subset 采样器 → `num_shards` 分片覆盖校验 → `batch` → 吞吐测量；数据源多返回 `index` 列，用于断言「各分片并集 = 全集且无重复」，无需真多卡。
- `examples/custom-ops/`：最小自定义算子示例（`custom_op_demo.py` + `requirements.txt`）。默认 `ops.Custom(func_type="pyfunc")` 在 CPU 上验证前向与 `bprop` 梯度；`--mode aot` 只打印 Ascend C 路线步骤（算子原型 JSON、`msopgen gen`、`build.sh`/`.run`、`ASCEND_CUSTOM_OPP_PATH`、`ops.Custom(func_type="aot")` + `jit_level="O0"`），无昇腾环境不报错。
- `examples/torch-migrate/`：最小迁移验收示例（`migrate_linear.py` + `requirements.txt`）。结构映射（`Linear→Dense`、torch 序号键名 → 参数名）、逐层 logits 与单步 loss 对齐（numpy 参照兜底，装了 torch 再对拍）、state_dict → ckpt → `load_param_into_net` 无残留校验，末尾打印语义差异清单。
- `examples/perf-tuning/`：最小性能基准（`bench.py` + `requirements.txt`）。warmup 后统计 step time 与吞吐、`jit_level=O0/O1` 单变量对比；`--amp`/`--profile`/`--multi-card` 为能力探测开关，不支持时只打印该做什么。

### 修改

- `examples/README.md`：索引扩到 5 个示例（覆盖内容、运行命令、CPU/昇腾需求），补各示例的参数用法、设备降级规则与常见问题。
- 主 SKILL §5 共享参考表：把示例入口从 1 行扩为「总索引 + 4 个子技能示例」共 6 行，按子技能标注用途。
- 仓库根 README 的 mindspore 小节：`examples/` 条目展开为 5 个示例的一句话说明。
- 6 个 SKILL.md 的 `version` 统一升到 **1.2.0**，与本条记录对齐。

### 待核实

- 本轮未新增待核实项；doc-sources 第 3 节仍为 39 条，按 A/B/C 三类节奏推进。

---

## 1.1.0 — 2026-12-19（对齐 MindSpore 2.11.0）

### 适配

- 版本基线由 r2.2 ~ r2.5 统一到 **r2.11.0**：安装基线改为 Python 3.10-3.12、GCC 9.5.0-11.3.0、CANN 9.0.x/9.1.x/9.2.x；文档链接全部改指 `r2.11.0` 路径，教程域名从 `docs/...` 迁到 `tutorials/...`，源码链接从 gitee 迁到 atomgit。
- 版本差异说明收敛为单一真源：[SKILL.md](./SKILL.md) §2.1「版本差异总表」（17 行总表 + 10 条逐项细节 + `#ver-diff` 锚点），各子技能与 references 只保留一句结论并回链，避免同一事实散落 10 余处。

### API 变化（2.11.0 相对 2.4/2.5）

- **运行上下文**：`mindspore.set_context` 整体标注"将在后续版本中废弃"，拆分为 `ms.set_device()`、`ms.jit()`、`ms.runtime.set_memory()`、`ms.runtime.launch_blocking()`、`ms.set_deterministic()`、`ms.set_recursion_limit()`、`ms.device_context.*`；示例统一为 `ms.set_device()` + 函数级 `ms.jit(jit_level=...)`。
- **编译等级**：`jit_level` 取消 `O2`（自 2.9.0 弃用），只保留 `O0`/`O1`；整图下沉改由 `JitConfig(exc_mode="sink")` 表达；`jit_syntax_level` 由 `ms.jit(fullgraph=True/False)` 等价替代；编译缓存/存图改用 `MS_COMPILER_CACHE_ENABLE`/`MS_COMPILER_CACHE_PATH`/`MS_DEV_SAVE_GRAPHS(_PATH)`。
- **`ops.Custom`**：签名改为 `(func, out_shape, out_dtype, func_type='pyfunc', bprop, reg_info)`，`func_type` 仅 `aot`/`pyfunc`；`aot` 明确支持 Ascend/GPU/CPU；自研算子无需 `reg_info`；动态图推荐 `ops.CustomOpBuilder`。
- **混合精度**：`auto_mixed_precision` / `build_train_network` 的等级新增实验性 `auto`（白/黑名单 + promote 机制）；`precision_mode` 入口迁到 `ms.device_context.ascend.op_precision.precision_mode`。
- **并行**：`set_auto_parallel_context` 标注弃用，推荐 `AutoParallel`；新增 `parallel_optimizer_config.optimizer_level`（level1~3）与 `pipeline_scheduler`（`gpipe/1f1b/seqpipe/seqvpp/seqsmartvpp/zero_bubble_v`）；流水线参数表补齐 `pipeline_stages`/`pipeline_config`/`pipeline_result_broadcast`/`auto_pipeline`。
- **Profiler**：`ms.Profiler` → `mindspore.profiler.profile(...)` + `start/step/stop`；离线解析 `profiler.profiler.analyse`；可视化改 MindStudio Insight。
- **训练/导出**：新增 `Model.fit(...)`；`mindspore.train.EarlyStopping` 补充 `monitor/patience/restore_best_weights` 语义；`file_format="AIR"` 弃用，导出用 `MINDIR`/`ONNX`。
- **迁移**：官方映射表大量条目改指 `mindspore.mint.*`；新增「mint 路线 vs 原生路线」判据与 mint 训练闭环示例。
- **图算融合**：`set_context(enable_graph_kernel=True)` 已从参数表移除，融合策略改用 `MS_DEV_GRAPH_KERNEL_FLAGS`。
- **启动**：`msrun --cluster_time_out` 默认值 300 → **600** 秒，新增 `--tail_worker_log`。
- **数据处理**：明确分「Pipeline 模式」与「轻量化模式」；`dataset` 常用接口无破坏性变更。

### 新增

- 子技能 `skills/data-processing/`（数据加载、变换、采样、batch、多卡分片、缓存与数据侧性能），并把原 `model-development/references/data-pipeline.md` 内容迁入。
- 参考 `references/dynamic-shape.md`：数据侧可变 batch → `jit(dynamic=1)` → 导出 → Lite 全链路。
- 参考 `skills/performance-tuning/references/accuracy-debugging.md`：Dump 配置、产物读取、逐层比对、溢出定位。
- 参考 `skills/data-processing/references/transforms-cheatsheet.md`：vision / text / audio 各 10 个高频变换速查 + 组合模板。
- `skills/data-processing/references/data-pipeline.md` 增补 MindRecord 生成与回读（schema、`FileWriter`、`Dataset.save`/`*ToMR`、`MindDataset` 校验）。
- `references/environment-and-versions.md` 增补 Docker、源码编译、离线安装、多版本共存四类安装方式。
- 仓库根 `scripts/check_skill_docs.py`：frontmatter、代码围栏、表格列数、相对链接、待核实双向一致性校验。
- `examples/quickstart-train/`：最小可运行训练工程（`dataset.py` 合成数据、`train.py` 训练+评估+ckpt 校验、`requirements.txt`），默认 Ascend→GPU→CPU 自动降级，配 `examples/README.md`。

### 修改

- 主 SKILL 路由表新增数据处理入口，`description` 补 dataset/数据管道/sampler/数据增强 触发词；`model-development` 的 `description` 移除数据管道相关词，避免误路由。
- 全仓库 README 增补 mindspore 小节（定位、references、5 个子技能、版本基线）。
- 统一 `O2` 表述：混合精度等级一律写 `amp_level="O2"`，`jit_level` 不再有 `O2`。

### 待核实

- 新增 #34 MindRecord schema 类型全集与 `*ToMR` 构造参数；#35 CPU/GPU Dump 字段差异；#36 `pipeline_result_broadcast`/`auto_pipeline` 语义；#37 `mint.optim` 参数名与 lr scheduler；#38 `precision_mode` 新旧入口默认值冲突；#39 各类变换的参数默认值未逐条核对。
- 更新 #3（补 `JitConfig(exc_mode="sink")` 的应用方式）、#7、#17 的出现位置到新增的动态 shape 文档。
- 本轮未清理既有条目；#3/#5/#7 等仍按 doc-sources 第 3 节的分级节奏推进。

---

## 1.0.0 — 2026-12-19（首版，对齐 MindSpore 2.x）

- 新建主技能 `SKILL.md`：适用范围、意图路由、跨子技能约定、典型组合场景、交付规范与自检清单。
- 新建 4 个子技能：`model-development`、`custom-operator`、`torch-migration`、`performance-tuning`；每个子技能 2~3 份 references。
- 新建顶层 references：`environment-and-versions.md`、`graph-mode-constraints.md`、`doc-sources.md`（文档索引 + 核对记录 + 待核实清单）。
