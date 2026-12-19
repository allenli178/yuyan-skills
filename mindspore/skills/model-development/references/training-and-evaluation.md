# 训练、评估与 ckpt 管理（MindSpore 2.11.0）

## 1. 三种训练闭环写法

| 写法 | 代码量 | 灵活性 | 适用场景 |
|---|---|---|---|
| `value_and_grad` 函数式 | 中 | 高，可插入任意逻辑 | 自定义 loss、多输出、梯度裁剪、梯度累积 |
| `nn.TrainOneStepCell` | 少 | 中，封装成 Cell | 想要"一个 Cell 一步"的写法，便于与 `Model`/分布式混用 |
| `ms.Model` 高阶接口 | 最少 | 低，靠 callbacks 扩展 | 标准 train/eval 流程、快速验证 |

### 1.1 函数式（推荐作为基线）

```python
import mindspore as ms
from mindspore import nn, ops

loss_fn = nn.CrossEntropyLoss()
optimizer = nn.Adam(net.trainable_params(), learning_rate=1e-3)


def forward_fn(data, label):
    logits = net(data)
    return loss_fn(logits, label), logits


grad_fn = ms.value_and_grad(forward_fn, None, optimizer.parameters, has_aux=True)


def train_step(data, label):
    (loss, logits), grads = grad_fn(data, label)
    grads = ops.clip_by_global_norm(grads, max_norm=5.0)   # 可选：梯度裁剪
    optimizer(grads)
    return loss, logits
```

要点：

- `has_aux=True` 表示返回 `(loss, 辅助输出)`，梯度只对 `loss` 求。
- MindSpore 的优化器**不需要** `zero_grad()`，每次调用直接覆盖梯度。
- `weight_decay` 在优化器内部实现（`nn.Adam(..., weight_decay=0.01)`、`nn.SGD(..., weight_decay=...)`），不要再手动加到 loss 上。

### 1.2 `nn.TrainOneStepCell`

```python
net_with_loss = nn.WithLossCell(net, loss_fn)
train_net = nn.TrainOneStepCell(net_with_loss, optimizer)
train_net.set_train()

for data, label in dataset.create_tuple_iterator():
    loss = train_net(data, label)
```

- 需要混合精度 + loss scale 时改用 `nn.TrainOneStepWithLossScaleCell`，见 [performance-tuning/references/graph-and-mixed-precision.md](../../performance-tuning/references/graph-and-mixed-precision.md)。

### 1.3 `ms.Model`

```python
model = ms.Model(net, loss_fn=loss_fn, optimizer=optimizer,
                 metrics={"accuracy": nn.Accuracy()})
model.train(epoch=10, train_dataset=train_ds, callbacks=callbacks,
            dataset_sink_mode=False)
result = model.eval(eval_ds, dataset_sink_mode=False)
print(result)      # {'accuracy': ...}
```

`Model.train` 的完整签名（2.11）：`train(epoch, train_dataset, callbacks=None, dataset_sink_mode=False, sink_size=-1, initial_epoch=0)`。

- `dataset_sink_mode` 默认 `False`；要开下沉需保证 shape 固定、batch 整除（`drop_remainder=True`）。
- `Model` 内部已完成前向、求导、更新，不要在 `network` 里再写反向逻辑。
- 训练设备用 `ms.set_device("Ascend", 0)` 指定（2.11 推荐，替代 `set_context(device_target=..., device_id=...)`）。

### 1.4 边训练边推理：`Model.fit`（2.11）

```python
model.fit(epoch=10,
          train_dataset=train_ds,
          valid_dataset=eval_ds,
          valid_frequency=1,               # 每 1 个 epoch 验证一次，也可传 [1, 5]
          callbacks=[ms.train.EarlyStopping(monitor="eval_loss", patience=3)],
          dataset_sink_mode=False)
```

> **2.11 变化**：`Model.fit(epoch, train_dataset, valid_dataset=None, valid_frequency=1, callbacks=None, dataset_sink_mode=False, valid_dataset_sink_mode=False, sink_size=-1, initial_epoch=0)` 把"训练 + 周期性验证 + 早停"合成一个入口。`EarlyStopping` 的 `monitor` 支持 `'loss'`、`'eval_loss'` 与实例化 `Model` 时传入的 metric 名称，只有在 `fit()` 路径下才会记录 `eval_loss` 的变化，用 `train()` 时请改用 `'loss'`。
> ⚠️ 待核实：`Model.fit` 的引入版本（2.11 文档已提供，但未标注起始版本），在 2.9/2.10 环境使用前先 `hasattr(model, "fit")` 校验。

## 2. 常用回调（callbacks）

| 回调 | 作用 | 关键参数 |
|---|---|---|
| `ms.LossMonitor` | 按 step 打印 loss | `per_print_times` |
| `ms.TimeMonitor` | 打印 step/epoch 耗时 | `data_size`（可选） |
| `ms.CheckpointConfig` | 配置保存策略 | `save_checkpoint_steps`、`keep_checkpoint_max` |
| `ms.ModelCheckpoint` | 按配置落盘 ckpt | `prefix`、`directory`、`config` |
| `ms.SummaryCollector` | 写 Summary（TensorBoard / MindStudio Insight 可读） | `summary_dir`、`collect_freq` |
| `ms.train.EarlyStopping` | 指标不再改善时早停 | `monitor`、`patience`、`mode`、`restore_best_weights` |

