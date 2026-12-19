# 图模式、编译优化与混合精度

## 1. 编译层：`mode` 与 `jit_level`

```python
import mindspore as ms

ms.set_context(
    mode=ms.GRAPH_MODE,
    device_target="Ascend",
    jit_config={"jit_level": "O2"},
)
```

| `jit_level` | 含义 | 适用 |
|---|---|---|
| `O0` | 关闭非必要优化，逐算子执行 | 调试、自定义算子、动态 shape 保底 |
| `O1` | 使能常用优化与自动算子融合，仍逐算子执行 | 通用训练起点 |
| `O2` | 图下沉（整图下发到 device），可做大粒度图优化（图融合、通信融合、UB 融合）并消除 host 调度开销 | 静态 shape、追求吞吐的训练 |

要点：

- `O2` 要求 **静态 shape**；动态 shape 只能用 `O0`/`O1`。
  > ⚠️ 待核实：`O1` 对动态 shape 的具体限制（是否允许 batch 维变化），以及各版本"默认 `jit_level`"的取值（官方说明为：未设置时由框架按产品类型自动选择，Atlas 训练产品为 O2，其余为 O0）。
- 网络初始化后不要切换 `jit_level`。
- 自定义算子在昇腾上建议固定 `O0`，见 [custom-operator](../../custom-operator/SKILL.md)。

## 2. 图算融合

```python
ms.set_context(enable_graph_kernel=True)
# 或使用更细粒度控制（优先级高于 enable_graph_kernel）
ms.set_context(graph_kernel_flags="--opt_level=2")
```

- `opt_level`：0 关闭、1 基础算子融合、2 增加 CSE/算术简化等、3 更激进（可能不稳定）。
- 图算融合主要收益在 elementwise 链、reduce、broadcast 组合场景。
- 出现精度异常或编译失败时，先把 `opt_level` 降到 1 或关闭，确认是否融合导致。

## 3. 编译缓存

```python
ms.set_context(enable_compile_cache=True, compile_cache_path="./compile_cache")
```

- 首次运行生成与硬件无关的编译缓存（MINDIR），后续同脚本可直接加载，减少启动编译时间。
- 仅当网络脚本未变化时有效；脚本改动检测不完整，改动后建议清缓存。
- 缓存目录会按 `rank_${rank_id}` 分目录。

## 4. 昇腾精度模式（推理/整网粒度）

```python
ms.set_context(device_target="Ascend",
               ascend_config={"precision_mode": "allow_mix_precision"})
```

| `precision_mode` | 行为 |
|---|---|
| `force_fp16` | 算子同时支持 fp16/fp32 时选 fp16（推理默认） |
| `allow_fp32_to_fp16` | 矩阵类用 fp16，矢量类保持原精度 |
| `allow_mix_precision` | 按内置策略自动把部分算子降到 fp16/bf16 |
| `must_keep_origin_dtype` | 保持原图精度 |
| `force_fp32` | 矩阵算子输入 fp16 时强制 fp32 输出 |
| `allow_fp32_to_bf16` / `allow_mix_precision_fp16` / `allow_mix_precision_bf16` | bf16 / fp16 变体 |

先确认 `precision_mode` 与框架侧 AMP 的关系：**二者是不同层次的开关**，不要同时开启后归因不清。

## 5. 自动混合精度

### 5.1 三种入口

```python
# 入口 A：转换网络（最常用）
net = ms.amp.auto_mixed_precision(net, amp_level="O2", dtype=ms.float16)

# 入口 B：Model 直接指定
model = ms.Model(net, loss_fn=loss_fn, optimizer=optimizer, amp_level="O2")

# 入口 C：构建带 loss scale 的训练网络
loss_scale_manager = ms.amp.DynamicLossScaleManager()
train_net = ms.amp.build_train_network(net, optimizer, loss_fn,
                                       level="O2",
                                       loss_scale_manager=loss_scale_manager)
```

### 5.2 `amp_level` 语义

| 级别 | 行为 |
|---|---|
| `O0` | 不转换 |
| `O1` | 仅白名单内 Cell/算子转低精度，其余保持原精度 |
| `O2` | 黑名单外全部转低精度（BatchNorm/LayerNorm 等保持 fp32） |
| `O3` | 全网转低精度 |

内置黑白名单（官方列出）：

