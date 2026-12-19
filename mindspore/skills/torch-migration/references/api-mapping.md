# PyTorch ↔ MindSpore 2.11.0 API 映射表

> 本表是迁移与日常开发的速查手册，按"用途分类"组织。**参数名、默认值、输入输出顺序都可能不同**，改代码时必须逐项核对，不能只看函数名。
> 官方完整对照（含每个 API 的差异对比链接）：https://www.mindspore.cn/docs/zh-CN/r2.11.0/note/api_mapping/pytorch_api_mapping.html
> **2.11 变化**：官方映射表已把大量条目改指向 `mindspore.mint.*`（PyTorch-like API，参数与 PyTorch 尽量一致）。迁移顺序建议：先查 `mindspore.mint`，对不上再回退本表的 `nn`/`ops` 写法。mint 说明见 https://www.mindspore.cn/docs/zh-CN/r2.11.0/features/mint.html

## 1. 通用差异参数（MindSpore 不提供）

官方明确列出的"通用差异参数"：这些参数在 MindSpore 中通常不存在，不要照搬。

| 参数 | PyTorch 含义 | MindSpore 现状 |
|---|---|---|
| `out` | 结果写入指定 Tensor | 无此机制（mint 也暂未支持） |
| `layout` | 内存布局（strided/sparse_coo） | 无此机制 |
| `device` | Tensor 存放设备 | 通过 `ms.set_device(device_target, device_id)` 全局指定 |
| `requires_grad` | 是否求梯度 | 用 `Parameter.requires_grad` 控制 |
| `pin_memory` | 锁页内存 | 无此机制 |
| `memory_format` | 内存格式 | 无此机制 |
| `stable` | 稳定排序 | 无此机制 |
| `inplace` | 原地修改 | 仅少量 in-place 算子（如 `assign_add`）；mint 侧部分 API 未支持 |
| `sparse_grad` | 稀疏梯度 | 无此机制 |
| `size_average` / `reduce` | 已废弃的归约参数 | 统一用 `reduction` |

## 2. 导入与运行上下文

| PyTorch | MindSpore 2.11.0 |
|---|---|
| `import torch` | `import mindspore as ms` |
| `import torch.nn as nn` | `from mindspore import nn`；或 `import mindspore.mint as mint` |
| `import torch.nn.functional as F` | `from mindspore import ops`（`F.xxx` → `ops.xxx`） |
| `torch.device("cuda:0")` / `model.to(device)` | `ms.set_device("Ascend", 0)` |
| `torch.manual_seed(1)` | `ms.set_seed(1)` |
| `torch.cuda.synchronize()` | `ms.runtime.launch_blocking()`（调试用，非等价；旧写法 `set_context(pynative_synchronize=True)`） |

> **2.11 变化**：`ms.set_context(device_target=..., device_id=...)` 已标注弃用，设备统一用 `ms.set_device()`；`set_context` 只保留 `mode` 等少量参数仍被推荐。

## 3. 张量创建

| PyTorch | MindSpore 2.11.0 | 说明 |
|---|---|---|
| `torch.tensor(data)` | `ms.Tensor(data)` | NumPy dtype 直接决定 Tensor dtype |
| `torch.zeros(shape)` | `ops.zeros(shape, ms.float32)` | dtype 必须显式给 |
| `torch.ones(shape)` | `ops.ones(shape, ms.float32)` | — |
| `torch.full(shape, v)` | `ops.fill(ms.float32, shape, v)` | — |
| `torch.zeros_like(x)` | `ops.zeros_like(x)` | — |
| `torch.arange(a, b, s)` | `ops.arange(a, b, s)` | — |
| `torch.randn(shape)` | `ops.randn(shape, dtype=ms.float32)` | — |
| `torch.rand(shape)` | `ops.rand(shape, dtype=ms.float32)` | — |
| `torch.eye(n)` | `ops.eye(n, n, ms.float32)` | — |
| `torch.from_numpy(a)` | `ms.Tensor(a)` | 建议 `a.astype(np.float32)` |

## 4. 形状与布局

| PyTorch | MindSpore 2.11.0 |
|---|---|
| `x.view(...)` / `x.reshape(...)` | `ops.reshape(x, shape)` 或 `x.reshape(shape)` |
| `x.permute(0, 2, 1)` | `ops.transpose(x, (0, 2, 1))` |
| `x.transpose(d0, d1)` | `ops.swapaxes(x, d0, d1)` |
| `x.unsqueeze(d)` | `ops.expand_dims(x, d)` |
| `x.squeeze(d)` | `ops.squeeze(x, d)` |
| `x.flatten(1)` | `nn.Flatten(start_dim=1)` |
| `x.repeat(...)` | `ops.tile(x, multiples)` |
| `x.expand(...)` | `ops.broadcast_to(x, shape)` |
| `torch.cat(list, dim)` | `ops.cat(list, axis)` |
| `torch.stack(list, dim)` | `ops.stack(list, axis)` |
| `torch.split(x, size, dim)` | `ops.split(x, size, axis)` |
| `torch.flip(x, dims)` | `ops.flip(x, dims)` |
| `x.contiguous()` | 一般无需调用；确需连续内存时用 `x.ascontiguousarray()`（⚠️ 待核实该 Tensor 方法在目标版本可用性） |

