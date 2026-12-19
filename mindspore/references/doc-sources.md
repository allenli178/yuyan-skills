# 官方资料索引与核实记录

本文件解决两个问题：**内容从哪来**、**哪些还需要核实**。所有子技能中出现的 `⚠️ 待核实` 都必须在此登记。

> 版本基线：**MindSpore 2.11.0**（2026-12 时点的最新正式版）。下表链接统一指向 `r2.11.0`；`stable` 路径当前同样解析到 2.11.0。旧版（r2.2/r2.4.x）链接仅在第 3 节说明差异时保留。

## 1. 文档入口（2.11.0）

MindSpore 官网文档路径形如 `https://www.mindspore.cn/docs/zh-CN/<版本>/...`，教程路径形如 `https://www.mindspore.cn/tutorials/zh-CN/<版本>/...`。

**2.11 起文档结构有调整**：API 页仍在 `docs/zh-CN/r2.11.0/api_python/`；原先挂在 `docs/.../model_train/`、`docs/.../migration_guide/` 下的教程改为 `tutorials/zh-CN/r2.11.0/` 下的 `custom_program/`、`parallel/`、`debug/`、`model_migration/` 等目录；源码链接由 gitee 改为 atomgit。

| 主题 | 地址 |
|---|---|
| 安装与版本配套 | https://www.mindspore.cn/install |
| API 总索引 | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/index.html |
| 快速入门（训练闭环） | https://www.mindspore.cn/tutorials/zh-CN/r2.11.0/beginner/quick_start.html |
| 保存与加载（ckpt / MindIR） | https://www.mindspore.cn/tutorials/zh-CN/r2.11.0/beginner/save_load.html |
| 模型迁移指南 | https://www.mindspore.cn/tutorials/zh-CN/r2.11.0/model_migration/model_migration.html |
| PyTorch 与 MindSpore API 映射表 | https://www.mindspore.cn/docs/zh-CN/r2.11.0/note/api_mapping/pytorch_api_mapping.html |
| mint（PyTorch-like）API 说明 | https://www.mindspore.cn/docs/zh-CN/r2.11.0/features/mint.html |
| 数据处理概述（Pipeline / 轻量化模式） | https://www.mindspore.cn/tutorials/zh-CN/r2.11.0/dataset/overview.html |
| 数据加载与采样（含各类 Sampler） | https://www.mindspore.cn/tutorials/zh-CN/r2.11.0/dataset/sampler.html |
| 数据处理性能优化 | https://www.mindspore.cn/tutorials/zh-CN/r2.11.0/dataset/optimize.html |
| 单节点数据缓存 | https://www.mindspore.cn/tutorials/zh-CN/r2.11.0/dataset/cache.html |
| 数据变换 API（vision/text/audio/transforms） | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/mindspore.dataset.transforms.html |
| API：`mindspore.dataset.GeneratorDataset` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/dataset/mindspore.dataset.GeneratorDataset.html |
| API：`mindspore.dataset.DatasetCache` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/dataset/mindspore.dataset.DatasetCache.html |
| MindRecord 格式转换（schema / FileWriter / `*ToMR`） | https://www.mindspore.cn/tutorials/zh-CN/r2.11.0/dataset/record.html |
| API：`mindspore.mindrecord`（FileWriter / FileReader / `*ToMR`） | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/mindspore.mindrecord.html |
| Dump 功能调试（配置项、产物、比对样例） | https://www.mindspore.cn/tutorials/zh-CN/r2.11.0/debug/dump.html |
| API：`mindspore.mint`（含 `mint.nn` / `mint.optim` / `mint.distributed`） | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/mindspore.mint.html |
| 自定义算子（总览） | https://www.mindspore.cn/tutorials/zh-CN/r2.11.0/custom_program/op_custom.html |
| AOT 自定义算子（Ascend C，昇腾） | https://www.mindspore.cn/tutorials/zh-CN/r2.11.0/custom_program/operation/op_custom_ascendc.html |
| AOT 自定义算子（CPU/GPU） | https://www.mindspore.cn/tutorials/zh-CN/r2.11.0/custom_program/operation/op_custom_aot.html |
| 自定义算子注册与反向 | https://www.mindspore.cn/tutorials/zh-CN/r2.11.0/custom_program/operation/op_custom_adv.html |
| 基于 CustomOpBuilder 的自定义算子（动态图） | https://www.mindspore.cn/tutorials/zh-CN/r2.11.0/custom_program/operation/op_customopbuilder.html |
| 数据并行 | https://www.mindspore.cn/tutorials/zh-CN/r2.11.0/parallel/data_parallel.html |
| 分布式启动（msrun） | https://www.mindspore.cn/tutorials/zh-CN/r2.11.0/parallel/msrun_launcher.html |
| 重计算 | https://www.mindspore.cn/tutorials/zh-CN/r2.11.0/parallel/recompute.html |
| Ascend 性能调优（Profiler） | https://www.mindspore.cn/tutorials/zh-CN/r2.11.0/debug/profiler.html |
| 环境变量清单 | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/env_var_list.html |
| API：`mindspore.set_device` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/mindspore/mindspore.set_device.html |
| API：`mindspore.set_context` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/mindspore/mindspore.set_context.html |
| API：`mindspore.jit` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/mindspore/mindspore.jit.html |
| API：`mindspore.JitConfig` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/mindspore/mindspore.JitConfig.html |
| API：`mindspore.runtime.set_memory` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/runtime/mindspore.runtime.set_memory.html |
| API：`mindspore.runtime.launch_blocking` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/runtime/mindspore.runtime.launch_blocking.html |
| API：`mindspore.device_context.ascend.op_precision.precision_mode` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/device_context/mindspore.device_context.ascend.op_precision.precision_mode.html |
| API：`mindspore.ops.Custom` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/ops/mindspore.ops.Custom.html |
| API：`mindspore.ops.CustomOpBuilder` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/ops/mindspore.ops.CustomOpBuilder.html |
| API：`mindspore.amp.auto_mixed_precision` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/amp/mindspore.amp.auto_mixed_precision.html |
| API：`mindspore.amp.build_train_network` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/amp/mindspore.amp.build_train_network.html |
| API：`mindspore.set_auto_parallel_context` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/mindspore/mindspore.set_auto_parallel_context.html |
| API：`mindspore.parallel.auto_parallel.AutoParallel` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/parallel/mindspore.parallel.auto_parallel.AutoParallel.html |
| API：`mindspore.train.Model` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/train/mindspore.train.Model.html |
| API：`mindspore.train.EarlyStopping` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/train/mindspore.train.EarlyStopping.html |
| API：`mindspore.profiler.profile` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/mindspore/mindspore.profiler.profile.html |
| API：`mindspore.Profiler`（即将弃用） | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/mindspore/mindspore.Profiler.html |
| API：`mindspore.recompute` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/mindspore/mindspore.recompute.html |
| API：`mindspore.export` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/mindspore/mindspore.export.html |
| API：`mindspore.nn.BatchNorm2d` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/nn/mindspore.nn.BatchNorm2d.html |
| API：`mindspore.nn.Dropout` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/nn/mindspore.nn.Dropout.html |
| API：`mindspore.nn.Conv2d` | https://www.mindspore.cn/docs/zh-CN/r2.11.0/api_python/nn/mindspore.nn.Conv2d.html |

