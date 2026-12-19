# 训练循环与工程结构迁移

## 1. 一个完整训练脚本的前后对照

**PyTorch**

```python
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

device = torch.device("cuda")
model = Net().to(device)
loss_fn = nn.CrossEntropyLoss()
optimizer = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-4)
loader = DataLoader(train_ds, batch_size=32, shuffle=True, num_workers=8)

for epoch in range(10):
    model.train()
    for data, label in loader:
        data, label = data.to(device), label.to(device)
        optimizer.zero_grad()
        logits = model(data)
        loss = loss_fn(logits, label)
        loss.backward()
        optimizer.step()

    model.eval()
    with torch.no_grad():
        for data, label in val_loader:
            ...
```

**MindSpore**

```python
import mindspore as ms
from mindspore import nn
from mindspore.dataset import transforms, vision

ms.set_device("Ascend", 0)          # 2.11：设备与卡号
# 执行模式仍用 set_context；其余参数的新旧入口见 references/environment-and-versions.md 第 4 节
ms.set_context(mode=ms.GRAPH_MODE)
ms.set_seed(1)

net = Net()
loss_fn = nn.CrossEntropyLoss()
optimizer = nn.Adam(net.trainable_params(), learning_rate=1e-3, weight_decay=1e-4)

# 数据管道：DataLoader → GeneratorDataset + batch
train_ds = ...
train_ds = train_ds.map(operations=transforms.TypeCast(ms.int32), input_columns="label")
train_ds = train_ds.batch(32, drop_remainder=True)


def forward_fn(data, label):
    logits = net(data)
    return loss_fn(logits, label), logits


grad_fn = ms.value_and_grad(forward_fn, None, optimizer.parameters, has_aux=True)


def train_step(data, label):
    (loss, _), grads = grad_fn(data, label)
    optimizer(grads)
    return loss


for epoch in range(10):
    net.set_train(True)
    for data, label in train_ds.create_tuple_iterator():
        loss = train_step(data, label)

    net.set_train(False)
    for data, label in val_ds.create_tuple_iterator():
        pred = net(data)
        ...
```

对照要点：

- `.to(device)` 全部删除，设备由 `ms.set_device()` 决定。
- `zero_grad` → 删除；`step` → `optimizer(grads)`。
- `model.train()/eval()` → `net.set_train(True/False)`；`no_grad` → 不写（评估只要不建 `grad_fn` 即可）。
- `DataLoader` → 数据集 API，注意 `drop_remainder` 与 `num_parallel_workers`。
- 想用"边训练边验证 + 早停"时，可直接用 `ms.Model(...).fit(epoch, train_ds, valid_dataset=eval_ds, callbacks=[ms.train.EarlyStopping(...)])`，省掉手写评估循环。

## 2. 优化器与调度器

```python
from mindspore import nn

# 优化器：lr 参数名是 learning_rate
optimizer = nn.Momentum(net.trainable_params(), learning_rate=0.01,
                        momentum=0.9, weight_decay=5e-4)

# 方式一：直接用 LR 序列（推荐，图友好）
lr = nn.cosine_decay_lr(min_lr=0.0, max_lr=0.01,
                        total_step=total_steps, step_per_epoch=steps_per_epoch,
                        decay_epoch=epochs)
optimizer = nn.Momentum(net.trainable_params(), learning_rate=lr, momentum=0.9)

# 方式二：调度器
scheduler = nn.StepLR(optimizer, step_size=30, gamma=0.1)
# 在 Model 中作为 callback 使用，或在自定义循环里每 epoch 调用 scheduler.step()
```

- 迁移 `LambdaLR` 时不要逐行翻译 lambda，直接用 `nn.piecewise_constant_lr(milestone, learning_rates)` 表达分段常数。
- 梯度裁剪：`ops.clip_by_global_norm(grads, max_norm)`，在 `optimizer(grads)` 之前调用。

## 3. 指标与评估

```python
metric = nn.Accuracy()

def evaluate(net, dataset):
    net.set_train(False)
    metric.clear()
    for data, label in dataset.create_tuple_iterator():
        pred = net(data).argmax(1)
        metric.update(pred, label)
    return metric.eval()
```

