# Profiler、内存与数据管道调优

## 1. Profiler 使用

### 1.1 全程采集

```python
import mindspore as ms

ms.set_context(mode=ms.GRAPH_MODE, device_target="Ascend")

# 必须在 model.train / 训练循环之前初始化
profiler = ms.Profiler(output_path="./profiler_data",
                       profile_memory=True)
profiler.start()
# ... 训练 ...
profiler.stop()
profiler.analyse()
```

### 1.2 只采集指定 step 区间（推荐）

```python
profiler = ms.Profiler(start_profile=False, output_path="./profiler_data")

for i, (data, label) in enumerate(dataset.create_tuple_iterator()):
    train_step(data, label)
    if i == 100:
        profiler.start()
    if i == 200:
        profiler.stop()

profiler.analyse()
```

- 跳过前若干 step（warmup + 编译）再采集，数据才有代表性。
- 多卡时按 rank 分别输出目录，避免文件互相覆盖：

```python
from mindspore.communication import get_rank
import os

output_path = os.path.join("profiler_data", f"rank_{get_rank()}")
profiler = ms.Profiler(start_profile=False, output_path=output_path)
```

### 1.3 离线解析已有数据

```python
from mindspore import Profiler

Profiler.offline_analyse(path="./profiler_data", pretty=False,
                         step_list=None, data_simplification=True)
```

- `step_list` 可只解析指定 step，减少解析时间。
- 解析产物用 MindStudio Insight 打开，查看 timeline、算子耗时、通信耗时、内存曲线。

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
| 内存优化级别 | `ms.set_context(memory_optimize_level="O1")` | 编译时间增加，可能影响性能 |
| 限制设备内存 | `ms.set_context(max_device_memory="30GB")` | 只是上限，不减少需求 |
| 虚拟内存 offload | `ms.set_context(memory_offload="ON")` | 有 H2D/D2H 开销，图编译等级为 O0 时不生效 |
| 重计算 | `cell.recompute()` | 计算换内存，step time 上升 |
| 优化器并行 | `enable_parallel_optimizer=True` | 通信增加，需多卡 |
| 混合精度 | `amp_level="O2"` | 精度风险 |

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
- 函数式写法可用 `ms.recompute(block, args)`（⚠️ 待核实起始版本与 `use_reentrant` 语义）。

其他：

```python
ms.set_context(max_call_depth=2000)     # 嵌套 Cell 太深导致栈溢出时
ms.set_context(memory_optimize_level="O1")
```

## 4. 数据管道调优

| 手段 | 写法 | 说明 |
|---|---|---|
| 并行度 | `map(..., num_parallel_workers=8)` | 与 CPU 核数匹配，过多会争抢 |
| 多进程 | `map(..., python_multiprocessing=True)` | 纯 Python 预处理重时有效 |
| 预取 | `ds.config.set_prefetch_size(16)` | 设备等待数据时调大 |
| 减少 Python 侧计算 | 用 `ds.vision.*` 代替自定义函数 | C++ 实现更快 |
| 固定 shape | `batch(..., drop_remainder=True)` | 避免重编译 |
| 数据下沉 | `Model.train(..., dataset_sink_mode=True)` | 减少 host-device 交互，要求静态 shape |

> ⚠️ 待核实：`dataset_sink_mode=True` 与动态 shape / 可变 batch 的组合限制，以及各版本默认值。

## 5. 单卡优化顺序（建议执行顺序）

1. 确认 `GRAPH_MODE`，`jit_level` 提到 `O2`（静态 shape）。
2. 开 AMP（`O2`），跑精度回归。
3. Profiler 采集，找 TopN 算子：
   - 小算子密集 → 图算融合、合并算子；
   - 单算子慢 → 换实现或上自定义算子。
4. 看数据等待：调并行度、预取、简化增强。
5. 内存紧张：`memory_optimize_level="O1"` → 重计算 → offload。
6. 编译开销大：`enable_compile_cache=True`。

## 6. 多卡优化顺序

1. 确认数据分片正确、`gradients_mean=True`。
2. 增大 per-device batch（提升计算/通信比）。
3. `comm_fusion` 融合梯度通信。
4. `enable_parallel_optimizer=True` 降低显存与通信量。
5. 仍不达标：考虑半自动/自动并行、流水线并行、计算通信重叠。
   > ⚠️ 待核实：`parallel_speed_up_json_path` 中 `recompute_comm_overlap`、`matmul_grad_comm_overlap` 等开关的可用版本与稳定性。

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