**CANN / 昇腾侧**

| 主题 | 地址 |
|---|---|
| msOpGen 创建算子工程 | https://www.hiascend.cn/document/detail/zh/canncommercial/800/devaids/opdev/optool/atlasopdev_16_0021.html |
| Ascend C 算子开发指南 | https://www.hiascend.com/document/detail/zh/canncommercial/81RC1/developmentguide/opdevg/Ascendcopdevg/atlas_ascendc_10_0001.html |
| CANN 下载与安装 | https://www.hiascend.com/cann/download |
| MindStudio Insight（性能数据分析工具） | https://www.hiascend.com/document/detail/zh/mindstudio/80RC1/msinsightug/msascendinsightug/AscendInsight_0002.html |
| MindSpore Ascend C 自定义算子用例（2.11.0） | https://atomgit.com/mindspore/mindspore/tree/v2.11.0/tests/st/custom/ops_custom/ascendc |
| AOT 自定义算子用例（C++ infer 头文件） | https://atomgit.com/mindspore/mindspore/blob/v2.11.0/tests/st/custom/ops_custom/aot_test_files/custom_aot_extra.h |

## 2. 已核对条目（2.11.0 逐条查过原文）

核对时间：2026-12-19；核对对象：`r2.11.0` 文档页与 r2.11.0 安装页。

