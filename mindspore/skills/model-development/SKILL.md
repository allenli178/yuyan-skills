---
name: mindspore-model-development
description: MindSpore 2.11.0 模型开发与训练子技能。用于编写 nn.Cell 网络、mindspore.dataset 数据管道、value_and_grad/Model 训练闭环（含 Model.fit）、评估与推理、ckpt 保存加载以及 MINDIR/Lite 导出。当用户要在 MindSpore 中定义网络、搭数据管道、写训练脚本、断点续训或做推理导出时使用。
version: 1.0.0
author: YuYan
---

# 模型开发与训练（MindSpore 2.11.0）

> 所属总技能：[mindspore](../../SKILL.md)。本子技能只负责"把模型训起来、训对、跑推理"；性能与多卡见 [performance-tuning](../performance-tuning/SKILL.md)。

## 1. 目标

产出可在 MindSpore 2.11.0 上运行的训练/推理工程：网络定义、数据管道、训练闭环、评估、ckpt 管理与模型导出，并明确每一步的验证方式。

## 2. 适用与不适用

**适用**

- 从零编写 `nn.Cell` 网络与 `construct` 前向。
- 使用 `mindspore.dataset` 构建数据管道（内置数据集 / 自定义 Dataset / 数据增强）。
- 选择 `value_and_grad` 函数式训练或 `ms.Model` 高阶训练。
- 训练中保存/加载 ckpt、断点续训、导出 MINDIR 与 Lite 推理。

**不适用**

- 需要自定义算子 → [custom-operator](../custom-operator/SKILL.md)。
- 需要多卡/混合精度/性能调优 → [performance-tuning](../performance-tuning/SKILL.md)。
- 从 PyTorch 平移代码 → [torch-migration](../torch-migration/SKILL.md)。

## 3. 输入信息

动手前确认（缺失时先问或给出默认假设并标注）：

1. MindSpore 版本、`device_target`（Ascend/GPU/CPU）。
2. 任务类型与输入规格（shape、dtype、序列长度/图像尺寸）。
3. 模型规模与显存约束（决定是否需要混合精度/重计算，转性能技能）。
4. 数据来源与格式（文件目录、MindRecord、内存生成器）。
5. 训练规模（epoch/step、batch size、单卡还是多卡）。

## 4. 工作流

### 步骤 1：设定上下文

```python
import mindspore as ms

ms.set_device("Ascend", 0)                       # 2.11 推荐：设备 + 卡号
ms.set_context(mode=ms.GRAPH_MODE)               # 执行模式
ms.set_seed(1)
```

- 调试阶段可临时切 `ms.PYNATIVE_MODE`；图模式写法约束见 [graph-mode-constraints.md](../../references/graph-mode-constraints.md)。
- 环境与版本确认见 [environment-and-versions.md](../../references/environment-and-versions.md)。
- **2.11 变化**：`set_context(device_target=..., device_id=...)` 仍可用但已弃用，改用 `ms.set_device()`。

### 步骤 2：构建数据管道

```python
import mindspore.dataset as ds
from mindspore.dataset import vision, transforms

dataset = ds.ImageFolderDataset("./data/train", shuffle=True, num_parallel_workers=8)
dataset = dataset.map(
    operations=[vision.Decode(), vision.Resize((224, 224)),
                vision.Rescale(1.0 / 255.0, 0.0),
                vision.Normalize(mean=(0.485, 0.456, 0.406), std=(0.229, 0.224, 0.225)),
                vision.HWC2CHW()],
    input_columns="image",
    num_parallel_workers=8,
)
dataset = dataset.map(operations=transforms.TypeCast(ms.int32), input_columns="label")
dataset = dataset.batch(32, drop_remainder=True)
```

自定义数据源用 `ds.GeneratorDataset`；管道细节（列名、并行度、prefetch、`per_batch_map`）见 [data-pipeline.md](./references/data-pipeline.md)。

### 步骤 3：定义网络

```python
from mindspore import nn


class Net(nn.Cell):
    def __init__(self, num_classes=10):
        super().__init__()
        self.features = nn.SequentialCell(
            nn.Conv2d(3, 32, 3, pad_mode="pad", padding=1, has_bias=False),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Flatten(),
            nn.Dense(32 * 112 * 112, num_classes),
        )

    def construct(self, x):
        return self.features(x)
```

- `super().__init__()` 必须调用；子模块必须在 `__init__` 中注册，`construct` 中只做张量变换。
- 需要固定形状推理时，注意 `nn.Dense` 的输入维由上游 `Flatten` 决定，先算一遍形状。

### 步骤 4：建立训练闭环（二选一）

**方式 A：函数式（灵活，便于自定义逻辑）**

```python
loss_fn = nn.CrossEntropyLoss()
optimizer = nn.Adam(net.trainable_params(), learning_rate=1e-3)


def forward_fn(data, label):
    logits = net(data)
    return loss_fn(logits, label), logits


grad_fn = ms.value_and_grad(forward_fn, None, optimizer.parameters, has_aux=True)


def train_step(data, label):
    (loss, _), grads = grad_fn(data, label)
    optimizer(grads)          # MindSpore 无需手动 zero_grad
    return loss


for epoch in range(epochs):
    net.set_train(True)
    for data, label in dataset.create_tuple_iterator():
        loss = train_step(data, label)
```

**方式 B：`Model` 高阶接口（标准流程，自带评估/回调）**

