---
name: mindspore-data-processing
description: MindSpore 2.11.0 数据处理子技能。覆盖数据集加载（内置数据集、MindRecord/TFRecord/CSV 标准格式、GeneratorDataset 自定义）、常见 vision/text/audio 变换与自定义 map、采样器（Random/WeightedRandom/SubsetRandom/PK/Distributed）、batch 与 pipeline 组装、分布式数据分片、单节点数据缓存与数据侧性能调优。当用户要搭数据管道、写自定义 Dataset、做变长序列分桶、多卡分片，或数据加载成为训练瓶颈时使用。
version: 1.2.0
author: YuYan
license: MIT (完整条款见仓库根 LICENSE.md)
---

# 数据处理（MindSpore 2.11.0 `mindspore.dataset`）

> 所属总技能：[mindspore](../../SKILL.md)。本子技能只负责"数据从磁盘到 batch"这一段；网络、训练闭环见 [model-development](../model-development/SKILL.md)，多卡并行策略见 [performance-tuning](../performance-tuning/SKILL.md)。

## 1. 目标

产出可运行、可验证的数据管道：**加载 → 变换 → 采样/分片 → batch → 迭代器**，并给出数据侧吞吐的度量与优化手段，避免"设备等数据"。

## 2. 适用与不适用

**适用**

- 选择数据集加载方式：内置数据集、标准格式（MindRecord/TFRecord/CSV）、Python 自定义数据源。
- 编写 `GeneratorDataset` 与自定义 `Dataset` 类（可随机访问 / 可迭代 / 生成器）。
- 组合 vision / text / audio 变换，写自定义 `map` / `batch` 函数。
- 选择 sampler、做数据分片（`num_shards`/`shard_id` 或 `DistributedSampler`）。
- 处理变长序列分桶、`drop_remainder`、`repeat` 与下沉模式的配合。
- 数据侧性能优化：并行度、多进程、融合算子、`Compose`、缓存、NUMA。

**不适用**

- 网络定义、损失、优化器、训练循环 → [model-development](../model-development/SKILL.md)。
- 多卡并行模式选择、通信调优 → [performance-tuning](../performance-tuning/SKILL.md)。
- 自定义算子（含数据侧 kernel）→ [custom-operator](../custom-operator/SKILL.md)。

## 3. 输入信息

动手前确认（缺失时先问或给出默认假设并标注）：

1. MindSpore 版本、`device_target`（决定是否使用 `num_shards` 与共享内存）。
2. 数据形态：图像/文本/音频/表格；样本数、单样本大小、是否变长。
3. 存储位置：本地磁盘、共享存储、OBS；是否是远端数据（决定是否用缓存）。
4. 训练侧约束：batch size、是否 `dataset_sink_mode`、是否多卡、是否有动态 shape。
5. 预处理在哪里做：dataset 管道（CPU 侧）还是网络里（设备侧）。

## 4. 工作流

### 步骤 1：判定加载方式

| 数据情况 | 选择 | 说明 |
|---|---|---|
| 公开/常用数据集（MNIST、CIFAR-10、ImageFolder、VOC、IWSLT2017、LJSpeech…） | 对应 `ds.*Dataset` | 性能最好，优先选 |
| 已是 MindRecord | `ds.MindDataset` | 大文件、随机访问友好 |
| TFRecord / CSV | `ds.TFRecordDataset` / `ds.CSVDataset` | 标准格式直接读 |
| 自定义格式、内存数据、复杂预处理 | `ds.GeneratorDataset` | 灵活，但要走 Python，注意多进程开销 |
| 纯随机数据（压测、占位） | `ds.RandomDataset` | 只用于验证管线 |

- 常用参数：`columns_list`（选列）、`num_parallel_workers`（默认 8）、`shuffle`（默认 True）、`num_shards`/`shard_id`（分片）。
- 自定义格式且追求性能时，官方建议先转 MindRecord 再用 `MindDataset` 加载；算法验证阶段才用 `GeneratorDataset`。
- MindRecord 的 schema 定义、`FileWriter` 写入、`Dataset.save` / `*ToMR` 转存与 `MindDataset` 回读校验，见 [data-pipeline.md](./references/data-pipeline.md) 第 4 节。
- 细节与代码见 [data-pipeline.md](./references/data-pipeline.md)。

### 步骤 2：组装变换

