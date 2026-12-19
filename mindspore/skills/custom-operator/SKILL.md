---
name: mindspore-custom-operator
description: MindSpore 2.11.0 自定义算子开发子技能。覆盖 Ascend C 算子实现（op_host/op_kernel）、算子原型 JSON、msopgen 与 custom_compiler 编译部署、ops.Custom（aot/pyfunc）与 CustomOpBuilder 调用、报错调试。当内置算子不满足需求、需要写昇腾 kernel、扩展 ops、或排查自定义算子编译/运行错误时使用。
version: 1.2.0
author: YuYan
license: MIT (完整条款见仓库根 LICENSE.md)
---

# 自定义算子开发（Ascend C / ops.Custom）

> 所属总技能：[mindspore](../../SKILL.md)。前置知识：模型开发见 [model-development](../model-development/SKILL.md)，图模式约束见 [graph-mode-constraints.md](../../references/graph-mode-constraints.md)。

## 1. 目标

在 MindSpore 2.11.0 中补齐内置算子无法表达的计算：完成从**算子原型定义 → kernel 实现 → 编译部署 → 框架内调用 → 正确性与性能验证**的闭环。

## 2. 先做决策：是否真的需要自定义算子

按顺序排查，命中即停：

1. **内置算子组合**：`ops.*` 能否用 2~3 个算子组合等价实现？先跑通、量出耗时，再决定是否下沉。
2. **`func_type="pyfunc"`**（仅 CPU）：用 Python 函数快速验证语义与梯度，作为参照实现。
3. **CANN 内置算子接入**：CANN 已提供 aclnn/aclop 算子时，直接用 `ops.Custom(func="aclnnXxx", func_type="aot")` 接入，不必自己写 kernel（接 CANN 内置算子需要 `reg_info`）。
4. **Ascend C `func_type="aot"`**（昇腾）：追求极致性能、需要手工 tiling/流水时使用；动态图场景优先用 `ops.CustomOpBuilder`。