```python
model = ms.Model(net, loss_fn=loss_fn, optimizer=optimizer,
                 metrics={"accuracy": nn.Accuracy()})

ckpt_cb = ms.ModelCheckpoint(
    prefix="net",
    directory="./ckpt",
    config=ms.CheckpointConfig(save_checkpoint_steps=500, keep_checkpoint_max=5),
)
model.train(epoch=10, train_dataset=dataset,
            callbacks=[ms.LossMonitor(per_print_times=100), ckpt_cb],
            dataset_sink_mode=True)
acc = model.eval(eval_dataset, dataset_sink_mode=False)
```

> **2.11 变化**：`Model` 新增 `fit(epoch, train_dataset, valid_dataset=None, valid_frequency=1, callbacks=None, dataset_sink_mode=False, valid_dataset_sink_mode=False, sink_size=-1, initial_epoch=0)` 做"边训练边推理"，`EarlyStopping` 的监控指标依赖该路径：

```python
model.fit(epoch=10, train_dataset=dataset, valid_dataset=eval_dataset,
          valid_frequency=1, callbacks=[ms.train.EarlyStopping(monitor="eval_loss", patience=3)])
```

两种方式的差异、回调清单、断点续训写法见 [training-and-evaluation.md](./references/training-and-evaluation.md)。

### 步骤 5：评估与推理

```python
net.set_train(False)
for data, label in eval_dataset.create_tuple_iterator():
    pred = net(data)
    ...
```

- 推理前必须 `set_train(False)`，否则 `Dropout`/`BatchNorm` 行为错误。
- 批量预测可用 `model.predict(*inputs)`；张量转 NumPy 用 `tensor.asnumpy()`（放在 `construct` 之外）。

### 步骤 6：保存、导出

```python
ms.save_checkpoint(net, "./net.ckpt")

param_dict = ms.load_checkpoint("./net.ckpt")
not_loaded, not_in_ckpt = ms.load_param_into_net(net, param_dict)
print(not_loaded)          # 期望 []

# 导出静态图模型
net.set_train(False)
ms.export(net, ms.Tensor(np.ones([1, 3, 224, 224], np.float32)),
          file_name="net", file_format="MINDIR")
```

MINDIR → Lite、`converter_lite` 参数、动态 shape 导出限制见 [inference-and-export.md](./references/inference-and-export.md)。

> **2.11 变化**：`ms.export` 支持的 `file_format` 为 `AIR`（已弃用，将删除）、`ONNX`、`MINDIR`；`@ms.jit` 修饰的函数也可导出 MINDIR（但函数内不能包含类属性参与的计算）。

## 5. 常见错误与处理

| 现象 | 原因 | 处理 |
|---|---|---|
| `TypeError: The function construct needs to be implemented` | 前向方法写成了 `forward` | 改名 `construct` |
| 训练 loss 不下降、参数不变 | 优化器传入的不是网络参数，或 `grad_fn` 的 `weights` 与优化器不一致 | 统一用 `net.trainable_params()` / `optimizer.parameters` |
| 评估指标异常（Dropout 仍在生效） | 未调用 `net.set_train(False)` | 评估/推理前显式设置 |
| `ValueError: ... shape` 在 `Dense` 处 | `Flatten` 后维度与 `Dense` 输入不匹配 | 打印 `x.shape` 或手算输入维 |
| `dataset_sink_mode=True` 报 shape/step 错误 | 动态 shape 或 batch 不整除 | 改 `drop_remainder=True`，或先关闭 sink 验证 |
| `load_param_into_net` 返回大量未加载参数 | ckpt 键名与网络参数名不一致 | 打印 `net.parameters_dict().keys()` 与 `param_dict.keys()` 对比 |
| 图模式下 `print` 无效/报错 | `construct` 内禁止宿主侧打印 | 用 `ops.Print()` 或把打印移到训练循环 |
| 启动满屏 `set_context` deprecation 告警 | 2.11 起 `set_context` 整体弃用 | 设备改 `ms.set_device()`，内存/同步/精度模式按 [environment-and-versions.md](../../references/environment-and-versions.md) 第 4 节替换 |

## 6. 输出模板

```markdown
## 结论
[推荐用 Model 还是函数式训练，关键前提]

## 前置条件
- MindSpore: <版本>；device_target: <Ascend/GPU/CPU>

## 代码
[完整 train.py：context / dataset / Cell / 训练闭环 / 保存]

## 验证
1. 冒烟：`python train.py` 跑通 1 个 step
2. 数值：loss 前 10 step 单调下降趋势
3. 产物：`./ckpt/net-*.ckpt` 存在且 `load_param_into_net` 返回空列表

## 待核实
- [列出本次涉及的 ⚠️ 待核实 条目]
```

## 7. 自检

- [ ] `construct` 中没有 NumPy、`print`、文件 IO、in-place 修改。
- [ ] 优化器参数来源与 `value_and_grad` 的 `weights` 一致。
- [ ] 训练/评估模式切换正确。
- [ ] 数据管道 `drop_remainder=True`（若开启 sink 模式）。
- [ ] ckpt 保存路径、命名、保留策略明确。
- [ ] 已给出至少一条可执行的验证命令或断言。

## 8. 参考文件

- [training-and-evaluation.md](./references/training-and-evaluation.md)：训练闭环两种写法、回调、指标、断点续训、日志。
- [data-pipeline.md](./references/data-pipeline.md)：`GeneratorDataset`、map/batch/repeat、多进程与 prefetch、自定义 Dataset。
- [inference-and-export.md](./references/inference-and-export.md)：ckpt/MINDIR 导出、Lite 转换与推理、动态 shape 处理。
