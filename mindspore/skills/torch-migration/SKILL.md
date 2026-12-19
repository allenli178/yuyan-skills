---
name: mindspore-torch-migration
description: PyTorch → MindSpore 2.11.0 框架迁移子技能。用于把 torch 模型与训练脚本改写为 MindSpore 写法：优先 mindspore.mint，其次 nn.Module→nn.Cell、forward→construct、backward→value_and_grad、DataLoader→mindspore.dataset、DDP→数据并行、AMP→amp 接口，并完成权重转换与数值对齐。当用户提出 torch 代码迁移、API 对照、权重转换或迁移后精度不一致时使用。
version: 1.2.0
author: YuYan
license: MIT (完整条款见仓库根 LICENSE.md)
---

# PyTorch → MindSpore 迁移

> 所属总技能：[mindspore](../../SKILL.md)。迁移完成后需要提速/多卡时，转 [performance-tuning](../performance-tuning/SKILL.md)。

## 1. 目标

把可运行的 PyTorch 训练工程等价改写为 MindSpore 2.11.0 工程，并用**可量化的对齐手段**证明迁移正确：逐层输出一致、单步 loss 一致、训练曲线趋势一致。

## 2. 适用与不适用

**适用**

- `torch.nn.Module` 网络、训练/评估脚本、`DataLoader` 管道、`DistributedDataParallel`、`torch.cuda.amp` 的迁移。
- 已有 PyTorch 权重（`.pt`/`.pth`）需要转换到 MindSpore `.ckpt`。
- 迁移后精度/收敛异常的原因定位。

**不适用**

- 只在 PyTorch 内做优化 → 不属于本技能范围。
- 迁移后需要自定义算子补齐 → 转 [custom-operator](../custom-operator/SKILL.md)。

## 3. 输入信息

1. PyTorch 版本、模型规模（层数/参数量）、是否有自定义算子/第三方扩展。
2. 迁移范围：仅推理，还是训练全流程。
3. 目标硬件（Ascend/GPU/CPU）与 MindSpore 版本。
4. 是否已有可用的 PyTorch 基线输出（logits、loss、指标），用于对齐。

## 4. 四种迁移策略

| 策略 | 做法 | 优点 | 风险 |
|---|---|---|---|
| **`mindspore.mint`（2.11 首选）** | 优先把 `torch.*` / `torch.nn.*` 换成同名同参的 `mindspore.mint.*` | 参数名/默认值尽量对齐 PyTorch，改动最小 | 覆盖不全，缺的 API 要回退 `nn`/`ops` |
| 手工重写（`nn`/`ops` 路线） | 按模块逐个改写为 `nn.Cell` + `ops.*` | 可控、可优化、可读 | 工作量大，语义差异多 |
| 半自动脚本转换 | MindSpore Dev Toolkit 的 MindConverter 类工具 | 快速出初稿 | 生成代码质量不稳定，仍需手工修 |
| ONNX 中转 | 从 ONNX 导入 | 省去结构改写 | 算子覆盖差、训练不可用 |