> **2.11 结论**：`func_type` 只支持 `aot` 与 `pyfunc`，旧的 `hybrid`/`akg`/`tbe`/`aicpu`/`julia` 已不在支持列表。差异全量见 [主 SKILL §2.1 版本差异总表](../../SKILL.md#ver-diff)。
> ⚠️ 待核实：这些取值在 2.11 运行时是否仍被兼容（API 页写明 `func_type` 不在取值内会抛 `ValueError`），旧工程迁移前请在目标版本实测。

> 自定义算子是实验性能力：`ops.Custom` 官方标注为实验性 API，行为可能随版本调整。生产使用前锁定版本并做回归。

## 3. `func_type` 平台支持矩阵（2.11.0）

| `func_type` | Ascend | GPU | CPU | 说明 |
|---|---|---|---|---|
| `aot` | ✅ | ✅ | ✅ | 预编译实现：昇腾对应 Ascend C 算子包，GPU/CPU 对应 `.so` 动态库；默认值已改为 `pyfunc` |
| `pyfunc` | ❌ | ❌ | ✅ | Python 函数，仅调试/参照 |
| `hybrid` / `akg` / `tbe` / `aicpu` / `julia` | — | — | — | 2.4 及更早可用，2.11 API 页已移除（见上节待核实项） |

> **2.11 结论**：`aot` 的平台列表为 `["GPU", "CPU", "Ascend"]`，`func_type` 默认值由 `hybrid` 改为 `pyfunc`，**必须显式写 `func_type`**。差异全量见 [主 SKILL §2.1 版本差异总表](../../SKILL.md#ver-diff)。

## 4. Ascend C 算子开发工作流

### 步骤 1：确定算子规格

先写清楚规格，再动代码：

- 算子名（全局唯一，如 `AddCustom`）。
- 输入/输出：名称、数量、dtype 列表、format（通常 `ND`）、是否 optional。
- shape 推导规则（逐元素 → 与输入同 shape；reduce → 指定轴后的 shape）。
- 目标 SoC 型号（决定 `-c ai_core-<soc>` 取值）。
- 性能目标（与内置算子/组合实现对比的基线）。

### 步骤 2：编写算子原型 JSON

```json
[
  {
    "op": "AddCustom",
    "input_desc": [
      {"name": "x", "param_type": "required", "format": ["ND"], "type": ["fp16", "float"]},
      {"name": "y", "param_type": "required", "format": ["ND"], "type": ["fp16", "float"]}
    ],
    "output_desc": [
      {"name": "z", "param_type": "required", "format": ["ND"], "type": ["fp16", "float"]}
    ]
  }
]
```

### 步骤 3：生成工程

```bash
msopgen gen -i add_custom.json -f ms -c ai_core-<soc_version> -lan cpp -out ./AddCustom
```

> ⚠️ 待核实：`-f` 的 framework 取值（MindSpore 应为 `ms`）与 `-c` 的 SoC 写法在不同 CANN 版本中的差异；必要时直接以官方 `AddCustom` 样例工程为模板。

生成后的目录结构与各文件职责见 [ascendc-workflow.md](./references/ascendc-workflow.md)。

### 步骤 4：实现 host 与 kernel

- `op_host/*.cpp`：算子原型注册（输入输出、dtype/format 组合）、`InferShape`、`TilingFunc`。
- `op_kernel/*.cpp`：`extern "C" __global__ __aicore__` 入口、`GET_TILING_DATA`、TPipe/TQue、GlobalTensor/LocalTensor 搬运与计算。

### 步骤 5：编译与部署

```bash
# 方式一：算子工程自带脚本
cd AddCustom && ./build.sh
bash build_out/custom_opp_*.run          # 安装算子包

# 方式二：MindSpore 2.3+ 提供的 custom_compiler
cp -r {MINDSPORE_INSTALL}/mindspore/lib/plugin/ascend/custom_compiler ./
cd custom_compiler
python setup.py --op_host_path=<host目录> --op_kernel_path=<kernel目录> \
                --vendor_name=myops --ascend_cann_package_path=/usr/local/Ascend/latest
```

部署后二选一让框架找到算子：安装 `.run` 包，或把 vendor 路径写入 `ASCEND_CUSTOM_OPP_PATH`。

### 步骤 6：在 MindSpore 中调用

```python
import numpy as np
import mindspore as ms
from mindspore import nn, ops
import mindspore.common.dtype as mstype


class AddCustomNet(nn.Cell):
    def __init__(self, func):
        super().__init__()
        # 2.11：Ascend C 算子无需 reg_info；out_shape/out_dtype 为 infer 函数或常量
        self.custom_add = ops.Custom(func=func,
                                     out_shape=lambda x, _: x,
                                     out_dtype=lambda x, _: x,
                                     func_type="aot")

    @ms.jit(jit_level="O0", backend="ms_backend")
    def construct(self, x, y):
        return self.custom_add(x, y)


ms.set_device("Ascend", 0)
# 执行模式仍用 set_context；其余参数的新旧入口见 references/environment-and-versions.md 第 4 节
ms.set_context(mode=ms.GRAPH_MODE)

# Python 侧 infer shape
net = AddCustomNet("AddCustom")
# 或 C++ 侧 infer shape：func 写成 "<infer.cc路径>:AddCustom"，out_shape/out_dtype 传 None
# net = AddCustomNet("./infer_file/add_custom_infer.cc:AddCustom")

x = np.ones([8, 2048]).astype(np.float16)
y = np.ones([8, 2048]).astype(np.float16)
print(net(ms.Tensor(x), ms.Tensor(y)).shape)
```

- 接入 **CANN 内置算子**（如 `aclnnCast`、`aclnnMul`）时同样用 `func_type="aot"`，此时需要 `CustomRegOp` 生成 `reg_info`；自己用 Ascend C 开发的算子不需要。
- 昇腾侧自定义算子建议 `ms.jit(jit_level="O0")`（官方样例即如此），避免优化阶段与自定义算子的 IR 定义冲突。2.11 中 `jit_level` 只有 `O0`/`O1`，不存在 `jit_level="O2"`。
- **动态图场景**：官方建议改用 `ops.CustomOpBuilder`（见 [ascendc-workflow.md](./references/ascendc-workflow.md) 第 8 节），且当前动态图只支持输入输出均为 Tensor 类型，静态图 `O0/O1` 无此限制。

### 步骤 7：验证

1. **正确性**：与 NumPy 参照实现或内置算子组合逐元素对比（`np.allclose`，fp16 放宽容差）。
2. **反向**：若参与训练，需提供 `bprop` 或确认框架可自动求导；否则只用于推理。
3. **性能**：同 shape、同 dtype 下对比基线实现（见 [performance-tuning](../performance-tuning/SKILL.md) 的 Profiler 用法）。
4. **多规格**：覆盖 JSON 中声明的每种 dtype/format 组合，至少各测一次。

## 5. 三条硬约束（最高频错误来源）

以下三条**仅在传入 `reg_info` 时成立**（即 `ops.Custom` 接入 CANN 内置算子，或 2.4 时代用 `reg_info` 注册自研算子的写法）；纯 Ascend C 算子包由算子信息库自描述，不需要 `reg_info`。

1. **名称一致**：`CustomRegOp("<OpName>")`、`ops.Custom(func="<OpName>")`、kernel 入口函数名、算子原型中的 `op` 必须完全一致。
2. **输入输出名称一致**：`reg_info` 里的 `input/output` 名必须与 `op_host` 原型定义中的名字逐字相同（例如原型写 `z`，`reg_info` 就不能写 `output`）。
3. **规格一致**：`reg_info.dtype_format(...)` 声明的 dtype/format 组合必须是 kernel 实际支持的子集，顺序要与输入输出顺序对应。

## 6. 常见错误速查

| 报错/现象 | 根因 | 处理 |
|---|---|---|
| `fatal error: register/tilingdata_base.h: No such file` | 编译时未找到 CANN 头文件 | 检查 `--ascend_cann_package_path`/`ASCEND_HOME_PATH` 与 CANN 安装 |
| `AppendIrDefs ... inputs may have changed` / `infer ir outputs failed` | `reg_info` 与算子原型的输入输出名或规格不一致 | 逐字对齐名称与 dtype/format |
| `EZ3003: No supported Ops kernel and engine are found for [aclnnXXX]` | 算子包未安装/未加到 `ASCEND_CUSTOM_OPP_PATH`，或 SoC 不匹配 | 安装 `.run` 包或设置环境变量，确认编译目标 SoC |
| 调用时 shape 推导失败 | `out_shape` 函数签名或返回值不对 | 逐元素算子用 `lambda x, _: x`；多输出返回 tuple |
| 图模式下随机报 IR 错误 | 编译优化等级过高或算子被下沉 | 用 `ms.jit(jit_level="O0")` 重试（`jit_level` 无 `"O2"`） |
| 精度与参照实现差很多 | kernel 中 tile 边界/尾块处理错误、fp16 累加 | 先用小 shape 对齐，再放大；必要时用 fp32 累加 |

更多编译/运行期日志定位方法见 [ops-custom-and-debug.md](./references/ops-custom-and-debug.md)。

## 7. 输出模板

```markdown
## 结论
[是否需要自定义算子；选择哪条实现路径及理由]

## 规格
- 算子名：AddCustom
- 输入/输出：x(fp16,float[ND]) / y / z
- 目标 SoC：<soc_version>；MindSpore：<版本>；CANN：<版本>

## 实现
[op_host 关键代码、op_kernel 关键代码、ops.Custom 调用代码]

## 编译与部署
[msopgen/custom_compiler 命令、安装命令、环境变量]

## 验证
1. 正确性：np.allclose 结果
2. 性能：baseline vs custom 的耗时对比
3. 覆盖规格：已测 dtype 列表

## 待核实
- [⚠️ 待核实 条目]
```

## 8. 自检

- [ ] 算子名、输入输出名、dtype/format 在三处（JSON / host 原型 / reg_info）完全一致。
- [ ] 明确 `jit_level` 与目标 SoC，且与编译时一致。
- [ ] 提供 NumPy 参照实现并完成对比。
- [ ] 说明是否参与训练（是否需要 `bprop`）。
- [ ] 给出部署步骤，接收方能在干净环境复现。
- [ ] 无法确认的 API/参数已标 `⚠️ 待核实`。

## 9. 参考文件

- [ascendc-workflow.md](./references/ascendc-workflow.md)：工程目录、op_host/op_kernel 代码骨架、编译部署命令、CustomOpBuilder 动态图方案、版本要求。
- [ops-custom-and-debug.md](./references/ops-custom-and-debug.md)：`ops.Custom` 2.11 参数详解、pyfunc/aot 示例、注册信息、日志与调试手段。