## 5. 数学与归约

| PyTorch | MindSpore 2.11.0 | 注意 |
|---|---|---|
| `torch.matmul` / `@` | `ops.matmul` | — |
| `torch.bmm` | `ops.bmm` | — |
| `torch.einsum` | `ops.einsum` | 表达式语法一致 |
| `torch.sum(x, dim)` | `ops.sum(x, dim)` | 关键字可用 `axis` |
| `torch.mean` / `max` / `min` | `ops.mean` / `ops.max` / `ops.min` | `keepdim`→`keepdims` |
| `torch.softmax(x, dim)` | `ops.softmax(x, axis)` | `dim`→`axis` |
| `torch.log_softmax` | `ops.log_softmax(x, axis)` | — |
| `torch.clamp(x, min, max)` | `ops.clip_by_value(x, min, max)` | 函数名不同 |
| `torch.sigmoid` / `tanh` / `abs` / `sqrt` / `pow` | `ops.sigmoid` / `ops.tanh` / `ops.abs` / `ops.sqrt` / `ops.pow` | — |
| `torch.where(cond, a, b)` | `ops.where(cond, a, b)` | — |
| `torch.gather(x, dim, idx)` | `ops.gather(x, idx, axis)` | **参数顺序不同** |
| `torch.topk(x, k, dim)` | `ops.topk(x, k, dim)` | 返回 `(values, indices)` |
| `torch.argmax(x, dim)` | `ops.argmax(x, dim)` | 无 dim 时返回展平索引 |
| `torch.argmin(x, dim)` | `ops.argmin(x, axis)` | 关键字名不同 |
| `torch.sort(x, dim)` | `ops.sort(x, axis)` | — |
| `F.interpolate(x, size, mode)` | `ops.interpolate(x, size=..., mode=...)` | `mode` 取值字符串一致（`nearest`/`bilinear`/`bicubic`/`area`） |
| `torch.norm(x, p)` | `ops.norm(x, ord=p)` | ⚠️ 待核实关键字名 |

## 6. 网络层

| PyTorch | MindSpore 2.11.0 | 关键差异 |
|---|---|---|
| `nn.Module` | `nn.Cell` | 前向方法为 `construct` |
| `nn.Sequential` | `nn.SequentialCell` | 用法相同 |
| `nn.ModuleList` | `nn.CellList` | 需在 `__init__` 中注册 |
| `nn.Parameter` | `ms.Parameter` | 形状/dtype 语义一致 |
| `nn.Linear(in, out)` | `nn.Dense(in, out)` | 参数名 `in_channels/out_channels`；权重形状同为 `(out, in)` |
| `nn.Conv2d(in, out, k, stride, padding)` | `nn.Conv2d(in_channels, out_channels, kernel_size, stride=1, pad_mode="same", padding=0, ...)` | **padding 默认语义不同**，迁移时显式 `pad_mode="pad", padding=p`（文档标注 2.9.0 之后将改为 `padding_mode='zeros'` + `bias=True`） |
| `nn.ConvTranspose2d` | `nn.Conv2dTranspose` | — |
| `nn.BatchNorm2d(num_features)` | `nn.BatchNorm2d(num_features)` | **momentum 语义相反**，默认值 0.9 vs 0.1；文档标注 2.9.0 之后将改为 `momentum=0.1` + `track_running_stats`，迁移前核对实际签名 |
| `nn.LayerNorm(shape)` | `nn.LayerNorm(normalized_shape)` | `eps`→`epsilon`；轴参数用 `begin_norm_axis`/`begin_params_axis` |
| `nn.GroupNorm(g, c)` | `nn.GroupNorm(num_groups, num_channels)` | — |
| `nn.Dropout(p=0.5)` | `nn.Dropout(keep_prob=0.5, p=None)` | **2.11 已支持 `p`（丢弃率，与 PyTorch 同义）**，优先写 `nn.Dropout(p=...)`；`keep_prob` 已废弃 |
| `nn.Embedding(v, d)` | `nn.Embedding(v, d)` | — |
| `nn.LSTM(...)` | `nn.LSTM(input_size, hidden_size, num_layers, has_bias, batch_first, bidirectional)` | 默认 `batch_first=False`，迁移时按需显式设置 |
| `nn.GRU(...)` | `nn.GRU(...)` | 同上 |
| `nn.MultiheadAttention` | `nn.MultiheadAttention`（⚠️ 待核实目标版本的可用性与参数） | 参数名与实现细节差异较大，建议单独对齐 |
| `register_buffer(...)` | `ms.Parameter(tensor, requires_grad=False)` 或普通 Tensor 属性 | 前者会进入 `parameters_dict()`/ckpt，后者不会 |
| `nn.ReLU` / `nn.GELU` / `nn.SiLU` | `nn.ReLU` / `nn.GELU` / `nn.SiLU` | — |
| `nn.LeakyReLU(negative_slope)` | `nn.LeakyReLU(alpha)` | 参数名不同 |
| `F.relu` / `F.gelu` | `ops.relu` / `ops.gelu` | — |