| 结论 | 来源 |
|---|---|
| 2.11.0 Ascend 配套 CANN **9.0.x / 9.1.x / 9.2.x**；Python **3.10-3.12**；GCC 9.5.0-11.3.0（优选 9.5.0） | 安装页（2.11.0） |
| 安装命令：`pip install mindspore==2.11.0 -i https://repo.mindspore.cn/pypi/simple --trusted-host repo.mindspore.cn --extra-index-url https://repo.huaweicloud.com/repository/pypi/simple` | 安装页 |
| CANN 9.x 环境变量脚本路径为 `${LOCAL_ASCEND}/cann/set_env.sh` | 安装页 |
| 冒烟校验：`python -c "import mindspore;mindspore.set_device('Ascend');mindspore.run_check()"` | 安装页 |
| `mindspore.set_device(device_target, device_id=None)`，device_target 无默认值；建议在 `communication.init()` 前设置 | `mindspore.set_device` |
| `mindspore.set_context(**kwargs)` 整体标注"将在后续版本中废弃"；`device_target/device_id`→`set_device`、`memory_optimize_level/max_device_memory`→`runtime.set_memory`、`pynative_synchronize`→`runtime.launch_blocking`、`max_call_depth`→`set_recursion_limit`、`jit_syntax_level`→`jit(fullgraph=)`、`ascend_config.precision_mode`→`device_context.ascend.op_precision.precision_mode` | `mindspore.set_context` |
| `mindspore.jit(function=None, *, capture_mode='ast', jit_level='O0', dynamic=0, fullgraph=False, backend='', **options)`；`jit_level` 仅 `O0`/`O1`；`backend="GE"` 自 2.9.0 弃用 | `mindspore.jit` |
| `JitConfig(jit_level="", exc_mode="auto", jit_syntax_level="", debug_level="RELEASE", infer_boost="off")`；`jit_level="O2"` 自 2.9.0 弃用；图下沉改由 `exc_mode="sink"` 表达 | `mindspore.JitConfig` |
| `ops.Custom(func, out_shape=None, out_dtype=None, func_type='pyfunc', bprop=None, reg_info=None)`；`func_type` 仅接受 `aot`/`pyfunc`；`aot` 支持 Ascend/GPU/CPU | `mindspore.ops.Custom` |
| Ascend C AOT：教程中写法为 `ops.Custom(func="算子名", out_shape=..., out_dtype=..., func_type="aot")`，**无需 reg_info**；动态图仅支持 Tensor 输入输出，静态图 O0/O1 无此限制；动态图推荐 `CustomOpBuilder` | AOT 自定义算子（Ascend C）教程 |
| `custom_compiler` 参数：`--op_host_path/-o`、`--op_kernel_path/-k`、`--vendor_name`、`--ascend_cann_package_path`、`--install_path`、`-i`、`-c`；要求 MindSpore ≥ 2.3.0、CMake ≥ 3.16 | 同上 |
| `auto_mixed_precision(network, amp_level='O0', dtype=mstype.float16)`；`amp_level` 取 `O0/O1/O2/O3/auto`，`auto` 为实验性；重复转换会叠加 cast | `mindspore.amp.auto_mixed_precision` |
| `build_train_network(network, optimizer, loss_fn=None, level='O0', boost_level='O0', **kwargs)`；`level` 取 `O0/O1/O2/O3/auto` | `mindspore.amp.build_train_network` |
| `set_auto_parallel_context` 标注"将在后续版本中废弃"，替代为 `mindspore.parallel.auto_parallel.AutoParallel`；`parallel_mode` 仍为 5 种；`search_mode` 为 `recursive_programming`（默认）/`sharding_propagation`/`dynamic_programming`（不推荐） | `mindspore.set_auto_parallel_context` |
| 优化器并行新增 `optimizer_level`（`level1/level2/level3`）；`pipeline_scheduler` 支持 `gpipe/1f1b/seqpipe/seqvpp/seqsmartvpp/zero_bubble_v` | 同上 |
| `AutoParallel(network, parallel_mode="semi_auto")`，可选 `semi_auto/sharding_propagation/recursive_programming`；方法含 `hsdp(shard_size, threshold, optimizer_level)`、`pipeline(stages, output_broadcast, interleave, scheduler="1f1b")`、`dataset_strategy`、`comm_fusion`、`save/load_param_strategy_file` | `AutoParallel` |
| `Model.train(epoch, train_dataset, callbacks=None, dataset_sink_mode=False, sink_size=-1, initial_epoch=0)`；新增 `Model.fit(epoch, train_dataset, valid_dataset=None, valid_frequency=1, callbacks=None, dataset_sink_mode=False, valid_dataset_sink_mode=False, sink_size=-1, initial_epoch=0)` 边训练边推理 | `mindspore.train.Model` |
| `mindspore.train.EarlyStopping(monitor='eval_loss', min_delta=0, patience=0, verbose=False, mode='auto', baseline=None, restore_best_weights=False)`，配合 `model.fit()` 使用 | `mindspore.train.EarlyStopping` |
| Profiler 新接口 `mindspore.profiler.profile(activities=None, with_stack=False, profile_memory=False, data_process=False, parallel_strategy=False, start_profile=True, hbm_ddr=False, pcie=False, sync_enable=True, record_shapes=False, schedule=None, on_trace_ready=None, experimental_config=None)`，方法 `start()/step()/stop()`；`mindspore.Profiler` 标注"即将弃用" | `mindspore.profiler.profile`、`mindspore.Profiler` |
| 离线解析：`from mindspore.profiler.profiler import analyse; analyse("./profiler_data_path")`；可视化工具为 MindStudio Insight（MindInsight 已不在 2.11 教程口径内） | Ascend 性能调优教程 |
| 环境变量方式采集 Profiler：`MS_PROFILER_OPTIONS='{"start": true, ...}'` | Ascend 性能调优教程 |
| `msrun` 单机 8 卡：`msrun --worker_num=8 --local_worker_num=8 --master_port=8118 --log_dir=msrun_log --join=True --cluster_time_out=300 net.py`；`--cluster_time_out` 默认 600；导出环境变量 `MS_ROLE/MS_SCHED_HOST/MS_SCHED_PORT/MS_WORKER_NUM/MS_TOPO_TIMEOUT/RANK_ID/RANK_SIZE` | msrun 启动教程 |
| 数据并行：`ms.set_context(mode=ms.GRAPH_MODE)` + `set_auto_parallel_context(parallel_mode=ms.ParallelMode.DATA_PARALLEL, gradients_mean=True)` + `init()` + 数据集 `num_shards/shard_id` + 自定义循环加 `nn.DistributedGradReducer` | 数据并行教程 |
| `mindspore.recompute(block, *args, use_reentrant=True, output_recompute=False, early_stop=True, context_fn=None, **kwargs)`，仅支持 Cell | `mindspore.recompute` |
| `mindspore.export(net, *inputs, file_name, file_format, **kwargs)`，支持 `AIR`（已弃用）/`ONNX`/`MINDIR`；`@mindspore.jit` 修饰的函数可导出 MINDIR | `mindspore.export` |
| `nn.BatchNorm2d(num_features, eps=1e-5, momentum=0.9, ...)`；滑动统计为 `moving = moving*momentum + batch*(1-momentum)`；文档警告"2.9.0（不含）之后"将改为 `momentum=0.1` + `track_running_stats` | `mindspore.nn.BatchNorm2d` |
| `nn.Dropout(keep_prob=0.5, p=None, dtype=mstype.float32)`：**已支持 `p`（丢弃率，与 PyTorch 同义）**，`keep_prob` 标记废弃 | `mindspore.nn.Dropout` |
| `nn.Conv2d(..., stride=1, pad_mode="same", padding=0, dilation=1, group=1, has_bias=False, ...)`，文档警告"2.9.0（不含）之后"将改为 `padding_mode='zeros'` + `bias=True` | `mindspore.nn.Conv2d` |
| 昇腾混合精度模式默认值改为 `must_keep_origin_dtype`（`device_context.ascend.op_precision.precision_mode` 文档） | `precision_mode` |
| `mindspore.runtime.set_memory(init_size="2GB", increase_size="2GB", max_size="1024GB", optimize_level="O0", huge_page_reserve_size="0GB")` | `runtime.set_memory` |
| 2.11 映射表已把大量 API 映射到 `mindspore.mint.*`（PyTorch-like）；mint 不支持的参数含 `out`/`layout`/`memory_format`/`requires_grad` | 映射表、mint 说明 |
| 内存/通信相关环境变量：`MS_ALLOC_CONF`、`MS_ENABLE_THM`（HCCL watchdog）、`MS_DEV_GRAPH_KERNEL_FLAGS`、`MS_COMPILER_CACHE_ENABLE/PATH`、`MS_DEV_SAVE_GRAPHS(_PATH)`、`MS_PROFILER_OPTIONS` | 环境变量清单 |
| 数据处理分两类模式：Pipeline 模式（并发流水线，用于训练）与轻量化模式（直接对单条数据调用变换） | 数据处理概述 |
| 加载接口常用参数：`columns_list`（默认 None）、`num_parallel_workers`（默认 8）、`shuffle`（默认 True）、`num_shards`/`shard_id`（默认 None 不分片） | 数据处理概述 |
| `GeneratorDataset` 支持三种数据源：可随机访问对象（`__getitem__`+`__len__`）、可迭代对象（`__iter__`）、生成器函数；多进程参数 `python_multiprocessing`（默认 True）、`num_parallel_workers`（默认 1）、`max_rowsize` | 数据加载与采样、数据处理性能优化 |
| 采样器：`RandomSampler`、`WeightedRandomSampler`、`SubsetRandomSampler`、`PKSampler`、`DistributedSampler`；支持继承 `ds.Sampler` 实现 `__iter__`，或提供 `__getitem__`/`__len__` 的自定义采样器 | 数据加载与采样 |
| `DistributedSampler(num_shards=4, shard_id=0, shuffle=False)` 按索引取模分片，等价于加载接口的 `num_shards`/`shard_id` | 数据加载与采样 |
| 数据加载优化顺序：优先内置加载接口 → 自定义格式先转 MindRecord 再用 `MindDataset` → 算法验证用 `GeneratorDataset`；再调 `num_parallel_workers`、`python_multiprocessing`、`max_rowsize` | 数据处理性能优化 |
| 多进程内存放大：`python_multiprocessing=True` + `num_parallel_workers>1` 时子进程 Copy-On-Write 继承成员变量，内存约为 `(子进程数+1)×父进程`；应精简 `__init__` 或改多线程 | 数据处理性能优化 |
| 数据增强优化：`map` 的 `num_parallel_workers`（默认 8）、`export OPTIMIZE=true` 启用融合算子、`Compose` 合并多个变换降低 CPU 竞争 | 数据处理性能优化 |
| 缓存服务：`dataset-cache --start` / `-g` / `--list_sessions` / `--destroy_session` / `--stop`；`ds.DatasetCache(session_id, size=0, spilling=False, num_connections=12)`，可挂在加载接口或 `.map(..., cache=...)`；仅支持单节点、仅 Linux | 单节点数据缓存 |
| 2.11 `mindspore.dataset` 常用接口（`*Dataset`、`GeneratorDataset`、`map`、`batch`、`create_*_iterator`）未见破坏性变更；变化集中在运行上下文（`ms.set_device`） | 数据处理概述 + 各 API 页 |
| MindRecord 由数据文件 + 索引文件（`.db`）组成，单文件建议 <20G、大数据集按 `shard_num` 分片，数据/索引文件不支持重命名；schema 为 `{字段: {"type": ..., "shape": [...]}}`，变长用 `shape: [-1]`，示例类型 `string`/`int32`/`int64`/`bytes` | MindRecord 格式转换 |
| `FileWriter(file_name, shard_num=1, overwrite=True)` + `add_schema(schema, desc)` + `add_index([...])` + `write_raw_data(list)` + `commit()`；`commit()` 前不可读 | MindRecord 格式转换 |
| 现成数据集转存两条路：`Dataset.save("x.mindrecord")`，或 `mindspore.mindrecord` 的 `Cifar10ToMR`/`Cifar100ToMR`/`CsvToMR`/`ImageNetToMR`/`MnistToMR`/`TFRecordToMR`（示例 `Cifar10ToMR(source, destination)`） | MindRecord 格式转换 + `mindspore.mindrecord` API 索引 |
| 回读用 `MindDataset(dataset_files=..., shuffle=..., columns_list=...)`；二进制字段需自行 `Decode`；`get_col_names()`/`get_dataset_size()` 可做转存校验 | MindRecord 格式转换 |
| Dump 入口边界：动态图 Dump 已完全迁移到 msprobe；静态图 Ascend `ms_backend` 与 CPU/GPU 后端仍由框架 `MINDSPORE_DUMP_CONFIG` 使能，后续也会迁移；Dump 不支持异构训练 | Dump 功能调试 |
| Dump 配置：`common_dump_settings`（`op_debug_mode` 0/3/4、`dump_mode` 0/1/2、`path`、`net_name`、`iteration`、`saved_data` tensor/statistic/full、`input_output` 0/1/2、`kernels`、`support_device`、`statistic_category`）与 `e2e_dump_settings`（`enable`、`trans_flag`、`stat_calc_mode`、`device_stat_precision_mode`、`sample_mode`/`sample_num`、`save_kernel_args`） | Dump 功能调试 |
| Dump 环境变量：`MINDSPORE_DUMP_CONFIG` 指向 json；`path` 为空时落盘到 `$MS_DIAGNOSTIC_DATA_PATH/debug_dump`；必须在脚本执行前、`communication.init()` 之前设置 | Dump 功能调试 |
| Dump 产物：`rank_{id}/{net_name}/{graph_id}/{iteration}/` 下的 `.npy`（命名 `{op_type}.{op_name}.{task_id}.{stream_id}.{timestamp}.{io}.{slot}.{format}.{dtype}.npy`）与 `statistic.csv`，另生成 `ms_output_trace_code_graph_{graph_id}.ir/.pb`、`ms_execution_order_graph_{graph_id}.csv`；`bfloat16`/`int4`/`uint1` 落盘转 `float32`/`int8`/`uint8` | Dump 功能调试 |
| Dump 平台能力差异：统计信息 dump 在 CPU 不支持、GPU 仅 host；数据采样 dump 与溢出 dump 仅 Ascend 支持；CPU/GPU 不支持 Dump 常量数据 | Dump 功能调试 |
| `mindspore.mint` 定位：实验性接口，`O0`/PyNative 下性能优于 `ops`，暂不支持 CPU/GPU 后端；含 `mint.nn`（Linear/Conv/BatchNorm/LayerNorm/Dropout/Embedding/各类 Loss）、`mint.optim`（SGD/Adam/AdamW/FusedAdamW）、`mint.distributed`、`mint.linalg`、`mint.special` | `mindspore.mint` API 页 |
| `set_auto_parallel_context` 参数分组：`pipeline_stages`/`pipeline_config` 属公共组（Common），`pipeline_result_broadcast`/`auto_pipeline` 属 `AUTO_PARALLEL` 组 | `mindspore.set_auto_parallel_context` API 页 |

