---
name: mindspore-performance-tuning
description: MindSpore 2.11.0 性能调优与分布式训练子技能。覆盖图模式与 jit_level（O0/O1）、exc_mode 图下沉、图算融合、自动混合精度与 loss scale、Profiler 采集分析、内存与数据管道优化，以及数据并行/半自动并行/自动并行、AutoParallel、msrun 与 mpirun 多卡启动。当用户反馈训练慢、吞吐低、显存不足、多卡跑不通或需要选择并行策略时使用。
version: 1.1.0
author: YuYan
license: MIT (完整条款见仓库根 LICENSE.md)
---

# 性能调优与分布式训练

> 所属总技能：[mindspore](../../SKILL.md)。前置：网络与训练闭环已跑通（[model-development](../model-development/SKILL.md)）；未跑通先不要调优。

## 1. 目标

用**可复现的数据**定位瓶颈，给出**单变量、可回滚**的调优组合，并说明每项改动的收益与代价。

## 2. 适用与不适用

**适用**

- 单卡训练变慢、设备利用率低、step time 抖动。
- 显存/内存不足（OOM）、大 batch 跑不动。
- 混合精度带来的溢出、精度下降。
- 单机多卡/多机多卡跑不起来、扩展性差（8 卡不提速）。
- 需要在数据并行、半自动并行、自动并行之间选型。
- 精度对不齐、偶发 NaN/Inf，需要定位到具体算子（Dump 采集与比对）。

**不适用**

- 网络还没跑通、loss 完全不收敛 → 先回模型开发/迁移技能。
- 算子级极致优化（Ascend C）→ [custom-operator](../custom-operator/SKILL.md)。

## 3. 输入信息（缺一不可）

1. **基线指标**：平均 step time、吞吐（samples/s 或 tokens/s）、设备利用率、显存峰值。
2. **运行配置**：`mode`（GRAPH/PYNATIVE）、`device_target`、`jit_level`、卡数、batch size、是否 AMP、是否数据下沉。
3. **数据规模**：数据集大小、单 step 数据加载耗时（如果有）。
4. **环境**：MindSpore/CANN 版本、芯片型号、驱动版本。

> 没有基线就没有调优。先跑 50~100 step 的稳定测量，再做任何改动。

## 4. 诊断流程

```
1. 建立基线（固定 shape / batch / 卡数，关闭其他干扰）
        ↓
2. 判定瓶颈类型：数据侧 / 计算侧 / 通信侧 / 编译与调度
        ↓
3. 用 Profiler 采集，拿到 timeline 与算子耗时分布
        ↓
4. 单变量调优（每次只改一个参数），记录前后数据
        ↓
5. 回归验证：精度不下降 + 稳定性（多次测量方差）
```

**瓶颈类型快速判定**

| 观察 | 倾向瓶颈 | 首要动作 |
|---|---|---|
| 设备利用率低、step time 抖动大 | 数据侧 | 提高 `num_parallel_workers`、预取、简化 Python 预处理 |
| 单个算子耗时占比高 | 计算侧 | 换等价高效算子、混合精度、图算融合 |
| 多卡时 step time 随卡数线性不降 | 通信侧 | 梯度融合、优化器并行、检查 HCCL 配置 |
| 每个 step 都有编译/重编译 | 编译侧 | 固定 shape、`drop_remainder`、环境变量 `MS_COMPILER_CACHE_ENABLE=1` + `MS_COMPILER_CACHE_PATH` |
| PyNative 下测的性能 | 测量方式错误 | 切 `GRAPH_MODE` 重新测 |

## 5. 四层调优手段

| 层次 | 手段 | 入口 |
|---|---|---|
| 编译层 | 图模式、`jit_level`（O0/O1）、`exc_mode` 图下沉、图算融合、编译缓存 | `ms.jit(...)`、`MS_DEV_GRAPH_KERNEL_FLAGS`、`MS_COMPILER_CACHE_ENABLE` + `MS_COMPILER_CACHE_PATH` |
| 精度层 | 自动混合精度、loss scale、精度模式 | `ms.amp.auto_mixed_precision`、`ms.amp.build_train_network`、`ms.device_context.ascend.op_precision.precision_mode` |
| 并行层 | 数据并行、半自动/自动并行、优化器并行、通信融合 | `ms.set_auto_parallel_context(...)` 或 `AutoParallel` |
| 内存与 IO 层 | 内存池与优化级别、offload、重计算、数据管道并行度 | `ms.runtime.set_memory(...)`、`ms.recompute` / `Cell.recompute()`、dataset 参数 |