- 白名单示例：`Conv1d/2d/3d`、`Conv*Transpose`、`Dense`、`LSTMCell`、`RNNCell`、`GRUCell`、`ops.MatMul`、`ops.BatchMatMul`、`PReLU`、`ReLU`、`Ger`。
- 黑名单：`BatchNorm1d/2d/3d`、`LayerNorm`。

工程建议：**从 `O2` 开始**（BN 保持 fp32，数值更稳），不达标再考虑 `O3`；`O1` 用于只想加速部分算子的保守场景。

### 5.3 关键禁忌

- 重复转换：已经 `auto_mixed_precision` 处理过的网络，再用 `Model`/`build_train_network` 时必须把 `amp_level`/`level` 设为 `O0`，否则会叠加 cast，层数膨胀、性能下降。
- `Model` 使用混合精度时必须同时传 `optimizer`，否则 AMP 不生效。
- `dtype` 可选 `ms.float16` 或 `ms.bfloat16`；bf16 动态范围更大，溢出风险低于 fp16。

## 6. Loss Scale

```python
# 固定 scale：简单，需人工调参
lsm = ms.amp.FixedLossScaleManager(loss_scale=1024.0, drop_overflow_update=False)

# 动态 scale：自动调整，推荐
lsm = ms.amp.DynamicLossScaleManager()

train_net = ms.amp.build_train_network(net, optimizer, loss_fn,
                                       level="O2", loss_scale_manager=lsm)
```

自定义训练循环时用 `nn.TrainOneStepWithLossScaleCell` 配合 scale 更新 Cell：

```python
from mindspore import nn

scale_sense = nn.FixedLossScaleUpdateCell(loss_scale_value=1024.0)
train_net = nn.TrainOneStepWithLossScaleCell(net_with_loss, optimizer,
                                             scale_sense=scale_sense)
loss, overflow, scaling_sens = train_net(data, label)
```

> ⚠️ 待核实：`FixedLossScaleUpdateCell`/`DynamicLossScaleUpdateCell` 的签名（是否需要 `scale_factor`/`scale_window`）在 2.x 小版本间是否一致，用前查 API 页。

## 7. 溢出（NaN/Inf）排查

1. **打开溢出检测**：

```bash
export MS_ASCEND_CHECK_OVERFLOW_MODE=INFNAN_MODE
```

> ⚠️ 待核实：该环境变量的合法取值（如 `SATURATION_MODE` / `INFNAN_MODE`）及生效版本。

2. **缩小范围**：固定输入与权重，逐层打印/对比 fp32 与 fp16 输出，找到第一个偏离层。
3. **常见溢出点**：`exp`、`log`、除法、`softmax`（大 logits）、`LayerNorm`、大 reduction、fp16 累加。
4. **常用修复**：
   - 该模块保持 fp32（用 `ms.amp.custom_mixed_precision` 指定黑名单，⚠️ 待核实具体参数）；
   - 提高/降低 loss scale，或改用动态 scale；
   - 计算前做数值稳定处理（减最大值、加 eps）；
   - 关键归约用 fp32 累加。

## 8. 精度回归

混合精度是"用精度换性能"，必须回归：

```python
# 与 fp32 基线对比同一 batch 的 logits
np.testing.assert_allclose(fp16_out, fp32_out, rtol=1e-2, atol=1e-3)

# 指标层面：跑完整验证集，比较 top-1 等指标
```

判定：

- fp16/bf16 推理：`atol=1e-3` 量级可接受，个别模型需放宽；
- 训练：最终指标下降不超过预设阈值（团队自定，通常 <0.5%）；
- 若 loss 曲线前期明显异常，优先怀疑 loss scale 与溢出，而不是调学习率。

## 9. 常见问题

| 现象 | 可能原因 | 处理 |
|---|---|---|
| 开了 AMP 反而更慢 | 重复转换 / 小算子频繁 cast / 带宽瓶颈 | 检查 `amp_level` 是否 O0、合并小算子 |
| loss 变 NaN | 溢出、scale 过大、fp16 累加 | 开溢出检测、改动态 scale、关键处 fp32 |
| 精度掉点明显 | `O3` 过于激进、BN/LN 被转 fp16 | 改 `O2`，确认黑名单生效 |
| `jit_level=O2` 报动态 shape 错误 | 输入 shape 不固定 | 固定 shape 或降为 O1 |
| 图算融合后结果错误 | 融合 pass 与特定算子冲突 | 关闭融合或降 `opt_level` 复测 |
| 启动极慢 | 每次重新编译 | 开 `enable_compile_cache` |
