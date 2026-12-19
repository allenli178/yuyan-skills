# `ops.Custom` 用法与自定义算子调试（MindSpore 2.11.0）

## 1. 接口签名

```python
mindspore.ops.Custom(func, out_shape=None, out_dtype=None, func_type="pyfunc", bprop=None, reg_info=None)
```

| 参数 | 说明 |
|---|---|
| `func` | 自定义算子实现：Python 函数（`pyfunc`）、`.so:符号`（GPU/CPU 的 `aot`）、算子名或 `<infer.cc>:算子名`（Ascend 的 `aot`） |
| `out_shape` | 输出 shape：list/tuple，或 `f(input_shapes) -> shape` 的推导函数；C++ infer 时传 `None` |
| `out_dtype` | 输出 dtype：`ms.float32` 等，或推导函数；C++ infer 时传 `None` |
| `func_type` | 仅 `aot`/`pyfunc`（2.11）；默认 `pyfunc` |
| `bprop` | 反向函数，训练场景必需；推理可省略 |
| `reg_info` | 算子注册信息（`CustomRegOp` 生成）：**仅接入 CANN 内置算子时需要**；自研 Ascend C 算子无需传入 |

平台支持（2.11 官方标注）：

- `aot`：`["GPU", "CPU", "Ascend"]`
- `pyfunc`：CPU

> **2.11 变化**：参数顺序与默认值都变了——旧版是 `Custom(func, bprop, out_dtype, func_type="hybrid", out_shape, reg_info)`，新版是 `Custom(func, out_shape, out_dtype, func_type="pyfunc", bprop, reg_info)`。**一律用关键字传参**，避免位置参数错位；旧版支持的 `hybrid`/`akg`/`tbe`/`aicpu`/`julia` 已不在支持列表。

> ⚠️ 待核实：2.11 的 Ascend C AOT 教程示例仍写成 `Custom(func, bprop=None, out_dtype=None, func_type="aot", out_shape=None, reg_info=None)`，与 API 页签名顺序不一致（推测为教程滞后）。以 API 页为准，并用关键字传参。

## 2. 两种快速上手写法

### 2.1 `pyfunc`（CPU，用于参照实现与语义验证）

```python
import numpy as np
import mindspore as ms
from mindspore import ops


def func_multi_output(x1, x2):
    return (x1 + x2), (x1 - x2)


test_pyfunc = ops.Custom(
    func=func_multi_output,
    out_shape=lambda x, _: (x, x),
    out_dtype=lambda x, _: (x, x),
    func_type="pyfunc",
)

x = ms.Tensor(np.ones([4, 4], np.float32))
y = ms.Tensor(np.ones([4, 4], np.float32))
s, d = test_pyfunc(x, y)
print(s.asnumpy()[0, 0], d.asnumpy()[0, 0])    # 2.0 0.0
```

- 只能跑 CPU，**不要用于性能结论**；适合先确认 shape/dtype 推导与数学语义。
- 训练需要反向时补 `bprop`（见第 4 节）。

### 2.2 `aot`（预编译，昇腾对应 Ascend C）

```python
# CPU / GPU：指向编译好的动态库
program = ops.Custom(func="./reorganize.so:CustomReorganize",
                     out_shape=out_shapes, out_dtype=out_types, func_type="aot")
out = program(x, y)

# Ascend C 自研算子：指向已部署的算子名，无需 reg_info
custom_add = ops.Custom(func="AddCustom", out_shape=lambda x, _: x,
                        out_dtype=lambda x, _: x, func_type="aot")

# 接入 CANN 内置算子（如 aclnnCast）：同样 aot，但需要 reg_info
custom_cast = ops.Custom(func="aclnnCast", out_shape=lambda x, dst_type: x,
                         out_dtype=mstype.float32, func_type="aot",
                         reg_info=reg_info)
```

完整昇腾调用样例见 [ascendc-workflow.md](./ascendc-workflow.md)。

> **2.11 变化**：2.4 及更早的 `func_type="hybrid"`（Hybrid DSL，`@kernel` + `output_tensor` 写法）已不在 2.11 支持列表。若手上是 Hybrid DSL 代码，迁移方向是改用 `ops.Custom(func_type="aot")`（Ascend C）或在动态图下改用 `ops.CustomOpBuilder`。

## 3. `CustomRegOp` 注册信息

`reg_info` 只在**通过 `ops.Custom` 接入 CANN 内置算子（aclnn/aclop）**、或 2.4 时代用注册信息描述自研算子的场景下需要；纯 Ascend C 算子包由算子信息库自描述，**不需要** `reg_info`。

```python
from mindspore.ops import CustomRegOp, DataType

reg_info = (CustomRegOp("AddCustom")
            .fusion_type("OPAQUE")
            .input(0, "x", "required")
            .input(1, "y", "required")
            .output(0, "z", "required")
            .attr("bias", "required", "float")     # 无属性时可省略
            .dtype_format(DataType.F16_Default, DataType.F16_Default, DataType.F16_Default)
            .dtype_format(DataType.F32_Default, DataType.F32_Default, DataType.F32_Default)
            .target("Ascend")
            .get_op_info())
```

