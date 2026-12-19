# 数据管道（mindspore.dataset，MindSpore 2.11.0）

> **2.11 说明**：`mindspore.dataset` 的常用接口（`*Dataset`、`GeneratorDataset`、`map`、`batch`、`create_*_iterator`）在 2.11 未见破坏性变更，本文写法可直接用于 2.11.0。与旧版相关的变化集中在运行上下文：设备由 `ms.set_device("Ascend", 0)` 设置，而不是 `set_context(device_target=...)`。

## 1. 两种数据来源

| 来源 | 入口 | 适用 |
|---|---|---|
| 内置数据集 | `ds.MnistDataset`、`ds.Cifar10Dataset`、`ds.ImageFolderDataset`、`ds.VOCDataset`、`ds.MindDataset` | 标准数据集目录/公开数据集 |
| 自定义数据源 | `ds.GeneratorDataset`（基于 Python 可迭代对象或 `Dataset` 类） | 内存数据、特殊格式、需要复杂预处理 |

内置数据集的第一个参数是数据路径，之后是管线参数（`shuffle`、`num_shards`、`shard_id`、`num_parallel_workers` 等）。

## 2. 标准管线顺序

**shuffle → map（数据增强/类型转换）→ batch → （可选）repeat**

```python
import mindspore as ms
import mindspore.dataset as ds
from mindspore.dataset import vision, transforms

dataset = ds.ImageFolderDataset("./data/train", shuffle=True, num_parallel_workers=8)

dataset = dataset.map(
    operations=[
        vision.Decode(),
        vision.RandomResizedCrop((224, 224)),
        vision.RandomHorizontalFlip(),
        vision.Rescale(1.0 / 255.0, 0.0),
        vision.Normalize(mean=(0.485, 0.456, 0.406), std=(0.229, 0.224, 0.225)),
        vision.HWC2CHW(),
    ],
    input_columns="image",
    num_parallel_workers=8,
)

dataset = dataset.map(
    operations=transforms.TypeCast(ms.int32),
    input_columns="label",
)

dataset = dataset.batch(batch_size=32, drop_remainder=True)
```

要点：

- `map` 的 `input_columns`/`output_columns` 必须与数据集列名一致，列名用 `dataset.get_col_names()` 查看。
- 图像增强统一在 `mindspore.dataset.vision`，数值/类型变换在 `mindspore.dataset.transforms`。
- `drop_remainder=True` 丢掉最后一个不完整 batch，避免图模式下形状变化触发重编译。
- `repeat(n)` 会把数据集复制 n 份；与 `Model.train(epoch=n)` 叠加会导致实际训练 epoch 翻倍，**二者只用其一**。

## 3. 自定义 Dataset

```python
import numpy as np
import mindspore.dataset as ds


class MyDataset:
    def __init__(self, data_dir, transform=None):
        self.items = [...]          # 样本索引，例如文件路径列表
        self.transform = transform

    def __getitem__(self, index):
        image = ...                 # 返回 numpy.ndarray 或 mindspore.Tensor
        label = ...
        if self.transform is not None:
            image = self.transform(image)
        return image, label

    def __len__(self):
        return len(self.items)


dataset = ds.GeneratorDataset(
    source=MyDataset("./data"),
    column_names=["image", "label"],
    shuffle=True,
    num_parallel_workers=4,
    python_multiprocessing=True,   # 预处理重时开启
)
dataset = dataset.batch(32, drop_remainder=True)
```

要点：

- `__getitem__` 返回的顺序必须与 `column_names` 一一对应。
- 返回值建议统一为 `numpy.ndarray`（dtype 明确）或 `mindspore.Tensor`；混用 list/tuple 容易触发类型推断问题。
- `python_multiprocessing=True` 时，Dataset 对象需可被 pickle；有文件句柄、锁等成员时容易失败，此时改用 `num_parallel_workers=1` 或把资源改为懒加载。

## 4. 迭代方式

```python
# 字典迭代：按列名取值
for item in dataset.create_dict_iterator():
    image, label = item["image"], item["label"]

# 元组迭代：按列序取值，自定义训练循环常用
for image, label in dataset.create_tuple_iterator():
    ...

# 直接迭代 dataset 也是元组形式
for image, label in dataset:
    ...
```

- `create_dict_iterator(num_epochs=1, output_numpy=False)` 可控制迭代轮数与输出类型；`output_numpy=True` 时输出 NumPy，但会打断图模式下的数据下沉。
- `get_dataset_size()` 返回一个 epoch 的 batch 数，常用于日志与调度。

## 5. 性能相关参数

| 参数/接口 | 作用 | 建议 |
|---|---|---|
| `num_parallel_workers` | map/batch 的并行度 | 起点 4~8，按 CPU 核数调 |
| `python_multiprocessing` | 用多进程而非多线程执行 `map` | 预处理是 Python 重计算时开启 |
| `ds.config.set_prefetch_size(n)` | 预取 batch 数 | 吞吐不足、设备等数据时调大 |
| `per_batch_map` | 对每个 batch 做整体处理 | 需要 batch 内组合/随机裁剪策略时 |
| `drop_remainder` | 丢弃尾 batch | 图模式训练建议 `True` |
| `bucket_by_sequence_length` | 变长序列按长度分桶 | NLP 任务，减少 padding 浪费（参数随版本变化，用前查 API） |

## 6. 多卡数据分片

```python
from mindspore.communication import get_rank, get_group_size

rank_id, rank_size = get_rank(), get_group_size()
dataset = ds.MnistDataset("./data/train",
                          num_shards=rank_size,
                          shard_id=rank_id,
                          shuffle=True)
```

- 必须先 `mindspore.communication.init()`，否则 `get_rank()` 在单进程下不可用。
- 各卡应加载**同一份数据集**，仅靠 `num_shards/shard_id` 切分；各卡加载不同文件会破坏训练语义。
- 详见 [performance-tuning/references/distributed-training.md](../../performance-tuning/references/distributed-training.md)。

## 7. 常见错误

| 现象 | 原因 | 处理 |
|---|---|---|
| `KeyError`/`Column ... not found` | `input_columns` 拼写与列名不一致 | `print(dataset.get_col_names())` |
| `map` 后数据类型变成 float64 | NumPy 默认为 float64 | `astype(np.float32)` 或加 `TypeCast(ms.float32)` |
| 训练中途报 shape 不一致 | 最后一个 batch 大小不同 | `drop_remainder=True` |
| 开了多进程后卡死/报 pickle 错误 | Dataset 含不可序列化成员 | 关闭 `python_multiprocessing` 或改为惰性初始化 |
| 数据加载占满 CPU、GPU/NPU 利用率低 | 预处理过重或并行度不足 | 简化增强、提高 `num_parallel_workers`、预取 |
| 训练 loss 抖动异常、样本重复 | `shuffle` 与 `repeat` 顺序不当 | 先 `shuffle` 后 `batch`，`repeat` 谨慎使用 |

## 8. 数据管道自检

1. `get_col_names()`、`get_dataset_size()`、单个 batch 的 shape/dtype 是否符合预期。
2. 取 1 个 batch 可视化/打印，确认标签与图像对应关系正确。
3. 关掉增强再跑一遍，排除增强引入的错误。
4. 多卡时确认各卡 `rank_id` 不同、`shard_id` 正确传入。
