# 数据加载与管道组装（mindspore.dataset，MindSpore 2.11.0）

> 所属子技能：[data-processing](../SKILL.md)。本文管"加载 → 变换 → batch → 迭代器"；采样器见 [sampler-and-batching.md](./sampler-and-batching.md)，多卡与缓存见 [distributed-and-cache.md](./distributed-and-cache.md)。

> **2.11 结论**：`mindspore.dataset` 常用接口在 2.11 未见破坏性变更，本文写法可直接用；设备用 `ms.set_device()` 设置。差异全量见 [主 SKILL §2.1 版本差异总表](../../../SKILL.md#ver-diff)。

## 1. 加载方式

| 类别 | 接口 | 适用 |
|---|---|---|
| 标准格式数据集 | `MindDataset`、`TFRecordDataset`、`CSVDataset` | 已有 MindRecord / TFRecord / CSV |
| 自定义数据集 | `GeneratorDataset`、`RandomDataset` | 自定义 DataLoader、内存数据、压测占位 |
| 常用数据集 | `ImageFolderDataset`、`Cifar10Dataset`、`MnistDataset`、`VOCDataset`、`IWSLT2017Dataset`、`LJSpeechDataset` | 公开数据集，性能最好 |

加载接口的常用参数：

| 参数 | 含义 | 默认 |
|---|---|---|
| `columns_list` | 只加载指定列（部分接口支持） | `None`（全列） |
| `num_parallel_workers` | 读取并发数 | 8 |
| `shuffle` | 是否混洗 | `True` |
| `num_shards` / `shard_id` | 数据分片（多卡） | `None`（不分片） |
| `sampler` | 自定义采样器（与 `shuffle`/分片互斥使用） | `None` |

**选择顺序**：内置数据集接口 → MindRecord（大数据量、随机访问）→ `GeneratorDataset`（自定义格式/算法验证）。自定义格式长期使用时，建议先转 MindRecord 再加载。

## 2. 标准管线顺序

**加载 → shuffle / sampler → map（数据增强、类型转换）→ batch →（可选）repeat → 迭代器**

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
- 图像变换在 `mindspore.dataset.vision`，数值/类型变换在 `mindspore.dataset.transforms`，文本在 `mindspore.dataset.text`，音频在 `mindspore.dataset.audio`。
- 同一次 `map` 里传多个操作（或用 `vision.Compose` 包起来）比拆成多次 `map` 更省 CPU；单机多卡时差异明显。
- `drop_remainder=True` 丢掉最后一个不完整 batch，避免图模式下形状变化触发重编译。
- `repeat(n)` 会把数据集复制 n 份；与 `Model.train(epoch=n)` 叠加会导致实际训练 epoch 翻倍，**二者只用其一**。

### 2.1 数据集级操作速查

| 方法 | 作用 |
|---|---|
| `shuffle(buffer_size)` | 缓冲区混洗；混洗不足调大 `buffer_size`，内存吃紧调小 |
| `filter(predicate, input_columns)` | 按条件过滤样本 |
| `skip(n)` / `take(n)` | 跳过前 n 条 / 只取前 n 条 |
| `split(sizes, randomize)` | 切分为训练/验证集 |
| `project(columns)` / `rename(...)` | 选列排序 / 重命名列 |
| `concat(datasets)` / `zip(datasets)` | 串联 / 并联组合数据集 |
| `save(file_name, file_type)` | 存成 MindRecord |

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
    max_rowsize=64,                # 进程间共享内存的单条数据缓冲（单位见 API 页）
)
dataset = dataset.batch(32, drop_remainder=True)
```

`GeneratorDataset` 支持三种数据源：

| 数据源形态 | 需要实现 | 示例 |
|---|---|---|
| 可随机访问对象 | `__getitem__` + `__len__` | 上面的 `MyDataset` |
| 可迭代对象 | `__iter__` | 自定义迭代器类 |
| 生成器函数 | `yield` 逐条产出 | `def gen(): yield (np.array([i]),)` |

> ⚠️ 待核实：`max_rowsize` 的单位与默认值（2.11 教程未给出，按 API 页确认，见 doc-sources #31）。

要点：

- `__getitem__` 返回的顺序必须与 `column_names` 一一对应；返回单个值也要写成元组。
- 返回值建议统一为 `numpy.ndarray`（dtype 明确）或 `mindspore.Tensor`；混用 list/tuple 容易触发类型推断问题。
- `python_multiprocessing=True` 时，Dataset 对象需可被 pickle；有文件句柄、锁等成员时容易失败，此时改用 `num_parallel_workers=1` 或把资源改为懒加载。
- `python_multiprocessing=True`（默认）+ `num_parallel_workers>1` 会走多进程：子进程按 Copy-On-Write 继承成员变量，`__init__` 里的大列表（如全量文件名）会被放大 `(子进程数+1)` 倍，可能 OOM。解决：成员变量换成 NumPy/Pandas/PyArrow 对象、减少元数据、或改多线程。

## 4. MindRecord 生成与回读

自定义格式（大量小文件、二进制样本）长期使用时应先转 MindRecord，再用 `MindDataset` 读取：文件由**数据文件 + 索引文件（`.db`）**组成，支持随机访问、分片与高效编解码。单文件建议 **小于 20G**，大数据集按 `shard_num` 分片；数据文件与索引文件都不支持重命名。

### 4.1 定义 schema

schema 是「字段名 → {type, shape}」的字典，`type` 支持标量/二进制类型（`string`、`int32`、`int64`、`bytes` 等），变长数组用 `shape: [-1]` 表示：

```python
cv_schema = {
    "file_name": {"type": "string"},
    "label": {"type": "int32"},
    "data": {"type": "bytes"},          # 二进制图像内容
}

