# 图模式、编译优化与混合精度（MindSpore 2.11.0）

## 1. 编译层：`mode` 与 `jit_level`

```python
import mindspore as ms

ms.set_device("Ascend", 0)                        # 2.11：设备 + 卡号
# 执行模式仍用 set_context；其余参数的新旧入口见 references/environment-and-versions.md 第 4 节
ms.set_context(mode=ms.GRAPH_MODE)


# 编译等级在函数级指定（替代全局 jit_config；net 为已定义网络）
@ms.jit(jit_level="O1")
def step(x):
    return net(x)
```

| `jit_level` | 含义 | 适用 |
|---|---|---|
| `O0` | 关闭非必要优化，逐算子执行 | 调试、自定义算子、动态 shape 保底 |
| `O1` | 使能常用优化与自动算子融合，仍逐算子执行 | 通用训练起点 |

> **2.11 结论**：`jit_level` 只接受 `O0`/`O1`，整图下沉改用 `JitConfig(exc_mode="sink")`（`ms.jit` 关键字参数中没有 `exc_mode`）。差异全量见 [主 SKILL §2.1 版本差异总表](../../../SKILL.md#ver-diff)。

整图下沉需要 `JitConfig(exc_mode="sink")`（`ms.jit` 的关键字参数里没有 `exc_mode`）：

```python
from mindspore import JitConfig

jit_cfg = JitConfig(jit_level="O1", exc_mode="sink")
```

`exc_mode` 取值：`auto`（框架自选）/`sink`（整图下发，仅昇腾）/`no_sink`（逐算子异步下发）。

> ⚠️ 待核实：2.11 的 `ms.jit` 关键字参数中没有 `exc_mode`，`JitConfig(exc_mode="sink")` 应如何应用到网络/函数（doc-sources #3）。

要点：

- 下沉（`exc_mode="sink"`）要求 **静态 shape**；动态 shape 用 `O0`/`O1`，并可用 `ms.jit(dynamic=1)` 让框架自动检测 shape 变化。
  > ⚠️ 待核实：`O1` 对动态 shape 的具体限制（是否允许 batch 维变化），以及 `jit(dynamic=1)` 与 `exc_mode="sink"` 是否互斥，需按目标版本实测。
- 网络初始化后不要切换 `jit_level` / `exc_mode`。
- 自定义算子在昇腾上建议固定 `O0`，见 [custom-operator](../../custom-operator/SKILL.md)。

## 2. 图算融合

> **2.11 结论**：`set_context(enable_graph_kernel=True)` 已不在参数表中，融合策略用环境变量 `MS_DEV_GRAPH_KERNEL_FLAGS`。差异全量见 [主 SKILL §2.1 版本差异总表](../../../SKILL.md#ver-diff)。

```bash
# 设置融合策略（默认 opt_level=2）
export MS_DEV_GRAPH_KERNEL_FLAGS="--opt_level=2"
# 只看关键过程（生成 graph_kernel_dump 目录）
export MS_DEV_GRAPH_KERNEL_FLAGS="--opt_level=2 --dump_as_text"
# 临时禁止某些算子参与融合，用于定位精度问题
export MS_DEV_GRAPH_KERNEL_FLAGS="--disable_cluster_ops=MatMul,Add"
```

- 可配置项包括 `opt_level`、`enable_expand_ops`、`disable_expand_ops`、`enable_cluster_ops`、`disable_cluster_ops`、`disable_fusion_pattern`、`enable_pass`、`disable_pass`、`dump_as_text`、`path`（读 json 配置）。
- 图算融合主要收益在 elementwise 链、reduce、broadcast 组合场景。
- 出现精度异常或编译失败时，先降 `opt_level` 或 `--disable_cluster_ops` 排除融合因素。
- 动态图侧另有 `MS_DEV_PYNATIVE_FUSION_FLAGS`（如 `--opt_level=1 --enable_ops=MatMul`）。
  > ⚠️ 待核实：2.11 下，图算融合是否默认开启（2.10 版本说明提到"协同图算融合"升级），以及 `enable_graph_kernel` 是否仍被兼容，需在目标环境实测。

## 3. 编译缓存

```bash
export MS_COMPILER_CACHE_ENABLE=1
export MS_COMPILER_CACHE_PATH=./compile_cache
```

- 首次运行生成与硬件无关的编译缓存（MINDIR），后续同脚本可直接加载，减少启动编译时间。
- 仅当网络脚本未变化时有效；脚本改动检测不完整，改动后建议清缓存。
- 缓存目录会按 `rank_${rank_id}` 分目录。

> **2.11 结论**：编译缓存用环境变量 `MS_COMPILER_CACHE_ENABLE`/`MS_COMPILER_CACHE_PATH`。差异全量见 [主 SKILL §2.1 版本差异总表](../../../SKILL.md#ver-diff)。

## 4. 昇腾精度模式（整网粒度）

```python
import mindspore as ms

ms.device_context.ascend.op_precision.precision_mode("allow_mix_precision")
```

| `precision_mode` | 行为 |
|---|---|
| `force_fp16` | 算子同时支持 fp16/fp32 时选 fp16 |
| `allow_fp32_to_fp16` | 矩阵类用 fp16，矢量类保持原精度 |
| `allow_mix_precision` | 按内置策略自动把部分算子降到 fp16/bf16 |
| `must_keep_origin_dtype` | 保持原图精度（**2.11 框架默认**） |
| `force_fp32` | 矩阵算子输入 fp16 时强制 fp32 输出 |
| `allow_fp32_to_bf16` / `allow_mix_precision_fp16` / `allow_mix_precision_bf16` | bf16 / fp16 变体 |

> **2.11 结论**：`precision_mode` 入口改为 `ms.device_context.ascend.op_precision.precision_mode(...)`，框架默认值由 `force_fp16` 变为 `must_keep_origin_dtype`（排查"为什么没有自动降精度"先确认这一项）。差异全量见 [主 SKILL §2.1 版本差异总表](../../../SKILL.md#ver-diff)。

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
| `auto`（2.11 新增，实验性） | 按算子名单处理：`auto_whitelist` 转低精度、`auto_blacklist` 保 fp32、`promote_list` 提升到输入中最高精度浮点类型、其余沿用输入类型 |

`auto` 名单（2.11 官方列出，节选）：

- `auto_whitelist`：`Conv2D/Conv3D/Conv2DTranspose/Convolution`、`MatMul`、`BatchMatMul`、`Dense`、`PReLU`、`Einsum`、`Addmm/Addbmm/Addmv/Baddbmm/Mv` 等。
- `auto_blacklist`：`Pow`、`Exp`、`Log`、`Log2/Log10/Log1p`、`Reciprocal`、`Rsqrt`、`Tan`、`Softplus`、`LayerNorm`、`BatchNorm`、`GroupNorm`、`KLDivLoss`、`Softmax`、`LogSoftmax`、`CumSum/CumProd`、`Norm`、`NLLLoss` 等。
- `promote_list`：`Addcdiv`、`Addcmul`、`Cross`、`Dot`、`GridSampler2D/3D`、`BiasAdd`、`AddN`、`Concat`。

> **2.11 结论**：`amp_level`/`level` 新增实验性 `"auto"`：输出可能是低精度（loss 前需手动 `astype(mstype.float32)`）、Cell 的 `to_float` 优先、仍需避免重复转换。差异全量见 [主 SKILL §2.1 版本差异总表](../../../SKILL.md#ver-diff)。

工程建议：**从 `amp_level="O2"` 开始**（BN 保持 fp32，数值更稳），不达标再考虑 `O3` 或 `auto`；`O1` 用于只想加速部分算子的保守场景。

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

> ⚠️ 待核实：`FixedLossScaleUpdateCell`/`DynamicLossScaleUpdateCell` 的签名（是否需要 `scale_factor`/`scale_window`）在 2.11 是否与旧版一致，用前查 API 页。

## 7. 溢出（NaN/Inf）排查

1. **利用框架返回的 overflow 标志**：`nn.TrainOneStepWithLossScaleCell` 会返回 `overflow`，可在训练循环里计数并打印首次溢出的 step。

```python
loss, overflow, scaling_sens = train_net(data, label)
if overflow:
    print("overflow at this step, loss scale =", scaling_sens)
```

2. **缩小范围**：固定输入与权重，逐层打印/对比 fp32 与 fp16 输出，找到第一个偏离层。
3. **常见溢出点**：`exp`、`log`、除法、`softmax`（大 logits）、`LayerNorm`、大 reduction、fp16 累加。
4. **常用修复**：
   - 该模块保持 fp32（用 `ms.amp.custom_mixed_precision` 指定黑名单，⚠️ 待核实具体参数）；
   - 提高/降低 loss scale，或改用动态 scale；
   - 计算前做数值稳定处理（减最大值、加 eps）；
   - 关键归约用 fp32 累加。

> ⚠️ 待核实：`MS_ASCEND_CHECK_OVERFLOW_MODE` 的合法取值与是否仍生效——2.11 的环境变量清单未收录该变量，建议优先用上面的 overflow 标志与 `MS_ALLOC_CONF` 相关配置。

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
| loss 变 NaN | 溢出、scale 过大、fp16 累加 | 用 overflow 标志定位、改动态 scale、关键处 fp32 |
| 精度掉点明显 | `O3` 过于激进、BN/LN 被转 fp16 | 改 `amp_level="O2"`，确认黑名单生效 |
| `jit_level="O2"` 直接报错 | 2.11 已不支持编译等级 O2 | 改 `O1`；需要下沉时用 `JitConfig(exc_mode="sink")` |
| 图算融合后结果错误 | 融合 pass 与特定算子冲突 | `MS_DEV_GRAPH_KERNEL_FLAGS` 降 `opt_level` 或 `--disable_cluster_ops` 复测 |
| 启动极慢 | 每次重新编译 | `MS_COMPILER_CACHE_ENABLE=1` + `MS_COMPILER_CACHE_PATH` |
| `auto` 等级下 loss 报 dtype 不一致 | `auto` 网络输出为低精度 | 输出显式 `astype(mstype.float32)` |
