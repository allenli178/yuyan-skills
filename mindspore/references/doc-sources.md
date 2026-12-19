# 官方资料索引与核实记录

本文件解决两个问题：**内容从哪来**、**哪些还需要核实**。所有子技能中出现的 `⚠️ 待核实` 都必须在此登记。

## 1. 文档入口（版本路径可替换）

MindSpore 官网文档路径形如 `https://www.mindspore.cn/docs/zh-CN/<版本>/...`，`<版本>` 可填 `stable`、`r2.4.1` 等。下表用 `stable` 表示"当前稳定版"，写作时对应 2.x。

| 主题 | 地址 |
|---|---|
| 安装与版本配套 | https://www.mindspore.cn/install |
| API 总索引 | https://www.mindspore.cn/docs/zh-CN/stable/api_python/index.html |
| 快速入门（训练闭环） | https://www.mindspore.cn/tutorials/zh-CN/stable/beginner/quick_start.html |
| 模型迁移指南总览 | https://www.mindspore.cn/docs/zh-CN/stable/migration_guide/overview.html |
| PyTorch 与 MindSpore API 映射表 | https://www.mindspore.cn/docs/zh-CN/stable/note/api_mapping/pytorch_api_mapping.html |
| 自定义算子（总览） | https://www.mindspore.cn/docs/zh-CN/stable/model_train/custom_program/operation/op_custom.html |
| AOT 自定义算子（Ascend C，昇腾） | https://www.mindspore.cn/docs/zh-CN/stable/model_train/custom_program/operation/op_custom_ascendc.html |
| AOT 自定义算子（CPU/GPU） | https://www.mindspore.cn/docs/zh-CN/stable/model_train/custom_program/operation/op_custom_aot.html |
| 自定义算子注册与反向 | https://www.mindspore.cn/docs/zh-CN/stable/model_train/custom_program/operation/op_custom_adv.html |
| 数据并行 | https://www.mindspore.cn/docs/zh-CN/stable/model_train/parallel/data_parallel.html |
| 分布式启动（msrun） | https://www.mindspore.cn/docs/zh-CN/stable/model_train/parallel/msrun_launcher.html |
| 重计算 | https://www.mindspore.cn/docs/zh-CN/stable/model_train/parallel/recompute.html |
| Ascend 性能调优 / Profiler | https://www.mindspore.cn/docs/zh-CN/stable/model_train/optimize/profiler.html |
| 图算融合 | https://www.mindspore.cn/docs/zh-CN/stable/model_train/optimize/graph_fusion_engine.html |
| 多级编译（O0/O1/O2 设计说明） | https://www.mindspore.cn/docs/zh-CN/stable/design/multi_level_compilation.html |
| API：`mindspore.ops.Custom` | https://www.mindspore.cn/docs/zh-CN/stable/api_python/ops/mindspore.ops.Custom.html |
| API：`mindspore.amp.auto_mixed_precision` | https://www.mindspore.cn/docs/zh-CN/stable/api_python/amp/mindspore.amp.auto_mixed_precision.html |
| API：`mindspore.amp.build_train_network` | https://www.mindspore.cn/docs/zh-CN/stable/api_python/amp/mindspore.amp.build_train_network.html |
| API：`mindspore.set_auto_parallel_context` | https://www.mindspore.cn/docs/zh-CN/stable/api_python/mindspore/mindspore.set_auto_parallel_context.html |
| API：`mindspore.set_context` | https://www.mindspore.cn/docs/zh-CN/stable/api_python/mindspore/mindspore.set_context.html |
| API：`mindspore.train.Model` | https://www.mindspore.cn/docs/zh-CN/stable/api_python/train/mindspore.train.Model.html |

**CANN / 昇腾侧**

| 主题 | 地址 |
|---|---|
| msOpGen 创建算子工程 | https://www.hiascend.cn/document/detail/zh/canncommercial/800/devaids/opdev/optool/atlasopdev_16_0021.html |
| Ascend C 算子开发指南 | https://www.hiascend.com/document/detail/zh/canncommercial/800/operatordev/Ascendcopdevg/ |
| Ascend C 算子样例（AddCustom） | https://gitee.com/ascend/samples/tree/master/operator/ascendc |
| MindSpore Ascend C 自定义算子样例工程 | https://gitee.com/mindspore/mindspore/tree/v2.4.1/tests/st/graph_kernel/custom/custom_ascendc |

## 2. 已核对条目（写作时逐条查过原文）

核对时间：2026-12-19；核对对象为 r2.2 / r2.4.0 / r2.4.1 文档页。

