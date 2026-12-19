# 分布式数据加载、缓存与数据侧性能（MindSpore 2.11.0）

> 所属子技能：[data-processing](../SKILL.md)。采样器与 batch 见 [sampler-and-batching.md](./sampler-and-batching.md)；并行模式与通信调优见 [performance-tuning](../../performance-tuning/SKILL.md)。

## 1. 多卡分片的两种写法

**写法 A：加载接口参数（最常用）**

```python
from mindspore.communication import init, get_rank, get_group_size

init()
rank_id, rank_size = get_rank(), get_group_size()

dataset = ds.MnistDataset("./data/train",
                          num_shards=rank_size,      # 卡数
                          shard_id=rank_id,          # 当前卡
                          shuffle=True,
                          num_parallel_workers=8)
```

**写法 B：`DistributedSampler`**

```python
sampler = ds.DistributedSampler(num_shards=rank_size, shard_id=rank_id, shuffle=True)
dataset = ds.MnistDataset("./data/train", sampler=sampler)
```

| 对比项 | `num_shards`/`shard_id` | `DistributedSampler` |
|---|---|---|
| 粒度 | 数据集级 | 采样器级（可与其他 sampler 组合逻辑叠加） |
| `shuffle` | 由加载接口参数控制 | 由 sampler 参数控制 |
| 适用 | 一般数据并行 | 需要自定义采样规则时 |

约束：

- 各卡必须加载**同一份数据**，只靠分片切分；各卡读不同目录会破坏训练语义。
- 分片是"按索引取模"，要求 `rank_size` 与实际进程数一致（`msrun` / `mpirun` 拉起的 `device_num`）。
- `get_rank()`/`get_group_size()` 必须在 `communication.init()` 之后调用。
- 与 `Model.train(dataset_sink_mode=True)` 组合时，确保每卡 batch 数一致（`drop_remainder=True`）。

## 2. 共享内存与进程间传递

`GeneratorDataset` 与 `map` 的多进程模式通过共享内存队列传数据，相关参数与报错：

| 现象 | 原因 | 处理 |
|---|---|---|
| `Using shared memory queue, but rowsize is larger than allocated memory ...` | 单条数据超过 `max_rowsize` | 按提示调大 `max_rowsize`，或设为 `None` |
| 多进程训练内存持续上涨 | 子进程 Copy-On-Write 复制父进程大对象 | 精简 `__init__` 成员、改 NumPy/Pandas/PyArrow 结构、或 `python_multiprocessing=False` |
| 启动即报 pickle 错误 | 数据集对象不可序列化 | 移除文件句柄/锁，改惰性打开 |

- `python_multiprocessing=True`：多进程，适合 CPU 密集型预处理；`False`：多线程，适合 IO 密集型。
- 子进程数由 `num_parallel_workers` 决定，内存估算约为 `(num_parallel_workers + 1) × 父进程占用`。

## 3. 单节点数据缓存

适用于"远端数据反复读取"或"增强固定、可复用"的场景。

```bash
# 1) 启动缓存服务（Linux；客户端与服务端必须在同一节点）
dataset-cache --start
dataset-cache -g                 # 创建并获取 session id
dataset-cache --list_sessions    # 查看会话
dataset-cache --destroy_session <session_id>
dataset-cache --stop
```

```python
import os
import mindspore.dataset as ds

session_id = int(os.popen('dataset-cache --list_sessions | tail -1 '
                          '| awk -F " " \'{{print $1;}}\'').read())
cache = ds.DatasetCache(session_id=session_id, size=0, spilling=False)

# 挂在加载上：缓存原始数据
dataset = ds.ImageFolderDataset("./data/train", cache=cache)

# 或挂在 map 上：缓存增强后的结果
dataset = dataset.map(operations=transforms, input_columns="image", cache=cache)
```

`DatasetCache` 常用参数：

| 参数 | 含义 |
|---|---|
| `session_id` | 缓存会话 id，由 `dataset-cache -g` 生成 |
| `size` | 内存缓存上限（0 表示由服务端策略管理） |
| `spilling` | 内存不足时是否溢写到磁盘 |
| `num_connections` | 与服务端的 TCP 连接数，默认 12 |