## 3. 待核实清单

39 条按"**能不能靠文档解决**"分三类，编号保持不变（正文引用 `#n` 即指本表编号）。已解决的条目从本表移除，并在第 2 节记录结论。

**三类的处理节奏**

| 类别 | 含义 | 节奏 |
|---|---|---|
| A 查文档即可 | 2.11 API 页/教程页已有明确答案，只是尚未回填 | 下一个文档整理批次内**逐条清零**（预计一轮可清 24 条）；回填后移入第 2 节 |
| B 需环境实测 | 文档表述含糊或与行为可能不一致，必须在 2.11 + CANN 9.x 环境跑一次 | 随 `examples/` 最小工程落地，按"影响主流程 → 细节参数"排序；先做 #3/#5/#7 |
| C 文档自相矛盾 | 同一版本不同页面说法冲突，技能内不自行裁定 | 正文统一以 API 页为准并标注冲突；累计后向 atomgit `mindspore/docs` 提 issue |

### 3.1 A 类：查文档即可（24 条）

| # | 条目 | 出现位置 | 影响面 | 清理节奏 / 验证途径 |
|---|---|---|---|---|
| 1 | `msopgen gen -f` 的 framework 取值（MindSpore 应为 `ms`）在不同 CANN 版本是否一致 | `skills/custom-operator/SKILL.md`、`skills/custom-operator/references/ascendc-workflow.md` | 中：命令写错则工程生成失败 | 查 CANN msOpGen 参数表；随 `examples/` 的算子示例固化一条命令 |
| 6 | `mindconverter`（PyTorch 脚本半自动转换工具）在 2.x 是否仍维护 | `skills/torch-migration/SKILL.md` | 低：仅影响"是否有半自动工具"的预期 | 查 MindSpore Dev Toolkit 文档；无结论则正文只保留"社区工具，需自测" |
| 13 | `Model.fit` 的起始版本（2.11 文档已提供，但未标注引入版本） | `skills/model-development/references/training-and-evaluation.md` | 中：决定能否在 2.9/2.10 直接用 | 查各版本 RELEASE 记录；结论写成"自 x.y 起" |
| 14 | `mindspore.mint` 对 `nn.MultiheadAttention`、稀疏算子的覆盖情况 | `skills/torch-migration/references/api-mapping.md` | 中：影响迁移路线选 mint 还是原生 | 查 mint 支持列表页；结论回填 api-mapping 第 17 节"使用建议" |
| 16 | `SummaryRecord` 在 2.x 的可用性与推荐替代 | `skills/model-development/references/training-and-evaluation.md` | 低：手写循环记录日志时才用到 | 查 `mindspore.train.summary` API 页 |
| 19 | `RANK_TABLE_FILE` 相关环境变量在新版本中的弃用状态 | `skills/performance-tuning/references/distributed-training.md` | 中：多机启动方式选择 | 查动态组网文档；结论合并到启动方式小节 |
| 20 | `shard` 的导入位置（`ms.shard` / `mindspore.parallel.shard`）与 `Cell.shard()` 可用性 | `skills/performance-tuning/references/distributed-training.md` | 高：半自动并行代码直接依赖 | 查并行 API 页；回填后跑一次单机多卡验证 |
| 21 | `PipelineCell` 在 2.11 的推荐写法与 `pipeline_config` 各可选项的生效条件 | `skills/performance-tuning/references/distributed-training.md` | 高：流水线并行能否落地 | 查流水线并行教程；补齐第 6 节参数表 |
| 22 | `FixedLossScaleUpdateCell`/`DynamicLossScaleUpdateCell` 在 2.11 的签名 | `skills/performance-tuning/references/graph-and-mixed-precision.md` | 中：loss scale 手写方案 | 查 `mindspore.nn` API 页 |
| 23 | `ms.amp.custom_mixed_precision` 的 2.11 参数（指定黑名单/白名单） | `skills/performance-tuning/references/graph-and-mixed-precision.md` | 中：自定义精度策略 | 查 `mindspore.amp.custom_mixed_precision` 页 |
| 24 | `x.ascontiguousarray()` 是否仍是可用的 Tensor 方法（替代 `contiguous()`） | `skills/torch-migration/references/api-mapping.md` | 低：影响个别迁移写法 | 查 `mindspore.Tensor` API 页 |
| 25 | `ops.norm` 的关键字名（`ord`/`p`） | `skills/torch-migration/references/api-mapping.md` | 低 | 查 `mindspore.ops.norm` 页 |
| 26 | `nn.MultiheadAttention` 在 2.11 的可用性与参数名 | `skills/torch-migration/references/api-mapping.md` | 高：Transformer 类模型迁移必经 | 查 `mindspore.nn` API 页；回填映射表第 6 节 |
| 28 | `ds.config` 全局配置接口（`set_prefetch_size`/`set_num_parallel_workers`/`set_numa_enable` 等）在 2.11 的名称与默认值 | `skills/data-processing/references/distributed-and-cache.md` | 中：数据侧全局调优入口 | 查 `mindspore.dataset.config` API 页；确认后替换正文的"⚠️ 待核实" |
| 29 | `SubsetSampler`/`SequentialSampler` 在 2.11 的可用性与参数 | `skills/data-processing/references/sampler-and-batching.md` | 中：采样器选型表完整性 | 查 `mindspore.dataset.loading` 采样器 API 列表 |
| 30 | `bucket_by_sequence_length` 的 2.11 参数名与 `pad_info` 取值格式 | `skills/data-processing/references/sampler-and-batching.md` | 高：变长序列（NLP）管线必需 | 查 `Dataset.bucket_by_sequence_length` API 页；回填后给最小示例 |
| 31 | `GeneratorDataset` 的 `max_rowsize` 单位与默认值 | `skills/data-processing/references/data-pipeline.md` | 中：共享内存报错时才用到 | 查 `GeneratorDataset` API 页；回填代码注释 |
| 32 | 自动数据增强（`dataset/augment`）与"自动调优"类能力在 2.11 的入口与可用性 | `skills/data-processing/SKILL.md` | 低：非主流程 | 查 `dataset/augment.html` + Release Notes；无则正文改为"2.11 未收录" |
| 34 | MindRecord schema 支持的完整类型集合（`float32`/`float64`/`bool`/多维 `shape` 等）与 `CsvToMR`/`TFRecordToMR` 等转换类的构造参数 | `skills/data-processing/references/data-pipeline.md` | 中：转存失败或字段类型不匹配 | 查 `FileWriter.add_schema` 与 `mindspore.mindrecord` 各 `*ToMR` API 页 |
| 35 | CPU/GPU 后端 Dump 的 JSON 字段差异（是否支持 `op_debug_mode`/`statistic_category`）与 `sample_mode` 支持范围 | `skills/performance-tuning/references/accuracy-debugging.md` | 中：非昇腾环境按本文配置会失效 | 查 `debug/dump` 教程 CPU/GPU 小节 |
| 36 | `pipeline_result_broadcast`、`auto_pipeline` 等参数的确切语义与生效条件 | `skills/performance-tuning/references/distributed-training.md` | 中：自动流水线切分是否可用 | 查 `set_auto_parallel_context` 与 `AutoParallel` API 页 |
| 37 | `mint.optim.AdamW` 等优化器的参数名（`lr`/`weight_decay`/`betas`）与是否存在对应 lr scheduler | `skills/torch-migration/SKILL.md` | 中：mint 训练闭环能否直接照抄 | 查 `mindspore.mint.optim` API 页 |
| 38 | `ascend_config.precision_mode` 的默认值：`set_context` API 页写 `force_fp16`，与"新入口默认 `must_keep_origin_dtype`"的说法冲突，需确认新旧入口各自默认值 | `SKILL.md` | 中：混合精度默认精度是否被隐式改变 | 查 `mindspore.device_context.ascend.op_precision.precision_mode` API 页并实测 |
| 39 | vision/text/audio 各变换的完整参数、默认值与平台支持（速查表只列高频项的典型用法） | `skills/data-processing/references/transforms-cheatsheet.md` | 低：按需查 API 页即可 | 用表内变换时逐条查 `mindspore.dataset.vision/text/audio` API 页 |