规则：

- `dtype_format` 的行数与 `DataType` 组合必须与 host 原型中的 `DataType/Format` 列表**逐项对应**。
- 输入输出名与顺序必须与 host 原型一致（最高频错误源）。
- 需要 `MS_DEV_CUSTOM_OPP_PATH` 的场景（旧式 `tbe`/`aicpu`）：把注册信息与实现文件放到同一目录，运行前设置该环境变量为目录绝对路径。

## 4. 反向函数 `bprop`

```python
def bprop(x, y, out, dout):
    # 返回每个输入的梯度，顺序与输入一致
    return dout, dout


op = ops.Custom(func=..., bprop=bprop, ...)
```

- 签名固定为"所有输入 + `out` + `dout`"，返回梯度元组；不需要梯度的输入返回 `None`。
- 逐元素加法这类算子可直接用内置算子替代；只有在必须自定义时再写 `bprop`，并务必用数值梯度校验（有限差分）。

## 5. 调试手段

### 5.1 分层定位

1. **先确认调用侧正确**：用 `pyfunc` 写一份 Python 参照实现，确认 shape/dtype 推导函数与语义无误。
2. **再看编译**：算子工程能否 `./build.sh` 成功；失败多为头文件/环境问题。
3. **再看部署**：`ASCEND_CUSTOM_OPP_PATH` 是否包含 vendor；`ls` 能看到算子信息库。
4. **最后看运行**：图模式报 IR 错误 → 多为 reg_info 与原型不一致；运行期 `EZ3003` → 多为未找到算子实现。

### 5.2 关键日志开关

```bash
export ASCEND_GLOBAL_LOG_LEVEL=1        # CANN：0-DEBUG 1-INFO 2-WARN 3-ERROR
export ASCEND_SLOG_PRINT_TO_STDOUT=1    # 日志直接打到终端
export GLOG_v=2                         # MindSpore 框架日志
export MS_DEV_SAVE_GRAPHS=2             # 存图，查算子名/属性/形状
export MS_DEV_SAVE_GRAPHS_PATH=./ir
```

> **2.11 变化**：`set_context(save_graphs=2, save_graphs_path="./ir")` 仍可用，但文档建议改用上面两个环境变量。

### 5.3 错误信息对照

| 错误片段 | 根因 | 处理 |
|---|---|---|
| `fatal error: register/tilingdata_base.h: No such file or directory` → `opbuild run failed!` | 编译工程找不到 CANN 头文件 | 确认 `--ascend_cann_package_path` / `ASCEND_HOME_PATH` 指向正确 CANN，且与 MindSpore 配套 |
| `AppendIrDefs ... ir_def.inputs[0] is [z, 0], ir_inputs_in_node[0] is [output, 0]` → `recover ir outputs failed` | `reg_info` 的 output 名（`output`）与原型（`z`）不一致 | 把 `reg_info` 的 input/output 名改成与原型逐字一致 |
| `EZ3003 ... No supported Ops kernel and engine are found for [aclnnAddCustom]` | 算子未安装/不在 `ASCEND_CUSTOM_OPP_PATH`，或 SoC 不匹配 | 安装 `.run` 包、设置环境变量、核对 `AddConfig` SoC |
| 算子执行结果尾部错误 | tiling 未处理尾块 / 非对齐 | 用能被整除的 shape 验证，再补尾块逻辑（`DataCopyPad`） |
| 图模式下偶发 IR/编译错误 | 编译优化与自定义算子冲突 | `jit_config={"jit_level": "O0"}`（2.11 无 `O2`） |
| 精度偏差大 | fp16 累加、tile 边界、padding | 改 fp32 累加、小 shape 对齐排查 |

### 5.4 最小复现原则

定位问题时始终收敛到：

- 一个算子、一组固定 shape/dtype、一个最小网络；
- 固定 `jit_level`、固定 SoC、打印 `ASCEND_CUSTOM_OPP_PATH`；
- 保留完整编译命令与 MindSpore/CANN 版本号。

这样问题才能被稳定复现，也便于向社区提单。

## 6. 性能注意事项

1. **搬运次数**：`DataCopy` 次数直接决定性能，尽量一次搬运足够大的 tile（受 UB 容量限制）。
2. **double buffer**：`BUFFER_NUM = 2` 让搬运与计算并行，是最常见的起步优化。
3. **核数利用**：`SetBlockDim` 与问题规模匹配，避免大部分核空转。
4. **对齐**：昇腾侧搬运有对齐要求，非对齐场景使用 `DataCopyPad` 或先 pad。
5. **对比基线**：先在 MindSpore 侧用内置算子组合实现并测耗时，再判断自定义算子是否真的更快（见 [performance-tuning](../../performance-tuning/SKILL.md)）。