```python
import mindspore as ms
import mindspore.dataset as ds
from mindspore.dataset import vision, transforms

dataset = ds.ImageFolderDataset("./data/train", shuffle=True, num_parallel_workers=8)
dataset = dataset.map(
    operations=vision.Compose([
        vision.Decode(),
        vision.RandomResizedCrop((224, 224)),
        vision.RandomHorizontalFlip(),
        vision.Rescale(1.0 / 255.0, 0.0),
        vision.Normalize(mean=(0.485, 0.456, 0.406), std=(0.229, 0.224, 0.225)),
        vision.HWC2CHW(),
    ]),
    input_columns="image",
    num_parallel_workers=8,
)
dataset = dataset.map(operations=transforms.TypeCast(ms.int32), input_columns="label")
```

- 变换模块划分：图像 `mindspore.dataset.vision`、文本 `mindspore.dataset.text`、音频 `mindspore.dataset.audio`、通用 `mindspore.dataset.transforms`。
- 不知道该用哪个变换时，先查 [transforms-cheatsheet.md](./references/transforms-cheatsheet.md)：vision / text / audio 三类各 10 个高频变换 + 用途 + 三段组合模板。
- **一次 `map` 传一组操作（`Compose`）** 比多次 `map` 更省 CPU 竞争，单机多卡时尤其明显。
- 自定义 Python 变换直接传函数给 `map`；返回 dict 也支持（见官方"数据处理管道支持 Python 对象"）。
- 只需处理单条数据、不建 pipeline 时，可用"轻量化模式"直接调用变换对象。

### 步骤 3：采样与分片

| 需求 | Sampler |
|---|---|
| 随机打散 | `ds.RandomSampler(replacement=False, num_samples=...)` |
| 类别不均衡，按权重采样 | `ds.WeightedRandomSampler(weights, num_samples=...)` |
| 只在指定索引集合里采样 | `ds.SubsetRandomSampler(indices, num_samples=...)` |
| 度量学习，每类取 K 个 | `ds.PKSampler(num_val=..., class_column=..., num_samples=...)` |
| 分布式按卡分片 | `ds.DistributedSampler(num_shards, shard_id, shuffle)` |
| 两阶段采样（先类后样本） | `ds.SubsetSampler` + 自定义逻辑 |
| 特殊规则 | 继承 `ds.Sampler` 实现 `__iter__`，或提供 `__getitem__`/`__len__` |

- 加载接口的 `shuffle`/`num_shards`/`shard_id` 与传入 `sampler` **不要重复设置**：传了 `sampler` 就以 sampler 为准。
- `DistributedSampler` 的分片是"按索引取模"，与 `num_shards/shard_id` 效果等价；多卡场景选一种即可。
- 采样器细节见 [sampler-and-batching.md](./references/sampler-and-batching.md)。

### 步骤 4：batch 与迭代器

```python
dataset = dataset.batch(batch_size=32, drop_remainder=True)

for image, label in dataset.create_tuple_iterator():
    ...
# 或按列名取
for item in dataset.create_dict_iterator():
    image, label = item["image"], item["label"]
```

- `batch(..., per_batch_map=fn)` 可自定义整 batch 逻辑（如 batch 内混合、随机遮挡）。
- `drop_remainder=True` 丢掉尾 batch：图模式/下沉场景建议开启，避免形状变化触发重编译。
- `repeat(n)` 与 `Model.train(epoch=n)` **只用其一**，否则实际 epoch 翻倍。
- `create_dict_iterator(num_epochs=1, output_numpy=False)`：`output_numpy=True` 会打断数据下沉。
- `get_dataset_size()` 返回一个 epoch 的 batch 数，常用于日志与学习率调度。

### 步骤 5：多卡分片与数据缓存

```python
from mindspore.communication import get_rank, get_group_size

rank_id, rank_size = get_rank(), get_group_size()
dataset = ds.MnistDataset("./data/train", num_shards=rank_size, shard_id=rank_id,
                          shuffle=True, num_parallel_workers=8)
```

- 必须先 `mindspore.communication.init()`；各卡应加载**同一份**数据，仅靠分片切分。
- 数据在远端或需要重复多 epoch 读取时，用单节点缓存：先 `dataset-cache --start`，再用 `ds.DatasetCache(session_id=..., size=0, spilling=False)` 挂到加载或 `map` 上。
- 细节见 [distributed-and-cache.md](./references/distributed-and-cache.md)。

### 步骤 6：数据侧性能与验证