### 3.2 B 类：需环境实测（12 条）

| # | 条目 | 出现位置 | 影响面 | 清理节奏 / 验证途径 |
|---|---|---|---|---|
| 2 | `MS_ASCEND_CHECK_OVERFLOW_MODE` 的合法取值与是否仍生效——2.11 的环境变量清单未收录该变量 | `references/environment-and-versions.md`、`skills/performance-tuning/references/graph-and-mixed-precision.md` | 中：溢出定位手段 | 昇腾精度调优文档 + 设 `INFNAN_MODE` 跑一次故意溢出用例；无效则改用 loss scale 检测 |
| 3 | `jit_level=O1` 对动态 shape 的支持边界（是否要求 batch 维固定）；`jit(dynamic=1)` 与 `exc_mode` 的组合限制；`JitConfig(exc_mode="sink")` 的应用方式（`ms.jit` 关键字参数中没有 `exc_mode`） | `references/graph-mode-constraints.md`、`references/dynamic-shape.md`、`skills/performance-tuning/references/graph-and-mixed-precision.md` | **高**：动态 shape 训练与整图下沉是否可行 | 2.11 环境跑可变 batch 用例，分别试 `O0/O1` × `dynamic=0/1`；再验证 `JitConfig` 下沉的传参方式；优先做 |
| 5 | 2.11 中 `func_type="hybrid"/"tbe"/"akg"/"aicpu"/"julia"` 是否完全不可用（API 页只列 `aot`/`pyfunc`，但旧教程仍在流转） | `skills/custom-operator/SKILL.md`、`skills/custom-operator/references/ops-custom-and-debug.md` | **高**：旧算子工程能否迁移 | 2.11 环境构造 `ops.Custom(func_type="tbe")` 看是否抛 `ValueError`；优先做 |
| 7 | `Model.train(dataset_sink_mode=True)` 与动态 shape / 可变 batch 的组合限制 | `skills/performance-tuning/references/profiling-and-memory.md`、`references/dynamic-shape.md` | **高**：下沉能否与变长数据共存 | 2.11 环境用 `drop_remainder=False` + sink 跑 2 个 epoch；优先做 |
| 8 | `ms.export` 的 `file_format="ONNX"` 在 2.11 的算子/后端覆盖范围 | `skills/model-development/references/inference-and-export.md` | 中：跨框架交付 | 用 ResNet/Transformer 各导一次，记录失败算子 |
| 9 | `mindspore.EarlyStopping` 是否为顶层导出（2.11 仅有 `mindspore.train.EarlyStopping` 页面） | `skills/model-development/references/training-and-evaluation.md` | 低：写错导入路径 | `python -c "import mindspore as ms; print(hasattr(ms,'EarlyStopping'))"` |
| 10 | 图算融合在 2.11 是否默认开启、`enable_graph_kernel` 是否仍可用（该参数已从 `set_context` 参数表移除） | `SKILL.md`、`skills/performance-tuning/references/graph-and-mixed-precision.md` | 中：性能基线是否已含融合 | 对比设/不设 `MS_DEV_GRAPH_KERNEL_FLAGS` 的 step time；看 `set_context` 是否抛未知参数 |
| 15 | 优化器状态在 ckpt 中的键名前缀与加载方式（断点续训） | `skills/model-development/references/training-and-evaluation.md` | 高：断点续训正确性 | 保存后打印 `param_dict.keys()` 与 `net.parameters_dict().keys()` 对比 |
| 17 | `ms.export` 对 `None` 维（动态轴）的支持情况与所需上下文配置 | `skills/model-development/references/inference-and-export.md`、`references/dynamic-shape.md` | 中：动态 shape 导出 | 用 `None` 维导出 MINDIR，再用 Lite 转换验证 |
| 18 | `mindspore_lite` 的 `Context` 设备字段命名（如 `context.ascend.device_id`） | `skills/model-development/references/inference-and-export.md` | 低：端侧推理脚本 | 按所装 `mindspore_lite` 版本 `help(Context)` 校验 |
| 27 | 手动 all_reduce 的推荐入口（`ops.AllReduce` / mint.distributed / comm_func） | `skills/torch-migration/references/api-mapping.md` | 中：自定义梯度聚合 | 单机 2 卡实测三者可用性，保留一个主入口 |
| 33 | 多卡数据分片与 `dataset_sink_mode` 组合时"每卡 batch 数必须一致"的具体校验方式 | `skills/data-processing/references/distributed-and-cache.md` | 中：多卡吞吐与正确性 | 2 卡跑 `msrun`，统计各卡 `get_dataset_size()` 与总样本数 |