nlp_schema = {
    "input_ids": {"type": "int64", "shape": [-1]},   # 变长序列
    "label": {"type": "int32"},
}
```

> ⚠️ 待核实：schema 支持的完整类型集合（如 `float32`/`float64`/`bool`/多维 `shape`）在 2.11 API 页的写法，按 `FileWriter.add_schema` 文档确认（doc-sources #34）。

### 4.2 用 `FileWriter` 写入

```python
from io import BytesIO
from PIL import Image
from mindspore.mindrecord import FileWriter

writer = FileWriter("train.mindrecord", shard_num=1, overwrite=True)
writer.add_schema(cv_schema, "it is a cv dataset")   # 第二个参数是数据集描述
writer.add_index(["file_name", "label"])             # 可选：按标量字段建索引

data = []
for i in range(100):
    buf = BytesIO()
    Image.new("RGB", ((i + 1) * 10, (i + 1) * 10), (255, 255, 255)).save(buf, "JPEG")
    data.append({"file_name": f"{i + 1}.jpg", "label": i + 1, "data": buf.getvalue()})

    if len(data) == 10:                 # 分批写，避免一次性占满内存
        writer.write_raw_data(data)
        data = []
if data:
    writer.write_raw_data(data)
writer.commit()                         # 必须 commit，否则数据不落盘
```

- `write_raw_data(list_of_dict)` 一次写一批，字段必须与 schema 完全对应；`commit()` 之后才能读取。
- 一个 writer 对应一组分片文件；`shard_num>1` 时自动切成多个 `.mindrecord`。
- 需要加密时用 `mindspore.mindrecord.set_enc_key` / `set_enc_mode`（写入前）与 `set_dec_mode`（读取前）。

### 4.3 现成数据集转存

两种省事方式：

```python
# 方式一：Dataset.save —— 任意已加载的 Dataset 直接落盘
dataset = ds.Cifar10Dataset("./cifar-10-batches-bin/")
dataset.save("cifar10.mindrecord")