| 结论 | 来源 |
|---|---|
| `ops.Custom(func, bprop=None, out_dtype=None, func_type='hybrid', out_shape=None, reg_info=None)`；`func_type` 取值 `hybrid/akg/tbe/aot/pyfunc/julia/aicpu` | r2.2 `mindspore.ops.Custom` |
| `auto_mixed_precision(network, amp_level='O0', dtype=mstype.float16)`，`amp_level` 取 `O0~O3`，白/黑名单机制 | r2.2 `mindspore.amp.auto_mixed_precision` |
| `amp.build_train_network(network, optimizer, loss_fn=None, level='O0', boost_level='O0', **kwargs)`，loss scale 由 `loss_scale_manager` 传入 | r2.4.1 `mindspore.amp.build_train_network` |
| `set_auto_parallel_context` 的 `parallel_mode` 取 `stand_alone/data_parallel/hybrid_parallel/semi_auto_parallel/auto_parallel`；`search_mode` 取 `recursive_programming/dynamic_programming/sharding_propagation` | r2.2 `mindspore.set_auto_parallel_context` |
| `set_context` 支持 `jit_config`、`memory_optimize_level`（O0/O1）、`memory_offload`（ON/OFF）、`ascend_config`（含 `precision_mode`） | r2.4.1 `mindspore.set_context` |
| `jit_level` 取 `O0/O1/O2`：O0 逐算子执行、O1 常用优化+自动算子融合、O2 图下沉 | r2.5 `mindspore.set_context`、`design/multi_level_compilation` |
| `nn.BatchNorm2d(num_features, eps=1e-5, momentum=0.9, ...)`，滑动统计更新为 `moving = moving*momentum + batch*(1-momentum)` | r2.4.1 `mindspore.nn.BatchNorm2d` |
| `Model.train(epoch, train_dataset, callbacks=None, dataset_sink_mode=False, sink_size=-1, initial_epoch=0)` | r2.4.1 `mindspore.train.Model` |
| 数据并行：`init()` + `set_auto_parallel_context(parallel_mode=ParallelMode.DATA_PARALLEL, gradients_mean=True)` + 数据集 `num_shards/shard_id` + `nn.DistributedGradReducer` | r2.4.0 数据并行 |
| `msrun --worker_num=8 --local_worker_num=8 --master_port=8118 --log_dir=msrun_log --join=True --cluster_time_out=300 net.py` | r2.4.0/r2.5 msrun 启动 |
| `ms.Profiler(output_path=...)`、`start()`/`stop()`/`analyse()`、`Profiler.offline_analyse(path=...)`、`DynamicProfilerMonitor` | r2.4.10 性能调优（Profiler） |
| Ascend C AOT：`ops.Custom(func="AddCustom", func_type="aot", reg_info=CustomRegOp(...))`，requires MindSpore ≥ 2.3.0；`custom_compiler` 编译参数 `--op_host_path/--op_kernel_path/--vendor_name/--ascend_cann_package_path` | r2.4.1 AOT 自定义算子（Ascend） |
| `msopgen gen -i {*.json} -f {framework} -c {Compute Resource} -lan cpp -out {Output Path}` | CANN 8.0.0 msOpGen 创建算子工程 |
| 快速入门写法：`value_and_grad(forward_fn, None, optimizer.parameters, has_aux=True)` + `optimizer(grads)`；`save_checkpoint`/`load_checkpoint`/`load_param_into_net` | r2.2 快速入门 |

## 3. 待核实清单

| # | 条目 | 出现位置 | 核实方式 |
|---|---|---|---|
| 1 | MindSpore 2.x 各小版本与 CANN 的配套区间 | `references/environment-and-versions.md` | 官网安装页版本配套表 |
| 2 | `msopgen gen -f` 的 framework 取值（MindSpore 应为 `ms`）在不同 CANN 版本是否一致 | `skills/custom-operator/references/ascendc-workflow.md` | CANN msOpGen 文档参数表 + 实测 |
| 3 | `MS_ASCEND_CHECK_OVERFLOW_MODE` 的合法取值与生效版本 | `skills/performance-tuning/references/graph-and-mixed-precision.md` | 昇腾精度调优文档 |
| 4 | `jit_level=O1` 对动态 shape 的支持边界 | `references/graph-mode-constraints.md` | 多级编译文档 + 实测 |
| 5 | JIT Fallback 对"依赖 Tensor 数值的 `if`"的支持范围；`jit_syntax_level` 取值 | `references/graph-mode-constraints.md` | 静态图语法支持文档 |
| 6 | `custom_compiler` 在 2.11 的参数是否与 2.4 一致 | `skills/custom-operator/references/ascendc-workflow.md` | 最新版 AOT 文档 |
| 7 | `mindconverter`（PyTorch 脚本半自动转换工具）在 2.x 是否仍维护 | `skills/torch-migration/SKILL.md` | MindSpore Dev Toolkit 文档 |
| 8 | `Model.train(dataset_sink_mode=True)` 与动态 shape / 可变 batch 的组合限制 | `skills/performance-tuning/references/profiling-and-memory.md` | `Model.train` 文档 + 实测 |
| 9 | `ms.recompute(block, args)` 的起始版本；`Cell.recompute()` 与流水线并行的配合 | `skills/performance-tuning/references/profiling-and-memory.md` | `mindspore.recompute` API 页 |
| 10 | `ms.export` 的 `file_format="ONNX"` 支持范围 | `skills/model-development/references/inference-and-export.md` | `mindspore.export` API 页 |
| 11 | `ms.EarlyStopping` 是否为顶层导出 | `skills/model-development/references/training-and-evaluation.md` | `mindspore` 顶层 API 列表 |
| 12 | Ascend C AOT 与 `ops.Custom` API 文档中"aot 仅支持 GPU/CPU"表述的差异（能力后置到 2.3+） | `skills/custom-operator/SKILL.md` | 以 AOT(Ascend) 教程 + 实测为准 |

## 4. 内容更新约定

- 新增/修改事实性内容时，同步更新第 2 节（已核对）或第 3 节（待核实）。
- 引用 API 一律写成 2.x 形式，并尽量给出 `https://www.mindspore.cn/docs/zh-CN/stable/...` 可点击地址。
- 官方文档已明确写"实验性 API"的（如 `ops.Custom`），在使用建议中要保留该提示。