```python
callbacks = [
    ms.LossMonitor(per_print_times=50),
    ms.TimeMonitor(),
    ms.ModelCheckpoint(prefix="net", directory="./ckpt",
                       config=ms.CheckpointConfig(save_checkpoint_steps=500,
                                                  keep_checkpoint_max=5)),
]
```

> **2.11 变化**：`EarlyStopping` 的类路径为 `mindspore.train.EarlyStopping(monitor='eval_loss', min_delta=0, patience=0, verbose=False, mode='auto', baseline=None, restore_best_weights=False)`。
> ⚠️ 待核实：`ms.EarlyStopping` 是否为顶层导出（2.11 只提供 `mindspore.train.EarlyStopping` 页面），使用前用 `hasattr(ms, "EarlyStopping")` 校验；`ms.ValAccMonitor` 同理。

## 3. 学习率与优化器

```python
from mindspore import nn

lr = nn.cosine_decay_lr(min_lr=0.0, max_lr=1e-3,
                        total_step=total_steps, step_per_epoch=steps_per_epoch,
                        decay_epoch=epochs)
optimizer = nn.Momentum(net.trainable_params(), learning_rate=lr,
                        momentum=0.9, weight_decay=5e-4)
```

- 也支持按 step 动态调整：`nn.StepLR(optimizer, step_size=10, gamma=0.1)`，在 `Model` 中作为 callback 使用或手动 `step()`。
- 需要 warmup 时可用 `nn.WarmUpLR`（签名随版本略有差异，用前查 API 页）。

## 4. 评估指标

```python
metrics = {
    "accuracy": nn.Accuracy(),
    "precision": nn.Precision("class"),
    "recall": nn.Recall("class"),
}
```

- MindSpore 内置常用指标：`Accuracy`、`Precision`、`Recall`、`Fbeta`、`ConfusionMatrix`、`Top1CategoricalAccuracy`、`TopKCategoricalAccuracy`、`Loss`。
- 自定义指标继承 `nn.Metric` 并实现 `clear`/`update`/`eval`。

## 5. ckpt 保存与断点续训

```python
# 保存
ms.save_checkpoint(net, "./ckpt/net.ckpt")

# 加载：先建同结构网络，再灌参数
param_dict = ms.load_checkpoint("./ckpt/net.ckpt")
not_loaded, not_in_ckpt = ms.load_param_into_net(net, param_dict)
assert not not_loaded, f"未加载参数: {not_loaded}"
```

- `load_param_into_net` 返回两个列表：网络中未被赋值的参数、ckpt 中多余的参数。两者都应尽量为空。
- 键名规则：`net.parameters_dict()` 的键形如 `features.0.weight`，与 `__init__` 中的属性名一致；跨框架转换时按此对齐。
- 断点续训除了网络参数，还需要优化器状态（如 Adam 的 `momentum`/`variance`）。可用 `ms.load_param_into_net(optimizer, param_dict)` 加载优化器参数：
  > ⚠️ 待核实：优化器状态在 ckpt 中的键名前缀与加载方式随版本变化，建议先 `print(param_dict.keys())` 确认，再选择加载对象。

## 6. 梯度累积

```python
accum_steps = 4
grad_fn = ms.value_and_grad(forward_fn, None, optimizer.parameters, has_aux=True)

for i, (data, label) in enumerate(dataset.create_tuple_iterator()):
    (loss, _), grads = grad_fn(data, label)
    # 简化写法：仅在累积到上限时更新（实际项目需对各 step 梯度求和/求平均）
    if (i + 1) % accum_steps == 0:
        optimizer(grads)
```

- 图模式下若把累积逻辑放进 `construct`，需要用 `ops.assign_add` 维护累积缓冲区，避免 Python 侧状态丢失。

## 7. 日志与可视化

```python
summary_cb = ms.SummaryCollector(summary_dir="./summary", collect_freq=10)
model.train(epoch=5, train_dataset=train_ds, callbacks=[summary_cb])
```

- 产出的 summary 文件可用 MindStudio Insight / TensorBoard 打开（2.11 教程口径已由 MindInsight 切换到 MindStudio Insight）。
- 自定义训练循环中如需记录标量，优先用 `SummaryCollector` 配合 `Model`；纯手写循环的记录方式随版本变化，使用前查对应 API。
  > ⚠️ 待核实：`SummaryRecord` 在 2.x 的可用性与推荐替代。

## 8. 训练正确性检查清单

1. **单 step 过拟合测试**：用 1~2 个 batch 反复训练 100 step，loss 应明显下降；不降说明梯度/优化器/标签有问题。
2. **梯度存在性**：`grads` 中不应全为 `None`；若某参数 `requires_grad=False`，确认是否有意为之。
3. **模式切换**：训练 `set_train(True)`、评估 `set_train(False)`。
4. **ckpt 往返**：保存后重新建网加载，固定输入的前向输出应完全一致（可用 `np.allclose`）。
5. **dtype 一致**：输入、标签、loss 计算链路的 dtype 与预期一致（常见坑：标签是 float 而 loss 要求 int）。
