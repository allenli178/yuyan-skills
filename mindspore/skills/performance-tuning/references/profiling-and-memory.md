# Profiler、内存与数据管道调优（MindSpore 2.11.0）

## 1. Profiler 使用

> **2.11 结论**：用 `mindspore.profiler.profile` + `mindspore.profiler.profiler.analyse()`，可视化改用 MindStudio Insight。差异全量见 [主 SKILL §2.1 版本差异总表](../../../SKILL.md#ver-diff)。

### 1.1 全程采集（最简）

```python
import mindspore as ms
from mindspore.profiler import profile

prof = profile(activities=[ms.profiler.ProfilerActivity.CPU,
                           ms.profiler.ProfilerActivity.NPU],
               on_trace_ready=ms.profiler.tensorboard_trace_handler("./profiler_data"))
# ... 训练 ...
prof.stop()
```

- `profile(...)` 默认 `start_profile=True`，即创建时就开始采集；也可以 `start_profile=False` 后手动 `start()`。
- 不配 `on_trace_ready` 时数据默认落到脚本同级 `./data`，需要离线解析。

### 1.2 只采集指定 step 区间（推荐）

```python
import mindspore as ms

sched = ms.profiler.schedule(wait=0, warmup=0, active=1, repeat=1, skip_first=0)

with ms.profiler.profile(activities=[ms.profiler.ProfilerActivity.CPU,
                                     ms.profiler.ProfilerActivity.NPU],
                         schedule=sched,
                         on_trace_ready=ms.profiler.tensorboard_trace_handler("./profiler_data")) as prof:
    for step in range(total_steps):
        train_step()
        prof.step()          # 必须调用，schedule 才会按 step 切分
```

- `schedule` 的 `skip_first/wait/warmup/active/repeat` 决定采哪些 step；`prof.step()` 不调用时所有数据都归到第 0 个 step。
- 跳过前若干 step（warmup + 编译）再采集，数据才有代表性。
- 多卡时每卡独立生成目录，无需手动拼 rank 名。

### 1.3 回调方式（配合 Model）

```python
import mindspore as ms

class StopAtStep(ms.Callback):
    def __init__(self, start_step, stop_step):
        super().__init__()
        self.start_step, self.stop_step = start_step, stop_step
        self.profiler = ms.profiler.profile(
            start_profile=False,
            schedule=ms.profiler.schedule(wait=0, warmup=0,
                                          active=stop_step - start_step + 1,
                                          repeat=1, skip_first=0),
            on_trace_ready=ms.profiler.tensorboard_trace_handler("./profiler_data"))

    def on_train_step_begin(self, run_context):
        if run_context.original_args().cur_step_num == self.start_step:
            self.profiler.start()

    def on_train_step_end(self, run_context):
        step_num = run_context.original_args().cur_step_num
        if self.start_step <= step_num <= self.stop_step:
            self.profiler.step()
        if step_num == self.stop_step:
            self.profiler.stop()
```

### 1.4 离线解析已有数据

```python
from mindspore.profiler.profiler import analyse

analyse("./profiler_data")     # 重新解析已落盘的性能数据
```

- 旧写法 `ms.Profiler.offline_analyse(path=...)` 仍可用，但属弃用接口。
- 解析产物用 MindStudio Insight 打开，查看 timeline、算子耗时、通信耗时、内存曲线。

### 1.5 不改脚本的两种方式

```bash
# 环境变量方式（仅单卡）：device_id 必须在脚本外用环境变量设置
export MS_PROFILER_OPTIONS='{"start": true, "output_path": "/xxx", "activities": ["CPU", "NPU"]}'
python train.py
```

```python
# 动态配置方式：训练中改 JSON 即可切换采集区间
from mindspore.profiler import DynamicProfilerMonitor

dp = DynamicProfilerMonitor(cfg_path="./cfg_path", output_path="./output_path")
for _ in range(300):
    train_step()
    dp.step()
```

- `DynamicProfilerMonitor` 读取 `profiler_config.json`（`start_step`/`stop_step`/`activities`/`profiler_level` 等），训练中改文件会自动生效。
- 大集群可用轻量化打点：`_ExperimentalConfig(mstx=True)` + `ms.profiler.mstx.mark/range_start/range_end`。

## 2. 看什么指标

| 指标 | 含义 | 判断 |
|---|---|---|
| step time | 单步耗时 | 与吞吐互为倒数，是主指标 |
| 算子耗时 TopN | 计算热点 | 是否有可替换的低效算子/小算子密集 |
| AI Core 利用率 | 设备计算占比 | 低 → 数据或通信瓶颈 |
| HCCL 通信耗时 | AllReduce/AllGather 占比 | 高 → 通信瓶颈，考虑梯度融合/优化器并行 |
| 数据等待时间 | 设备等数据 | 高 → 数据管道瓶颈 |
| 显存占用曲线 | 峰值与碎片 | 接近上限 → 内存优化 |

## 3. 内存优化

按"代价从低到高"尝试：

| 手段 | 配置 | 代价 |
|---|---|---|
| 降 batch + 梯度累积 | 训练脚本逻辑 | 训练变慢，需调 BN 行为 |
| 内存优化级别 | `ms.runtime.set_memory(optimize_level="O1")` | 编译时间增加，可能影响性能 |
| 限制设备内存 | `ms.runtime.set_memory(max_size="30GB")` | 只是上限，不减少需求 |
| 虚拟内存 offload | 旧写法 `set_context(memory_offload="ON")`（⚠️ 2.11 参数表中已无该项，新入口待核实） | 有 H2D/D2H 开销，图编译等级为 O0 时不生效 |
| 重计算 | `cell.recompute()` / `ms.recompute(block, args)` | 计算换内存，step time 上升 |
| 优化器并行 | `enable_parallel_optimizer=True` 或 `AutoParallel.hsdp(...)` | 通信增加，需多卡 |
| 混合精度 | `amp_level="O2"` | 精度风险 |

> **2.11 结论**：内存参数用 `ms.runtime.set_memory(...)`，旧的 `memory_optimize_level`/`max_device_memory`/`mempool_block_size` 已弃用。完整参数与差异见 [主 SKILL §2.1 版本差异总表](../../../SKILL.md#ver-diff)。

重计算示例：

```python
class Block(nn.Cell):
    def __init__(self):
        super().__init__()
        self.blocks = nn.CellList([ResBlock() for _ in range(12)])

    def construct(self, x):
        for blk in self.blocks:
            x = blk(x)
        return x


net = Net()
net.blocks.recompute()      # 该 Cell 内除输出算子外，反向时重新计算
```

- `Cell.recompute()` 在 Graph 与 PyNative 均支持（官方口径）。
- 函数式写法可用 `ms.recompute(block, *args, use_reentrant=True, output_recompute=False, early_stop=True, context_fn=None)`：`use_reentrant` 仅 PyNative 有效，`False` 时基于 `saved_tensors_hooks` 实现、支持复杂类型求导；`early_stop` 仅在 `use_reentrant=False` 时生效。仅支持 `Cell`。

其他：

```python
ms.set_recursion_limit(2000)          # 嵌套 Cell 太深导致栈溢出时（旧写法 set_context(max_call_depth=2000)）
ms.runtime.set_memory(optimize_level="O1")
```

## 4. 数据管道调优

| 手段 | 写法 | 说明 |
|---|---|---|
| 并行度 | `map(..., num_parallel_workers=8)` | 与 CPU 核数匹配，过多会争抢 |
| 多进程 | `map(..., python_multiprocessing=True)` | 纯 Python 预处理重时有效 |
| 预取 | `ds.config.set_prefetch_size(16)` | 设备等待数据时调大 |
| 减少 Python 侧计算 | 用 `ds.vision.*` 代替自定义函数 | C++ 实现更快 |
| 固定 shape | `batch(..., drop_remainder=True)` | 避免重编译，详见 [dynamic-shape.md](../../../references/dynamic-shape.md) |
| 数据下沉 | `Model.train(..., dataset_sink_mode=True)` | 减少 host-device 交互，要求静态 shape |
| 图编译缓存 | `export MS_COMPILER_CACHE_ENABLE=1` | 减少重复编译，脚本改动后需清缓存 |

> ⚠️ 待核实：`dataset_sink_mode=True` 与动态 shape / 可变 batch 的组合限制（2.11 文档说明 PyNative 或 CPU 场景会自动走非下沉）。

## 5. 单卡优化顺序（建议执行顺序）

1. 确认 `GRAPH_MODE`，`jit_level` 提到 `O1`（静态 shape；需要整图下沉时加 `exc_mode="sink"`）。
2. 开 AMP（`amp_level="O2"`，2.11 可试 `auto`），跑精度回归。
3. Profiler 采集，找 TopN 算子：
   - 小算子密集 → 图算融合（`MS_DEV_GRAPH_KERNEL_FLAGS`）、合并算子；
   - 单算子慢 → 换实现或上自定义算子。
4. 看数据等待：调并行度、预取、简化增强。
5. 内存紧张：`ms.runtime.set_memory(optimize_level="O1")` → 重计算 → offload。
6. 编译开销大：`MS_COMPILER_CACHE_ENABLE=1`。

## 6. 多卡优化顺序

1. 确认数据分片正确、`gradients_mean=True`。
2. 增大 per-device batch（提升计算/通信比）。
3. `comm_fusion` 融合梯度通信。
4. `enable_parallel_optimizer=True`（或 `AutoParallel.hsdp(optimizer_level="level2")`）降低显存与通信量。
5. 仍不达标：考虑半自动/自动并行、流水线并行、计算通信重叠。
   > ⚠️ 待核实：`parallel_speed_up_json_path` 中 `recompute_comm_overlap`、`matmul_grad_comm_overlap` 等开关在 2.11 的可用性（该参数已迁到 `AutoParallel.transformer_opt(file_path)`）。

## 7. 测量方法规范

```python
import time

# warmup
for _ in range(5):
    train_step(data, label)

# 计时
start = time.time()
for _ in range(50):
    train_step(data, label)
avg_ms = (time.time() - start) / 50 * 1000
```

- 必须 warmup（编译、缓存、内存池初始化都在前几步）。
- 固定输入 shape 与 batch；测多次取中位数，避免单次抖动。
- 昇腾异步执行，纯 Python 计时可能偏小；需要精确值用 Profiler 的 step 耗时。
- 记录环境（MindSpore/CANN/驱动/芯片），否则数据无法比较。

## 8. 常见误区

| 误区 | 问题 |
|---|---|
| 在 PyNative 下测性能 | 数据不代表图模式训练 |
| 只测 1 个 step | 含编译开销，严重偏大 |
| 同时改 AMP、batch、并行策略 | 收益无法归因 |
| 只看 step time 不看精度 | 加速可能来自精度损失 |
| 忽略数据侧耗时 | 设备利用率低时常见根因 |
| 用 `time.time()` 测异步算子 | 低估真实耗时 |
