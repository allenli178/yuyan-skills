# 采样器与 batch 组装（MindSpore 2.11.0）

> 所属子技能：[data-processing](../SKILL.md)。加载方式与变换见 [data-pipeline.md](./data-pipeline.md)。

## 1. 内置采样器

位于 `mindspore.dataset`，在加载数据集时通过 `sampler=` 传入。

| Sampler | 作用 | 关键参数 |
|---|---|---|
| `RandomSampler` | 随机采样，可有放回/无放回 | `replacement`、`num_samples` |
| `WeightedRandomSampler` | 按权重采样（类别不均衡、重要性采样） | `weights`、`num_samples`、`replacement` |
| `SubsetRandomSampler` | 只在给定索引集合内随机采样 | `indices`、`num_samples` |
| `PKSampler` | 每个类别采 K 个样本（度量学习） | `num_val`、`class_column`、`num_samples` |
| `DistributedSampler` | 按卡分片后再采样 | `num_shards`、`shard_id`、`shuffle`、`num_samples` |

> 另有 `SubsetSampler`、`SequentialSampler` 等采样器，2.11 采样教程未逐项展开。
> ⚠️ 待核实：`SubsetSampler`/`SequentialSampler` 在 2.11 的可用性与参数，使用前查 `mindspore.dataset.loading` 的"采样器"API 列表。

```python
import mindspore.dataset as ds

# 按权重采样
sampler = ds.WeightedRandomSampler(weights=[0.8, 0.5, 0, 0], num_samples=6)
dataset = ds.Cifar10Dataset("./cifar-10-batches-bin/", sampler=sampler)

# 分片采样（4 卡取第 0 片）
sampler = ds.DistributedSampler(num_shards=4, shard_id=0, shuffle=False)
dataset = ds.NumpySlicesDataset(list(range(12)), column_names=["data"], sampler=sampler)
```

## 2. 自定义采样器

两种写法，二选一：

**写法 A：继承 `ds.Sampler`，实现 `__iter__`**

```python
import mindspore.dataset as ds


class MySampler(ds.Sampler):
    def __iter__(self):
        yield from range(0, 10, 2)      # 0,2,4,6,8


dataset = ds.NumpySlicesDataset(["a", "b", "c", "d", "e", "f", "g", "h", "i", "j"],
                                column_names=["data"], sampler=MySampler())
```

**写法 B：普通类，提供 `__getitem__` + `__len__`（可随机访问）**

```python
class MySampler:
    def __init__(self):
        self.index_ids = [3, 4, 3, 2, 0, 11, 5, 5, 5, 9, 1, 11, 11, 11, 11, 8]

    def __getitem__(self, index):
        return self.index_ids[index]

    def __len__(self):
        return len(self.index_ids)
```

- 写法 B 适合"固定索引序列、可重复采样"的场景（索引可重复，用于过采样）。
- 自定义采样器里不要做重计算，它只负责产出索引。

## 3. batch 组装

```python
# 默认：把 batch_size 个样本堆成 (batch_size, ...)
dataset = dataset.batch(batch_size=32, drop_remainder=True)

# 自定义：整 batch 交给函数处理
def per_batch_map(image_list, label_list, batch_info):
    # batch_info 含 batch_num、batch_size 等信息
    return image_list, label_list

dataset = dataset.batch(batch_size=32, per_batch_map=per_batch_map,
                        input_columns=["image", "label"],
                        output_columns=["image", "label"],
                        drop_remainder=True)
```

参数要点：

| 参数 | 作用 |
|---|---|
| `batch_size` | 每个 batch 的样本数 |
| `drop_remainder` | 丢弃最后一个不完整 batch；图模式/下沉建议 `True` |
| `per_batch_map` | 自定义 batch 级处理（batch 内混合、随机遮挡、动态 padding） |
| `input_columns` / `output_columns` | `per_batch_map` 的入参/出参列名 |
| `num_parallel_workers` | batch 操作的并行度 |
| `pad_info` | 变长字段补齐到固定长度（配合 `bucket_by_sequence_length`） |

## 4. 变长序列与分桶

```python
dataset = dataset.bucket_by_sequence_length(
    element_length_function=lambda x: len(x[0]),
    bucket_boundaries=[100, 200, 400],
    bucket_batch_sizes=[32, 16, 8],
    pad_info={"input_ids": (None, 0)},
)
```

- 作用是"同长度区间的样本凑一个 batch"，减少 padding 浪费、避免每个 batch 形状不同。
- 分桶必须放在 `map` 之后、`batch` 之前；分桶后不要再 `batch`。
- `pad_info` 的元组含义是 `(补齐后的 shape, 补齐值)`；`None` 表示该维不固定。
  > ⚠️ 待核实：`bucket_by_sequence_length` 在 2.11 的参数名与 `pad_info` 取值格式（历史版本改过），用前查 `mindspore.dataset.Dataset.bucket_by_sequence_length` API 页。

## 5. 管线顺序与常见陷阱

推荐顺序：

```
加载（sampler / num_shards）→ shuffle → map（增强 + TypeCast）→ filter/skip/take
→ bucket_by_sequence_length（变长序列）→ batch → repeat → 迭代器
```

| 陷阱 | 后果 | 正确做法 |
|---|---|---|
| 先 `batch` 再 `map` | `map` 收到的是整 batch，变换按 batch 语义执行 | 单样本变换放在 `batch` 之前 |
| `shuffle` 与 `sampler` 同时用 | 采样规则被覆盖，结果不可预期 | 二选一：要自定义采样就传 `sampler` |
| `repeat(n)` + `Model.train(epoch=n)` | 实际训练轮数翻倍 | 只用其一 |
| `drop_remainder=False` + 下沉 | 尾 batch 形状变化触发重编译 | 训练用 `True` |
| 分桶后再 `batch` | 分桶结果被二次打包 | 分桶自带 batch，不要再 `batch` |
| 在 `map` 里改列名 | 后续 `input_columns` 找不到列 | 用 `rename` 明确改列名 |
| 多卡只用 `shuffle` 不分片 | 每卡都跑全量数据，等效 batch 变大 | 加 `num_shards`/`shard_id` 或 `DistributedSampler` |

## 6. 验证

```python
# 1) 采样覆盖：统计一个 epoch 的样本索引是否齐全
# 2) batch 形状：确认每个 batch 的 shape 一致（drop_remainder=True 时必然一致）
for i, (image, label) in enumerate(dataset.create_tuple_iterator()):
    print(i, image.shape, image.dtype, label.shape, label.dtype)
    break

# 3) 分片正确性（多卡）：各卡样本数之和应等于全集
print(dataset.get_dataset_size())
```

- 过采样（`replacement=True` 或索引重复）会让 `get_dataset_size()` 与原始样本数不一致，属于预期。
- 分桶后 `get_dataset_size()` 反映的是桶内 batch 数之和，不能与"样本数/batch_size"直接对照。