### 3.3 C 类：文档自相矛盾（3 条）

| # | 条目 | 出现位置 | 影响面 | 处理方式 / 验证途径 |
|---|---|---|---|---|
| 4 | `nn.BatchNorm2d` 在 2.11 **实际运行签名**是否已切到 `momentum=0.1` + `track_running_stats`（API 页仍展示旧签名，仅附警告） | `skills/torch-migration/references/api-mapping.md` | **高**：BN 动量语义错会让训练不收敛 | 正文以 API 页签名为准并显式传 `momentum`；`inspect.signature` 实测后回填；冲突向 atomgit `mindspore/docs` 提 issue |
| 11 | Ascend C AOT 教程示例的 `ops.Custom` 参数顺序（`bprop/out_dtype` 在前）与 API 页（`out_shape` 在前）冲突 | `skills/custom-operator/references/ascendc-workflow.md` | 中：位置传参会静默错位 | 正文强制"关键字传参"，示例保持关键字写法；实测后在两处注明"教程滞后" |
| 12 | AOT 教程"常见问题"写 `--cann_package_path`，参数表写 `--ascend_cann_package_path`，实际接受哪个 | `skills/custom-operator/references/ascendc-workflow.md` | 中：编译部署命令失败 | 正文写参数表版本并加一行"若报未知参数改试 `--cann_package_path`"；`python setup.py -h` 确认后收敛 |

## 4. 内容更新约定

- 新增/修改事实性内容时，同步更新第 2 节（已核对）或第 3 节（待核实）。
- 引用 API 一律写成 2.x 形式，并给出 `https://www.mindspore.cn/docs/zh-CN/r2.11.0/...` 可点击地址。
- 官方文档已明确写"实验性 API"的（如 `ops.Custom`、`amp_level="auto"`、`AutoParallel.load_operator_strategy_file`），在使用建议中要保留该提示。
- 2.11 中标注"将在后续版本中废弃"的接口（`set_context`、`set_auto_parallel_context`、`mindspore.Profiler`），在正文中给出新接口写法，同时保留旧写法以便在 2.7~2.10 环境复用。