- PyTorch 的 `torchmetrics`/手写统计，迁移为 `nn.Accuracy/Precision/Recall/Fbeta` 或自定义 `nn.Metric`。
- 注意 `eval()` 会重置并返回指标，跨 epoch 复用一个 metric 对象时要先 `clear()`。

## 4. 分布式训练改写

**PyTorch DDP**

```python
dist.init_process_group("nccl")
model = DistributedDataParallel(model, device_ids=[local_rank])
sampler = DistributedSampler(dataset)
```

**MindSpore 数据并行**

```python
import mindspore as ms
from mindspore.communication import init, get_rank, get_group_size

# 执行模式仍用 set_context；其余参数的新旧入口见 references/environment-and-versions.md 第 4 节
ms.set_context(mode=ms.GRAPH_MODE)
ms.set_auto_parallel_context(parallel_mode=ms.ParallelMode.DATA_PARALLEL,
                             gradients_mean=True)
init()
ms.set_seed(1)

rank_id, rank_size = get_rank(), get_group_size()
dataset = ds.MnistDataset(path, num_shards=rank_size, shard_id=rank_id)
```

- 模型**不需要**包装成 DDP；框架在 `DATA_PARALLEL` 下自动插入 AllReduce。
- 自定义训练循环需要手动聚合梯度：`grad_reducer = nn.DistributedGradReducer(optimizer.parameters)`，然后 `grads = grad_reducer(grads)`。
- 使用 `ms.Model` 时无需 `DistributedGradReducer`。
- 启动：`msrun --worker_num=8 --local_worker_num=8 net.py`（推荐）或 `mpirun -n 8 python net.py`。详见 [performance-tuning/references/distributed-training.md](../../performance-tuning/references/distributed-training.md)。
- **2.11 结论**：并行配置优先 `AutoParallel(net, parallel_mode="semi_auto")`，设备用 `ms.set_device()` 且在 `init()` 之前设置。差异全量见 [主 SKILL §2.1 版本差异总表](../../../SKILL.md#ver-diff)。

## 5. 混合精度改写

**PyTorch**

```python
scaler = torch.cuda.amp.GradScaler()
with torch.autocast("cuda", dtype=torch.float16):
    loss = loss_fn(model(x), y)
scaler.scale(loss).backward()
scaler.step(optimizer)
scaler.update()
```

**MindSpore（二选一）**

```python
# 方式一：转换网络 + Model 的 amp_level=O0（避免二次转换）
net = ms.amp.auto_mixed_precision(net, amp_level="O2", dtype=ms.float16)
model = ms.Model(net, loss_fn=loss_fn, optimizer=optimizer, amp_level="O0")

# 方式二：build_train_network 指定 loss scale
loss_scale_manager = ms.amp.DynamicLossScaleManager()
train_net = ms.amp.build_train_network(net, optimizer, loss_fn,
                                       level="O2",
                                       loss_scale_manager=loss_scale_manager)
```

- 不要对已经 `auto_mixed_precision` 处理过的网络再次做精度转换（会叠加 cast，层数膨胀、性能下降）。
- 2.11 的 `amp_level` 新增实验性 `auto`（算子级黑白名单 + promote），网络输出可能是低精度，需要手动转 dtype；`build_train_network` 的 `level` 同样支持 `auto`。
- 溢出/NaN 定位见 [performance-tuning/references/graph-and-mixed-precision.md](../../performance-tuning/references/graph-and-mixed-precision.md)。

## 6. 权重转换的完整做法

```python
import collections
import numpy as np
import torch
import mindspore as ms

torch_sd = torch.load("model.pth", map_location="cpu")

# 1) 建立 PyTorch 键 → MindSpore 键的映射（按你的层命名调整）
KEY_MAP = {
    "fc.weight": "fc.weight",
    "fc.bias": "fc.bias",
    # "layer1.0.conv1.weight": "layer1.0.conv1.weight",
}

new_params = []
missing = []
for t_key, t_tensor in torch_sd.items():
    ms_key = KEY_MAP.get(t_key)
    if ms_key is None:
        missing.append(t_key)
        continue
    new_params.append({"name": ms_key, "data": ms.Tensor(t_tensor.detach().numpy())})

if missing:
    print("未映射的键（需人工确认）:", missing)

ms.save_checkpoint(new_params, "model.ckpt")

# 2) 加载并校验
param_dict = ms.load_checkpoint("model.ckpt")
not_loaded, not_in_ckpt = ms.load_param_into_net(net, param_dict)
print("网络中未加载:", not_loaded)
print("ckpt 中多余:", not_in_ckpt)
```

形状不一致时的判断顺序：

1. **命名差异**：`features.0.weight` vs `features.0.conv.weight` → 改 `KEY_MAP`。
2. **参数化差异**：PyTorch `BatchNorm` 的 `running_mean/running_var/num_batches_tracked` 对应 MindSpore `moving_mean/moving_variance`（后者无 `num_batches_tracked`），需要重命名并丢弃多余项。
3. **真实布局差异**：只有确认布局确实不同（例如某些算子的权重排布），才做 `transpose`，并立刻用单层前向验证。

## 7. 数值对齐方法

| 层级 | 做法 | 通过标准 |
|---|---|---|
| 单层 | 固定输入 numpy，分别喂 torch/mindspore 同权重模块 | `allclose(atol=1e-5)`（fp32） |
| 子模块 | 逐 stage 对比输出 | 同上，误差不随层数放大 |
| 整模型前向 | 同一 batch 对比 logits | `atol=1e-4` 量级 |
| 单步训练 | 同一 batch、同一初始权重，对比 loss 与梯度范数 | loss 相对误差 < 1% |
| 多步/多 epoch | 对比 loss 曲线与指标 | 趋势一致、量级一致 |

固定输入示例：

```python
rng = np.random.RandomState(0)
x_np = rng.randn(4, 3, 32, 32).astype(np.float32)

t_out = torch_model(torch.from_numpy(x_np)).detach().numpy()
ms_out = ms_model(ms.Tensor(x_np)).asnumpy()
np.testing.assert_allclose(ms_out, t_out, rtol=1e-4, atol=1e-5)
```

## 8. 高频陷阱

| 陷阱 | 表现 | 处理 |
|---|---|---|
| `Dropout` 概率语义 | 迁移后正则强度不同 | 2.11 直接用 `nn.Dropout(p=...)`；旧代码 `keep_prob=k` 等价于 `p=1-k`，不要两边混用 |
| `BatchNorm` 动量语义 | 训练后期统计量偏移、验证指标漂移 | `momentum_ms = 1 - momentum_torch`，并核对 2.11 实际签名（文档标注将改为默认 0.1） |
| `Conv2d` 默认 padding | 输出尺寸变化导致 shape 报错 | 显式 `pad_mode="pad", padding=p` |
| 标签 dtype | loss 报类型错误或结果异常 | 标签 `TypeCast(ms.int32)` |
| 数据集随机顺序 | 两边 loss 曲线不可直接比较 | 对比时固定 `shuffle=False` 或用同一份数据索引 |
| `x.numpy()` 写进模型 | 图模式报错 | 移出 `construct` |
| in-place 归一化 | 图模式下结果不确定 | 改为函数式返回新 Tensor |
| `loss.item()` 打日志 | 图内不可用 | 训练循环（图外）再调用 |
| 分布式重复计数 | 指标被多卡重复累加 | 只在 `rank 0` 打印/记录，指标按 `all_reduce` 处理 |

## 9. 迁移检查清单

- [ ] 所有 `torch.*` / `F.*` / `.to(device)` 已清除。
- [ ] `forward` 全部改为 `construct`，且都调用了 `super().__init__()`。
- [ ] Dropout/BatchNorm/Conv2d 三类语义差异已逐项确认。
- [ ] 权重转换后 `load_param_into_net` 两个返回列表为空。
- [ ] 逐层 + 单步 + 前 1 epoch 三级对齐均已记录数值。
- [ ] 分布式/混合精度改写后重新做了一次对齐（这两类改动会引入数值差异）。
- [ ] 遗留不支持项（需要自定义算子的位置）已登记。