## 7. 损失函数

| PyTorch | MindSpore 2.11.0 | 注意 |
|---|---|---|
| `nn.CrossEntropyLoss()` | `nn.CrossEntropyLoss()` | 输入为 logits，target 为类别索引（int） |
| `nn.BCEWithLogitsLoss()` | `nn.BCEWithLogitsLoss()` | — |
| `nn.MSELoss()` | `nn.MSELoss()` | `reduction` 取值 `mean/sum/none` 一致 |
| `nn.L1Loss()` | `nn.L1Loss()` | — |
| `nn.NLLLoss()` | `nn.NLLLoss()` | — |
| `F.cross_entropy(logits, target)` | `nn.CrossEntropyLoss()(logits, target)` | 函数式入口建议改为 Cell |
| 自定义 loss 继承 `nn.Module` | 继承 `nn.Cell`，`forward`→`construct` | — |

## 8. 优化器

| PyTorch | MindSpore 2.11.0 |
|---|---|
| `torch.optim.SGD(params, lr, momentum, weight_decay)` | `nn.SGD(params, learning_rate, momentum, weight_decay)` |
| `torch.optim.Adam(params, lr, betas, eps, weight_decay)` | `nn.Adam(params, learning_rate, beta1, beta2, eps, weight_decay=...)` |
| `torch.optim.AdamW(params, lr, weight_decay)` | `nn.AdamWeightDecay(params, learning_rate, beta1, beta2, eps, weight_decay)` |
| `torch.optim.RMSprop` | `nn.RMSProp` |
| `torch.optim.Adagrad` | `nn.Adagrad` |
| `optimizer.zero_grad()` | 不需要（MindSpore 无梯度累积语义） |
| `optimizer.step()` | `optimizer(grads)` |

注意：MindSpore 的 `weight_decay` 在优化器内部实现；PyTorch 的 AdamW 是解耦权重衰减，与 `nn.Adam(weight_decay=...)` 不等价，迁移 AdamW 请用 `nn.AdamWeightDecay`。

## 9. 学习率调度

| PyTorch | MindSpore 2.11.0 |
|---|---|
| `StepLR(opt, step_size, gamma)` | `nn.StepLR(optimizer, step_size, gamma)` |
| `MultiStepLR(opt, milestones, gamma)` | `nn.MultiStepLR(optimizer, milestones, gamma)` |
| `ExponentialLR(opt, gamma)` | `nn.ExponentialLR(optimizer, gamma)` |
| `CosineAnnealingLR(opt, T_max)` | `nn.CosineAnnealingLR(optimizer, T_max, eta_min)` |
| `LambdaLR` | 无直接对应：用 `nn.piecewise_constant_lr` / `nn.cosine_decay_lr` 或自定义函数 |
| warmup + 主调度 | `nn.WarmUpLR` + 主调度组合（签名随版本略有差异，用前查 API） |

## 10. 参数初始化

| PyTorch | MindSpore 2.11.0 |
|---|---|
| `nn.init.normal_(w, std, mean)` | `initializer.Normal(sigma=std, mean=mean)` 或 `weight_init="normal"` |
| `nn.init.xavier_uniform_(w)` | `initializer.XavierUniform()` |
| `nn.init.kaiming_uniform_(w)` | `initializer.HeUniform()` |
| `nn.init.constant_(w, v)` | `initializer.Constant(v)` |
| `nn.init.zeros_` / `ones_` | `initializer.Zero()` / `initializer.One()` |

用法：`nn.Dense(128, 10, weight_init=initializer.HeUniform(), bias_init="zeros")`。

## 11. 数据加载