| 手段 | 配置 | 说明 |
|---|---|---|
| 提高加载/变换并行度 | `num_parallel_workers`（加载默认 8，`map` 默认 8） | 按 CPU 核数与实际占用调，不是越大越好 |
| Python 预处理多进程 | `python_multiprocessing=True`（`GeneratorDataset` 默认 True） | CPU 密集用多进程、IO 密集用多线程；注意内存放大 |
| 增大进程间传递缓冲 | `max_rowsize`（共享内存队列） | 出现 `rowsize is larger than allocated memory` 时调大或设 `None` |
| 融合算子 | `export OPTIMIZE=true` | 单机多卡 CPU 占用高时启用 |
| 合并变换 | `vision.Compose([...])` 一次 map | 降低 CPU 竞争 |
| 混洗缓冲区 | `shuffle(buffer_size=n)` | 混洗不足调大，内存吃紧调小 |
| 数据缓存 | `ds.DatasetCache` | 远端/重复读取场景，需先起缓存服务 |
| NUMA 绑核 | 环境变量 `MS_ENABLE_NUMA=True` / `DATASET_ENABLE_NUMA=True` | 多路 CPU 机器上提升吞吐 |

验证方式（缺一不可）：

1. **形状/类型**：取 1 个 batch，打印每个字段的 shape 与 dtype。
2. **语义**：可视化或打印若干样本，确认图像与标签对应、增强顺序正确。
3. **吞吐**：单独遍历数据集计时，或开 Profiler 的 `data_process=True` 看数据准备耗时占比。
4. **多卡**：确认各卡 `shard_id` 不同、每卡样本数之和等于全集（无重复、无丢失）。

## 5. 版本与差异说明

- `mindspore.dataset` 的常用接口（`*Dataset`、`GeneratorDataset`、`map`、`batch`、`create_*_iterator`）在 2.11.0 **未见破坏性变更**；数据处理被明确分为 **Pipeline 模式**（并发流水线，训练用）与 **轻量化模式**（单样本直接调用变换，调试/推理用）。差异全量见 [主 SKILL §2.1 版本差异总表](../../SKILL.md#ver-diff)。
- 数据侧性能优化以 `num_parallel_workers`、`python_multiprocessing`、`max_rowsize`、`OPTIMIZE=true`、缓存为主；旧版提到的 "MindSpore Dataset 自动调优（autotune）" 未在 2.11 数据处理教程中展开，使用前查 `mindspore.dataset` API。

> ⚠️ 待核实：自动数据增强（`dataset/augment`）与"自动调优"类能力在 2.11 的入口与可用性（doc-sources #32）。

- 环境变量类开关（NUMA、共享内存等）见 [environment-and-versions.md](../../references/environment-and-versions.md) 与官方环境变量清单。

## 6. 输出模板

```markdown
## 结论
[加载方式 + 变换方案 + 是否分片/缓存，关键前提]

## 前置条件
- MindSpore: 2.11.0；device_target: <Ascend/GPU/CPU>；单卡/多卡

## 代码
[完整的 create_dataset()：加载 / map / sampler / batch / 迭代器]

## 验证
1. 形状：batch 内各字段 shape/dtype
2. 语义：样本与标签对应正确
3. 吞吐：<命令或 Profiler data_process 结果>
4. 多卡：各卡 shard_id 与样本数校验

## 待核实
- [列出本次涉及的 ⚠️ 待核实 条目]
```

## 7. 自检

- [ ] 加载方式与数据形态匹配（能内置就内置，自定义格式优先考虑 MindRecord）。
- [ ] `map` 的 `input_columns` 与 `get_col_names()` 一致。
- [ ] 同一次 `map` 尽量用 `Compose` 合并多个变换。
- [ ] `shuffle`/`sampler`/`num_shards` 三者不冲突、不重复。
- [ ] 图模式或下沉场景使用 `drop_remainder=True`。
- [ ] `repeat` 与 `Model.train(epoch=...)` 未叠加。
- [ ] 多进程模式下已检查成员变量内存放大与可序列化性。
- [ ] 已给出形状、语义、吞吐、多卡四项验证中的至少两项。

## 8. 参考文件

- [data-pipeline.md](./references/data-pipeline.md)：加载方式、标准管线顺序、`GeneratorDataset` 写法、MindRecord 生成与回读、迭代器、常见报错。
- [sampler-and-batching.md](./references/sampler-and-batching.md)：各类 sampler、自定义 sampler、`batch`/`per_batch_map`、变长序列分桶、管线顺序陷阱。
- [distributed-and-cache.md](./references/distributed-and-cache.md)：`num_shards` 与 `DistributedSampler`、共享内存与 `max_rowsize`、数据缓存服务、性能排查表。
- [transforms-cheatsheet.md](./references/transforms-cheatsheet.md)：vision / text / audio 三类高频变换速查（含用途）、通用组合、三段典型管线模板。