> **2.11 结论**：`jit_level` 只剩 `O0`/`O1`（下沉用 `JitConfig(exc_mode="sink")`），图算融合改由 `MS_DEV_GRAPH_KERNEL_FLAGS` 控制，并行配置优先 `AutoParallel`。差异全量见 [主 SKILL §2.1 版本差异总表](../../SKILL.md#ver-diff)。

各项细节：

- [graph-and-mixed-precision.md](./references/graph-and-mixed-precision.md)：`jit_level`、图算融合、AMP 等级、loss scale、溢出排查。
- [distributed-training.md](./references/distributed-training.md)：并行模式选型、数据并行完整代码、`msrun`/`mpirun`、通信融合。
- [profiling-and-memory.md](./references/profiling-and-memory.md)：Profiler 用法与解读、内存优化、数据管道调优。

## 6. 典型问题 → 首选动作

| 问题 | 首选动作（按收益排序） |
|---|---|
| 单卡慢、算子耗时长 | 确认 `GRAPH_MODE` → 提到 `jit_level="O1"` → 开 AMP → 图算融合 |
| 数据加载成为瓶颈 | `num_parallel_workers` 上调、`python_multiprocessing=True`、预取、把增强换成内置 transform |
| OOM | 降 batch + 梯度累积、`ms.runtime.set_memory(optimize_level="O1")`、`ms.recompute`/`Cell.recompute()`、优化器并行 |
| 混合精度 NaN/Inf | 检查 loss scale、提高 loss scale 初始值、BN 保持 fp32（`amp_level="O2"`）、用 [accuracy-debugging.md](./references/accuracy-debugging.md) 定位溢出算子 |
| 8 卡不加速 | 确认 `gradients_mean=True`、梯度融合 `comm_fusion`、数据分片正确、通信与计算重叠 |
| step time 呈阶梯状跳变 | 动态 shape 触发重编译：固定 shape、`drop_remainder=True`、必要时 `jit(dynamic=1)` |

## 7. 注意事项

1. **不要用 PyNative 模式下的性能数据下结论**，图模式才是训练基线。
2. **一次只改一项**：同时开 AMP + 换并行策略 + 调 batch，收益无法归因。
3. **记录完整配置**：同样的参数在不同 CANN/驱动上收益差别很大。
4. **精度与性能同时验收**：加速不能以指标下降为代价；混合精度改动后必须重跑对齐。
5. **多卡问题先退回单卡**：单卡正常、多卡异常，优先查通信初始化、数据分片、`device_num`。
6. **benchmark 要 warmup**：前几个 step 含编译与缓存构建，不计入平均。

## 8. 输出模板

```markdown
## 结论
[瓶颈类型 + 采取的调优手段 + 预期收益]

## 基线
- 配置：GRAPH_MODE / jit_level=O0 / 单卡 / bs=32
- step time：xx ms；吞吐：xx samples/s；显存峰值：xx GB

## 分析与改动
| 改动 | 前后 step time | 收益 | 代价/风险 |
|---|---|---|---|
| 开 AMP(amp_level="O2") | 100 → 62 ms | 1.6x | 需关注溢出 |

## 精度回归
[改动前后 loss/指标对比，结论]

## 复现命令
[完整启动脚本与环境变量]

## 待核实
- [⚠️ 待核实 条目]
```

## 9. 自检

- [ ] 有可复现的基线数据（配置 + 数值）。
- [ ] 瓶颈类型有证据（Profiler/日志），不是猜测。
- [ ] 每次只改一个变量，收益可归因。
- [ ] 精度回归通过。
- [ ] 启动命令与环境变量完整，别人能复现。
- [ ] 多卡改动后验证了单卡与多卡的数值一致性。

## 10. 参考文件

- [graph-and-mixed-precision.md](./references/graph-and-mixed-precision.md)：图模式与编译等级、图算融合、混合精度等级与 loss scale。
- [distributed-training.md](./references/distributed-training.md)：数据并行、半自动/自动并行、流水线并行参数、`msrun` 启动。
- [profiling-and-memory.md](./references/profiling-and-memory.md)：Profiler 采集分析、内存优化、重计算。
- [accuracy-debugging.md](./references/accuracy-debugging.md)：Dump 采集配置、产物读取、逐层比对、溢出定位。