| PyTorch | MindSpore 2.11.0 |
|---|---|
| `Dataset`（`__getitem__`/`__len__`） | 同类写法 + `ds.GeneratorDataset` |
| `DataLoader(ds, batch_size, shuffle, num_workers)` | `GeneratorDataset(..., shuffle=True, num_parallel_workers=n)` + `.batch()` |
| `collate_fn` | `dataset.batch(..., per_batch_map=fn)` |
| `transforms.Compose` | `operations=[...]` 列表（`ds.vision.*` / `ds.transforms.*`） |
| `DistributedSampler` | `num_shards` + `shard_id` |
| `drop_last=True` | `batch(..., drop_remainder=True)` |

## 12. 分布式

| PyTorch | MindSpore 2.11.0 |
|---|---|
| `dist.init_process_group(...)` | `from mindspore.communication import init; init()` |
| `DistributedDataParallel(model)` | 不包装模型；`ms.set_auto_parallel_context(parallel_mode=ms.ParallelMode.DATA_PARALLEL, gradients_mean=True)`；2.11 推荐 `AutoParallel(net, parallel_mode="semi_auto")` |
| `dist.get_rank()` / `get_world_size()` | `get_rank()` / `get_group_size()` |
| 手动 `all_reduce` | `ops.AllReduce()`、`mindspore.mint.distributed.all_reduce` 或 `mindspore.communication.comm_func.all_reduce`（⚠️ 待核实目标版本入口优先级） |
| `torchrun --nproc_per_node=8` | `msrun --worker_num=8 --local_worker_num=8 net.py` 或 `mpirun -n 8 ...` |

## 13. 混合精度

| PyTorch | MindSpore 2.11.0 |
|---|---|
| `with torch.autocast(...)` | `net = ms.amp.auto_mixed_precision(net, amp_level="O2")` |
| `torch.cuda.amp.GradScaler()` | `ms.amp.DynamicLossScaleManager()` / `FixedLossScaleManager(...)` + `amp.build_train_network(..., loss_scale_manager=...)` |
| `Model(...)` 内建 AMP | `ms.Model(..., amp_level="O2")` |

`amp_level` 取值：`O0` 不变、`O1` 仅白名单转低精度、`O2` 黑名单外全部转低精度（BN 保持 fp32）、`O3` 全部低精度。
> **2.11 变化**：新增实验性 `auto` 等级（算子级 `auto_whitelist`/`auto_blacklist`/`promote_list`），网络输出可能是低精度类型，需要手动转换；`build_train_network` 的 `level` 同样支持 `auto`。

## 14. 保存与加载

| PyTorch | MindSpore 2.11.0 |
|---|---|
| `model.state_dict()` | `net.parameters_dict()` |
| `model.load_state_dict(sd)` | `ms.load_param_into_net(net, param_dict)` |
| `torch.save(obj, path)` | `ms.save_checkpoint(net, path)` |
| `torch.load(path)` | `ms.load_checkpoint(path)` |
| `torch.save({"model": sd, "opt": ...})` | 分别保存网络与优化器，按需分别加载 |

## 15. 编译与导出

| PyTorch | MindSpore 2.11.0 |
|---|---|
| `torch.jit.trace(model, x)` | `@ms.jit` 或直接依赖 `nn.Cell` 的图编译 |
| `torch.jit.script` | 不支持等价机制；按图模式语法改写（`@ms.jit(fullgraph=True)` 更严格） |
| `torch.onnx.export(...)` | `ms.export(net, inputs, file_name="net", file_format="MINDIR")`；`ONNX` 也可导出但算子覆盖有限；`AIR` 已弃用 |

## 16. 调试与其它

| PyTorch | MindSpore 2.11.0 |
|---|---|
| `x.detach()` | `ops.stop_gradient(x)` |
| `with torch.no_grad():` | 推理：`net.set_train(False)`；局部阻断：`ops.stop_gradient` |
| `x.item()` | `x.asnumpy().item()`（限图外） |
| `x.numpy()` | `x.asnumpy()`（限图外） |
| `print(x)` | 图内用 `ops.Print()(x)`；图外可直接打印 Tensor |
| `model.train()` / `model.eval()` | `net.set_train(True)` / `net.set_train(False)` |
| `torch.utils.tensorboard` | `ms.SummaryCollector(summary_dir=...)` |

## 17. 使用建议

1. **先查"功能是否一致"，再看"参数是否一致"**：官方映射表对每个 API 标明"一致 / 功能一致参数名不同 / 差异对比"，标了"差异对比"的必须点进去看。
2. **维度参数统一按 `axis` 写**，遇到不支持的再回退 `dim`。
3. **任何形状变换后打印一次 shape**，不要假设 `view` 和 `reshape` 行为完全一致。
4. 本表未覆盖的算子，去官方映射表按名字搜索；找不到说明可能没有对应实现，需要考虑组合实现或自定义算子。