> **2.11 结论**：官方映射表大量条目已指向 `mindspore.mint.*`，按"能用 mint 就用 mint，缺的再回退 `nn`/`ops`"迁移；差异全量见 [主 SKILL §2.1 版本差异总表](../../SKILL.md#ver-diff)。
> mint 的已知缺口：`out`、`layout`、`memory_format`、`requires_grad`、部分 `inplace` 参数不支持。

> ⚠️ 待核实：`mindconverter` 等半自动工具在 MindSpore 2.x 的维护状态与可用版本（1.x 时期能力较完整，2.x 请以 Dev Toolkit 文档为准）。

### 4.1 mint 路线 vs 原生路线：判据

先明确 mint 的定位（2.11 API 页原文）：**实验性接口**，用法与业界主流（PyTorch）对齐；**图编译等级 `O0` 与 PyNative 下性能优于 `ops`**；**暂不支持 CPU、GPU 后端**（当前仅 Ascend）。

| 判断项 | 选 `mint` | 选原生 `nn`/`ops` |
|---|---|---|
| 后端 | 昇腾（Ascend） | CPU/GPU 也必须跑 → 必须原生 |
| 性能诉求 | `jit_level=O0` 或 PyNative 调试期 | 需要用 `O1` 编译优化、图算融合、下沉 → 原生更成熟 |
| API 覆盖 | 该模块在 mint 列表里（`mint.nn`、`mint.optim`、`mint.linalg`、`mint.special`、`mint.distributed`） | mint 没有该 API，或需要 `out=`/`layout`/`memory_format`/`requires_grad`/`inplace` 等参数 |
| 并行与自定义 | 纯数据并行、标准层结构 | 半自动/自动并行、自定义算子、`nn.Cell` 细粒度控制 |
| 精度语义 | 希望与 PyTorch 默认值一致（如 `BatchNorm2d` 的 momentum 语义） | 需要 MindSpore 原生语义或历史权重对齐 |

实践约定：

1. **逐模块判定，不整体切换**：同一个网络里，`mint.nn.Linear/Conv2d/CrossEntropyLoss` 与 `nn.Cell` 可以混用。
2. **先用 mint 改结构，再按性能/平台回退**：mint 跑通数值后，若 `jit_level=O1` 收益明显或需上 GPU，再把热点模块换回 `nn`/`ops`。
3. **自定义 `nn.Cell` 里可以直接调用 `mint.*` 函数**；`mint.nn.*` 也是 `Cell`，可正常注册为子模块。
4. **不要为了用 mint 而放弃必要的 MindSpore 能力**：并行策略、重计算、自定义算子都仍走原生接口。

### 4.2 mint 训练闭环示例

```python
import mindspore as ms
from mindspore import mint, nn

ms.set_device("Ascend", 0)
ms.set_seed(1)


class Net(nn.Cell):
    def __init__(self, num_classes=10):
        super().__init__()
        self.fc1 = mint.nn.Linear(784, 128)
        self.fc2 = mint.nn.Linear(128, num_classes)
        self.act = mint.nn.ReLU()

    def construct(self, x):
        return self.fc2(self.act(self.fc1(x)))


net = Net()
loss_fn = mint.nn.CrossEntropyLoss()
optimizer = mint.optim.AdamW(net.trainable_params(), lr=1e-3)


def forward_fn(data, label):
    logits = net(data)
    return loss_fn(logits, label), logits


grad_fn = ms.value_and_grad(forward_fn, None, optimizer.parameters, has_aux=True)


def train_step(data, label):
    (loss, _), grads = grad_fn(data, label)
    optimizer(grads)
    return loss


for data, label in dataset.create_tuple_iterator():
    loss = train_step(data, label)
```

要点：

- mint 自带 `mint.nn`（`Linear`/`Conv1d~3d`/`BatchNorm1d~3d`/`GroupNorm`/`LayerNorm`/`Dropout`/`Embedding`/各类 Loss）、`mint.optim`（`SGD`/`Adam`/`AdamW`/`FusedAdamW`）、`mint.distributed`（`all_reduce`/`all_gather` 等）、`mint.linalg`、`mint.special`。
- 损失、优化器都可以混用原生实现（如 `nn.CrossEntropyLoss` 配 `mint.optim.AdamW`），按可用性择优。
- 迁移期建议 `jit_level=O0` 或 PyNative 先对齐数值，再评估是否切 `O1`。

> ⚠️ 待核实：`mint.optim.AdamW` 等优化器的参数名（`lr`/`weight_decay`/`betas`）与是否存在对应 lr scheduler，需按 `mindspore.mint.optim` API 页确认（doc-sources #37）。

## 5. 迁移工作流

### 步骤 1：盘点 API 使用点

在 PyTorch 工程中检索并列出：

```bash
grep -rn "torch\.\|from torch\|F\." --include=*.py .
```

按类别归类：张量操作、`nn` 层、损失、优化器、数据加载、分布式、混合精度、保存加载、编译/导出。**每一类都去映射表确认对应写法**（见 [api-mapping.md](./references/api-mapping.md)），并在 2.11 映射表中优先查 `mindspore.mint.*` 一栏。

官方资料入口（2.11）：迁移指南 `tutorials/zh-CN/r2.11.0/model_migration/model_migration.html`；映射表 `docs/zh-CN/r2.11.0/note/api_mapping/pytorch_api_mapping.html`；mint 说明 `docs/zh-CN/r2.11.0/features/mint.html`。
> **2.11 结论**：旧的 `migration_guide/overview.html` 已不提供，迁移指南移到 `tutorials/zh-CN/r2.11.0/model_migration/`。差异全量见 [主 SKILL §2.1 版本差异总表](../../SKILL.md#ver-diff)。

### 步骤 2：网络结构改写

```python
# PyTorch
import torch.nn as nn

class Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.fc = nn.Linear(128, 10)

    def forward(self, x):
        return self.fc(x)
```

```python
# MindSpore
from mindspore import nn

class Net(nn.Cell):
    def __init__(self):
        super().__init__()
        self.fc = nn.Dense(128, 10)

    def construct(self, x):
        return self.fc(x)
```

对应关系：`nn.Module`→`nn.Cell`、`forward`→`construct`、`nn.Linear`→`nn.Dense`、`nn.Conv2d`→`nn.Conv2d`、`nn.BatchNorm2d`→`nn.BatchNorm2d`、`nn.ReLU`→`nn.ReLU`、`nn.Sequential`→`nn.SequentialCell`。

> **2.11 提示**：同一段逻辑也可以直接写成 `mindspore.mint` 版本（`mindspore.mint.nn.Linear`、`mindspore.mint.nn.Conv2d` 等），参数与 PyTorch 基本一致，适合先跑通再决定是否改写为 `nn`/`ops` 风格。两条路线不要在同一模块里混用。

### 步骤 3：逐模块数值对齐（关键步骤）

不要等整个模型改完才验证。每改完一个子模块就做一次对齐：

```python
import numpy as np

# 同一份输入，分别喂给 torch 模块与 mindspore 模块，比较输出
np.testing.assert_allclose(ms_out, torch_out, rtol=1e-4, atol=1e-5)
```

- 输入用固定的 `numpy` 数组，**不要各自随机**。
- 含 `BatchNorm`/`Dropout` 的模块先切到推理模式对比，再对比训练模式（统计量会引入差异）。
- 首层就对不上时优先查：输入 layout（NCHW/NHWC）、padding、dtype、权重是否真的转换成功。

### 步骤 4：训练循环改写

```python
# PyTorch
optimizer.zero_grad()
logits = model(data)
loss = loss_fn(logits, label)
loss.backward()
optimizer.step()
```

```python
# MindSpore
def forward_fn(data, label):
    logits = net(data)
    return loss_fn(logits, label), logits

grad_fn = ms.value_and_grad(forward_fn, None, optimizer.parameters, has_aux=True)

def train_step(data, label):
    (loss, _), grads = grad_fn(data, label)
    optimizer(grads)          # 无需 zero_grad，weight_decay 在优化器内
    return loss
```

- `optimizer.zero_grad()` 在 MindSpore 中**不存在也不需要**。
- `weight_decay` 写在优化器构造参数中，不要再加到 loss。
- `torch.no_grad()` 没有直接对应：推理用 `net.set_train(False)`，局部阻断梯度用 `ops.stop_gradient(x)`。
- 详细改写（含学习率调度、梯度裁剪、分布式）见 [training-loop-migration.md](./references/training-loop-migration.md)。

### 步骤 5：数据管道改写

| PyTorch | MindSpore |
|---|---|
| `torch.utils.data.Dataset` | 自定义类实现 `__getitem__`/`__len__` + `ds.GeneratorDataset` |
| `DataLoader(dataset, batch_size, shuffle, num_workers)` | `GeneratorDataset(..., shuffle=True, num_parallel_workers=n)` + `.batch()` |
| `collate_fn` | `dataset.batch(..., per_batch_map=...)` 或在 Dataset 内处理 |
| `transforms.Compose` | `ds.vision.*` / `ds.transforms.*` 组成的 `operations` 列表 |

注意：MindSpore 数据管道默认由 C++ 侧执行，`map` 中的操作尽量用内置 transform；纯 Python 逻辑需要 `python_multiprocessing=True`。细节见 [data-processing](../data-processing/SKILL.md)。

### 步骤 6：权重转换

```python
import numpy as np
import torch
import mindspore as ms

torch_sd = torch.load("model.pth", map_location="cpu")

new_params = []
for name, tensor in torch_sd.items():
    new_params.append({"name": name, "data": ms.Tensor(tensor.detach().numpy())})

ms.save_checkpoint(new_params, "model.ckpt")
```

- 键名必须与 MindSpore 网络中 `parameters_dict()` 的键一致（形如 `features.0.weight`）。层名改了就要同步改键名。
- 形状不一致时不要盲目转置：先确认是**命名差异**还是**真实布局差异**（如 `Conv2d` 权重布局、`Dense` 的 `(out, in)`）。
- 转换后立即加载并检查：

```python
param_dict = ms.load_checkpoint("model.ckpt")
not_loaded, not_in_ckpt = ms.load_param_into_net(net, param_dict)
assert not not_loaded and not not_in_ckpt, (not_loaded, not_in_ckpt)
```

### 步骤 7：整体验收

见第 7 节。

## 6. 关键语义差异速查

| 项 | PyTorch | MindSpore 2.11.0 | 影响 |
|---|---|---|---|
| 前向方法 | `forward` | `construct` | 不改名不生效 |
| BatchNorm 动量 | `moving = (1-m)*moving + m*batch`，默认 0.1 | `moving = m*moving + (1-m)*batch`，默认 0.9（文档标注 2.9.0 之后将改为 0.1 + `track_running_stats`） | 直接照搬会导致统计量更新速度不同；迁移时显式 `momentum=1-torch_momentum`，并核对实际签名 |
| Dropout 概率 | `p` = 丢弃率 | 2.11 的 `nn.Dropout(keep_prob=0.5, p=None)` **已支持 `p`（丢弃率，同义）**；`keep_prob` 已废弃 | 优先写 `nn.Dropout(p=0.1)`；旧代码的 `keep_prob=0.9` 等价于 `p=0.1` |
| Conv2d padding | `padding=0` 默认 | `pad_mode="same"` 默认（文档标注 2.9.0 之后将改为 `padding_mode='zeros'` + `bias=True`） | 输出尺寸不一致，必须显式写 `pad_mode="pad", padding=p` |
| 维度参数名 | `dim` | 多数算子用 `axis`（`mint` 侧多为 `dim`） | `ops.softmax(x, axis=-1)`；mint 侧按 PyTorch 习惯传 `dim` |
| 原地操作 | 常见（`relu_`、`add_`） | 图模式不支持原地改写 | 改为函数式写法 |
| 形状变换 | `x.view(...)` | `ops.reshape(x, shape)` / `x.reshape(...)` | `view` 语义依赖内存连续性，MindSpore 不保证 |
| 截断梯度 | `x.detach()` | `ops.stop_gradient(x)` | — |
| 训练/推理切换 | `model.train()/eval()` | `net.set_train(True/False)` | 影响 Dropout/BN |
| 参数遍历 | `model.parameters()` | `net.trainable_params()` / `net.get_parameters()` | 优化器只应更新可训练参数 |
| 权重存取 | `state_dict()`/`load_state_dict()` | `parameters_dict()`/`load_param_into_net` | 键名规则不同 |
| 优化器 | `torch.optim.Adam(params, lr, weight_decay)` | `nn.Adam(params, learning_rate, weight_decay=...)` | 参数名 `lr`→`learning_rate` |
| 分布式 | `DistributedDataParallel(model)` | 不包装模型，改用 `parallel_mode=DATA_PARALLEL` + `init()`（2.11 也可用 `AutoParallel`） | 见性能技能 |
| 混合精度 | `autocast` + `GradScaler` | `amp.auto_mixed_precision` / `amp.build_train_network` + loss scale | 见性能技能 |
| 设备迁移 | `model.to("cuda")` | `ms.set_device("Ascend", 0)` | MindSpore 不做显式 `.to(device)`；`set_context(device_target=...)` 已弃用 |
| 随机种子 | `torch.manual_seed` | `ms.set_seed` | 两边随机序列不同，不可逐位对比随机结果 |

完整 API 对照见 [api-mapping.md](./references/api-mapping.md)。

## 7. 验收标准

按顺序全部通过才算迁移完成：

1. **结构对齐**：参数名/形状一一对应，`load_param_into_net` 无残留。
2. **逐层对齐**：关键子模块输出 `allclose`（fp32：`atol=1e-5`；fp16：`atol=1e-3`）。
3. **单步对齐**：同一 batch 上 loss 相对误差 < 1%（混合精度场景放宽）。
4. **趋势对齐**：跑 1~3 epoch，loss 曲线趋势与指标量级一致。
5. **功能对齐**：推理脚本、导出模型、评估指标与基线一致。
6. **性能可接受**：给出 step 耗时对比；不达标转性能技能。

## 8. 输出模板

```markdown
## 迁移结论
[整体可迁移性，主要风险点]

## 映射方案
| PyTorch | MindSpore | 备注 |
|---|---|---|
| nn.Linear | nn.Dense | 参数名 in/out_channels |

## 关键改写
[网络、训练循环、数据管道、权重转换的代码]

## 对齐结果
- 逐层：<模块名> max_abs_err=...
- 单步 loss：torch=... / ms=...
- 1 epoch 指标：torch=... / ms=...

## 遗留问题
- [不支持的算子/需要自定义算子的位置]

## 待核实
- [⚠️ 待核实 条目]
```

## 9. 自检

- [ ] 已完整盘点 torch API 使用点，无遗漏项。
- [ ] 每个子模块都有对齐证据，不是只看最终 loss。
- [ ] BN 动量、Conv padding、axis/dim 三类语义差异已逐项确认。
- [ ] 权重转换后 `load_param_into_net` 无未加载/多余参数。
- [ ] 图模式下的禁止写法（NumPy、print、in-place）已清理。
- [ ] 未把"能跑"当作"迁移正确"。

## 10. 参考文件

- [api-mapping.md](./references/api-mapping.md)：分门别类的 PyTorch ↔ MindSpore API 对照与差异说明。
- [training-loop-migration.md](./references/training-loop-migration.md)：训练循环、优化器/调度器、数据加载、分布式与 AMP 的完整改写示例。