# 方式二：*ToMR 转换类（面向原始数据集目录）
from mindspore.mindrecord import Cifar10ToMR
Cifar10ToMR("./cifar-10-batches-bin/", "./cifar10.mindrecord")
```

2.11 提供的转换类：`Cifar10ToMR`、`Cifar100ToMR`、`CsvToMR`、`ImageNetToMR`、`MnistToMR`、`TFRecordToMR`；另有 `FileReader`（读取原始记录）、`MindPage`（分页读取）。

> ⚠️ 待核实：除 `Cifar10ToMR(source, destination)` 外，其余 `*ToMR` 的构造参数（如 `CsvToMR` 的 `columns_list`、`TFRecordToMR` 的 schema 文件）需按 `mindspore.mindrecord` API 页确认（doc-sources #34）。

### 4.4 用 `MindDataset` 回读校验

```python
from mindspore.dataset import MindDataset, vision

dataset = MindDataset(dataset_files="train.mindrecord", shuffle=False,
                      columns_list=["file_name", "label", "data"], num_parallel_workers=4)

print(dataset.get_col_names())        # ['file_name', 'label', 'data']
print(dataset.get_dataset_size())     # 应为写入条数（100）

# 抽样核对内容与 dtype
for item in dataset.create_dict_iterator(output_numpy=True):
    print(item["file_name"], item["label"], item["data"][:4])
    break

# 二进制字段需要自行解码后再送入网络
dataset = dataset.map(operations=vision.Decode(), input_columns=["data"])
```

校验清单（转存后必须做）：

1. `get_dataset_size()` 与源数据条数一致；
2. `get_col_names()` 与 schema 字段一致、顺序符合预期；
3. 抽样对比首/中/尾样本与原数据（数值、dtype、形状）；
4. 分片写入时逐片 `MindDataset(dataset_files=[...])` 汇总条数等于全集；
5. 多卡读取时用 `num_shards`/`shard_id` 或 `sampler=ds.DistributedSampler(...)`，不要每卡读全量。

## 5. 迭代方式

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
- `get_dataset_size()` 返回一个 epoch 的 batch 数，常用于日志与学习率调度。
- 需要在管道里保留任意 Python 对象（如 tokenizer 输出、dict 结构）时，见官方"数据处理管道支持 Python 对象"与 `python_objects` 教程。

## 6. 常见错误

| 现象 | 原因 | 处理 |
|---|---|---|
| `KeyError`/`Column ... not found` | `input_columns` 拼写与列名不一致 | `print(dataset.get_col_names())` |
| `map` 后数据类型变成 float64 | NumPy 默认为 float64 | `astype(np.float32)` 或加 `TypeCast(ms.float32)` |
| 训练中途报 shape 不一致 | 最后一个 batch 大小不同 | `drop_remainder=True` |
| 开了多进程后卡死/报 pickle 错误 | Dataset 含不可序列化成员 | 关闭 `python_multiprocessing` 或改为惰性初始化 |
| 多进程内存持续上涨直至 OOM | 子进程 Copy-On-Write 放大成员变量 | 精简 `__init__` 数据、换 NumPy 结构、或改多线程 |
| 日志提示 `rowsize is larger than allocated memory` | 共享内存单条数据超限 | 调大 `max_rowsize` 或设 `None` |
| 数据加载占满 CPU、GPU/NPU 利用率低 | 预处理过重或并行度不足 | 简化增强、提高 `num_parallel_workers`、用 `Compose`、开缓存 |
| 训练 loss 抖动异常、样本重复 | `shuffle` 与 `repeat` 顺序不当 | 先 `shuffle` 后 `batch`，`repeat` 谨慎使用 |
| `get_rank()` 报错 | 未 `communication.init()` | 先初始化通信再取 rank |

## 7. 数据管道自检

1. `get_col_names()`、`get_dataset_size()`、单个 batch 的 shape/dtype 是否符合预期。
2. 取 1 个 batch 可视化/打印，确认标签与图像对应关系正确。
3. 关掉增强再跑一遍，排除增强引入的错误。
4. 多卡时确认各卡 `rank_id` 不同、`shard_id` 正确传入。