注意：

- 缓存服务只支持**单节点**（客户端与服务端同机）。
- 使用前建议把交换空间调大（官方建议 100GB 以上），否则容易把机器压垮。
- 缓存按"数据 + 算子参数"命中，改了增强参数就会失效重算。

## 4. 数据侧性能调优清单

按"先定位、再调参"的顺序：

1. **确认瓶颈在数据侧**：用 Profiler 的 `data_process=True` 采集，或单独计时遍历数据集；若设备利用率高、数据等待低，不要盲目调 `num_parallel_workers`。
2. **提高并行度**：加载接口与 `map` 的 `num_parallel_workers` 默认都是 8，按 CPU 核数上调，观察 CPU 是否打满。
3. **合并变换**：一次 `map` 传 `vision.Compose([...])`，减少 map 之间的队列与上下文切换。
4. **用融合算子**：单机多卡 CPU 占用高时 `export OPTIMIZE=true`，框架会启用融合类变换（如 `RandomResizedCrop` 替代 `RandomResize`+`RandomCrop`）。
5. **Python 预处理**：能改成内置 transform 就改；必须用 Python 时选对 `python_multiprocessing`，并控制 `max_rowsize`。
6. **混洗成本**：`shuffle(buffer_size=n)` 的 `buffer_size` 越大混洗越充分、内存占用越高。
7. **缓存**：远端/重复读取用 `DatasetCache`；推理场景收益最明显。
8. **NUMA 绑核**：多路 CPU 机器上设 `MS_ENABLE_NUMA=True`（数据集级用 `DATASET_ENABLE_NUMA=True`）。
9. **数据格式**：自定义格式长期使用先转 MindRecord；避免大量小文件随机读。
10. **下沉与预取**：`Model.train(dataset_sink_mode=True)` 减少 host-device 交互；下沉要求静态 shape。

> ⚠️ 待核实：`mindspore.dataset` 的全局配置接口（如 `ds.config.set_prefetch_size` / `set_num_parallel_workers` / `set_numa_enable`）在 2.11 的确切名称与默认值——2.11 数据处理教程未列出这些全局配置，使用前查 `mindspore.dataset.config` API 页。

## 5. 数据侧问题排查表

| 现象 | 可能原因 | 排查动作 |
|---|---|---|
| 设备利用率低、step 等数据 | 并行度不足 / 增强过重 / 磁盘慢 | 提 `num_parallel_workers`、`Compose` 合并、`OPTIMIZE=true`、看磁盘 IO |
| CPU 打满但吞吐不涨 | 进程/线程争抢、变换重复计算 | 减少 `map` 次数、改多进程、开缓存 |
| 每卡吞吐差异大 | 分片后样本长度不均、共享存储带宽争抢 | 混洗后再分片、按长度分桶、改用本地盘 |
| 训练早期正常、后期变慢 | 缓存命中下降 / 内存不足触发溢写 | 检查缓存配置与内存水位 |
| 多卡结果与单卡不一致 | 分片错误或各卡数据不同 | 校验 `shard_id`、统计各卡样本数之和 |
| 尾 batch 报 shape 错误 | `drop_remainder=False` | 训练改 `True` |

## 6. 验证

```python
from mindspore.communication import get_rank, get_group_size

# 1) 分片校验：各卡样本数之和 == 全集
print("rank", get_rank(), "size", get_group_size(),
      "batches", dataset.get_dataset_size())

# 2) 吞吐：单独遍历数据集计时
import time
t0 = time.time()
n = 0
for _ in dataset.create_tuple_iterator():
    n += 1
print("batches/s:", n / (time.time() - t0))

# 3) 数据准备耗时占比：Profiler data_process=True，见 performance-tuning
```

- 数据侧吞吐应明显高于训练 step 速率（一般留 20% 余量），否则就是潜在瓶颈。
- 多卡验证要在真实启动方式（`msrun`/`mpirun`）下做，单进程模拟无法暴露分片与通信问题。
