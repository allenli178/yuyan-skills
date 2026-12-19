# Ascend C 算子工程：结构、代码与编译部署（MindSpore 2.11.0）

> **2.11 结论**：Ascend C 算子用 `ops.Custom(func="算子名", func_type="aot")` 接入，**无需 `reg_info`**；动态图推荐 `ops.CustomOpBuilder`（见第 8 节）且仅支持 Tensor 输入输出。教程与用例目录等差异见 [主 SKILL §2.1 版本差异总表](../../../SKILL.md#ver-diff)（本次核对：教程 `tutorials/zh-CN/r2.11.0/custom_program/operation/op_custom_ascendc.html`，用例 `atomgit.com/mindspore/mindspore/tree/v2.11.0/tests/st/custom/ops_custom/ascendc`）。

## 1. 工程目录

用 `msopgen` 生成（或直接复制官方 `AddCustom` 样例）后的典型结构：

```text
AddCustom/
├── build.sh                    # 编译入口
├── CMakeLists.txt
├── cmake/                      # 编译规则
├── op_host/
│   ├── add_custom.cpp          # 原型注册 + InferShape + Tiling
│   └── add_custom_tiling.h     # TilingData 结构定义
├── op_kernel/
│   └── add_custom.cpp          # Ascend C kernel 实现
└── scripts/                    # 打包脚本
```

编译产物在 `build_out/`，包含 `custom_opp_<os>_<arch>.run` 安装包。

## 2. TilingData 定义（op_host/add_custom_tiling.h）

```cpp
#ifndef ADD_CUSTOM_TILING_H
#define ADD_CUSTOM_TILING_H

#include "register/tilingdata_base.h"

namespace optiling {
BEGIN_TILING_DATA_DEF(AddCustomTilingData)
TILING_DATA_FIELD_DEF(uint32_t, totalLength);
TILING_DATA_FIELD_DEF(uint32_t, tileNum);
END_TILING_DATA_DEF;

REGISTER_TILING_DATA_CLASS(AddCustom, AddCustomTilingData)
}  // namespace optiling

#endif  // ADD_CUSTOM_TILING_H
```

- 字段类型用固定宽度整型，避免 host/device 结构体对齐差异。
- `REGISTER_TILING_DATA_CLASS` 的第一个参数是算子名，必须与原型一致。

## 3. Host 侧（op_host/add_custom.cpp）

三部分：`TilingFunc`、`InferShape`、`OpDef` 注册。

```cpp
#include "add_custom_tiling.h"
#include "register/op_def_registry.h"

namespace optiling {
static ge::graphStatus TilingFunc(gert::TilingContext* context)
{
    AddCustomTilingData tiling;
    uint32_t totalLength = context->GetInputShape(0)->GetOriginShape().GetShapeSize();
    context->SetBlockDim(8);                       // 使用 8 个 AI Core
    tiling.set_totalLength(totalLength);
    tiling.set_tileNum(8);
    tiling.SaveToBuffer(context->GetRawTilingData()->GetData(),
                        context->GetRawTilingData()->GetCapacity());
    context->GetRawTilingData()->SetDataSize(tiling.GetDataSize());

    size_t* currentWorkspace = context->GetWorkspaceSizes(1);
    currentWorkspace[0] = 0;                       // 不需要 workspace
    return ge::GRAPH_SUCCESS;
}
}  // namespace optiling

namespace ge {
static ge::graphStatus InferShape(gert::InferShapeContext* context)
{
    const gert::Shape* x_shape = context->GetInputShape(0);
    gert::Shape* z_shape = context->GetOutputShape(0);
    *z_shape = *x_shape;                           // 逐元素算子：输出同输入
    return GRAPH_SUCCESS;
}
}  // namespace ge

namespace ops {
class AddCustom : public OpDef {
public:
    explicit AddCustom(const char* name) : OpDef(name)
    {
        this->Input("x")
            .ParamType(REQUIRED)
            .DataType({ge::DT_FLOAT16, ge::DT_FLOAT})
            .Format({ge::FORMAT_ND, ge::FORMAT_ND})
            .UnknownShapeFormat({ge::FORMAT_ND, ge::FORMAT_ND});
        this->Input("y")
            .ParamType(REQUIRED)
            .DataType({ge::DT_FLOAT16, ge::DT_FLOAT})
            .Format({ge::FORMAT_ND, ge::FORMAT_ND})
            .UnknownShapeFormat({ge::FORMAT_ND, ge::FORMAT_ND});
        this->Output("z")
            .ParamType(REQUIRED)
            .DataType({ge::DT_FLOAT16, ge::DT_FLOAT})
            .Format({ge::FORMAT_ND, ge::FORMAT_ND})
            .UnknownShapeFormat({ge::FORMAT_ND, ge::FORMAT_ND});

        this->SetInferShape(ge::InferShape);
        this->AICore().SetTiling(optiling::TilingFunc);
        this->AICore().AddConfig("ascend910b");    // 按目标 SoC 修改
    }
};

OP_ADD(AddCustom);
}  // namespace ops
```

要点：

- `Input/Output` 的名字（`x`/`y`/`z`）就是框架侧 `reg_info` 必须对齐的名字。
- `DataType` 列表的**顺序**要与 `reg_info.dtype_format(...)` 的组合顺序一致。
- `AddConfig` 的 SoC 串必须与编译目标一致，否则运行期找不到算子。

## 4. Kernel 侧（op_kernel/add_custom.cpp）

结构性骨架（以官方 `AddCustom` 样例为准）：

```cpp
#include "kernel_operator.h"

using namespace AscendC;

constexpr int32_t BUFFER_NUM = 2;

class KernelAdd {
public:
    __aicore__ inline KernelAdd() {}

    __aicore__ inline void Init(GM_ADDR x, GM_ADDR y, GM_ADDR z,
                                uint32_t totalLength, uint32_t tileNum)
    {
        this->blockLength = totalLength / AscendC::GetBlockNum();
        this->tileNum = tileNum;
        this->tileLength = this->blockLength / tileNum / BUFFER_NUM;

        xGm.SetGlobalBuffer((__gm__ half*)x + this->blockLength * AscendC::GetBlockIdx(),
                            this->blockLength);
        yGm.SetGlobalBuffer((__gm__ half*)y + this->blockLength * AscendC::GetBlockIdx(),
                            this->blockLength);
        zGm.SetGlobalBuffer((__gm__ half*)z + this->blockLength * AscendC::GetBlockIdx(),
                            this->blockLength);

        pipe.InitBuffer(inQueueX, BUFFER_NUM, this->tileLength * sizeof(half));
        pipe.InitBuffer(inQueueY, BUFFER_NUM, this->tileLength * sizeof(half));
        pipe.InitBuffer(outQueueZ, BUFFER_NUM, this->tileLength * sizeof(half));
    }

    __aicore__ inline void Process()
    {
        int32_t loopCount = this->tileNum * BUFFER_NUM;
        for (int32_t i = 0; i < loopCount; i++) {
            CopyIn(i);
            Compute(i);
            CopyOut(i);
        }
    }

private:
    __aicore__ inline void CopyIn(int32_t progress)
    {
        LocalTensor<half> xLocal = inQueueX.AllocTensor<half>();
        LocalTensor<half> yLocal = inQueueY.AllocTensor<half>();
        DataCopy(xLocal, xGm[progress * this->tileLength], this->tileLength);
        DataCopy(yLocal, yGm[progress * this->tileLength], this->tileLength);
        inQueueX.EnQue(xLocal);
        inQueueY.EnQue(yLocal);
    }

    __aicore__ inline void Compute(int32_t progress)
    {
        LocalTensor<half> xLocal = inQueueX.DeQue<half>();
        LocalTensor<half> yLocal = inQueueY.DeQue<half>();
        LocalTensor<half> zLocal = outQueueZ.AllocTensor<half>();
        Add(zLocal, xLocal, yLocal, this->tileLength);
        outQueueZ.EnQue<half>(zLocal);
        inQueueX.FreeTensor(xLocal);
        inQueueY.FreeTensor(yLocal);
    }

    __aicore__ inline void CopyOut(int32_t progress)
    {
        LocalTensor<half> zLocal = outQueueZ.DeQue<half>();
        DataCopy(zGm[progress * this->tileLength], zLocal, this->tileLength);
        outQueueZ.FreeTensor(zLocal);
    }

private:
    TPipe pipe;
    TQue<QuePosition::VECIN, BUFFER_NUM> inQueueX, inQueueY;
    TQue<QuePosition::VECOUT, BUFFER_NUM> outQueueZ;
    GlobalTensor<half> xGm, yGm, zGm;
    uint32_t blockLength;
    uint32_t tileNum;
    uint32_t tileLength;
};

extern "C" __global__ __aicore__ void add_custom(GM_ADDR x, GM_ADDR y, GM_ADDR z,
                                                 GM_ADDR workspace, GM_ADDR tiling)
{
    GET_TILING_DATA(tiling_data, tiling);
    KernelAdd op;
    op.Init(x, y, z, tiling_data.totalLength, tiling_data.tileNum);
    op.Process();
}
```

说明与注意：

- 这是**结构骨架**，用于理解 host/kernel 分工与数据流。真实的尾块处理、非对齐搬运（`DataCopyPad`）、多 dtype 分支需要按官方样例补全。
- kernel 入口函数名（`add_custom`）在多数样例中为算子名的小写下划线形式；框架通过算子包中的二进制查找，**以官方样例的命名方式为准**。
- 单核处理量需整除，`totalLength` 不能被 `blockNum*tileNum*BUFFER_NUM` 整除时要单独处理尾块，否则会出现结果尾部错误。

## 5. 编译

```bash
cd AddCustom
./build.sh
# 产物：build_out/custom_opp_<target_os>_<target_arch>.run
```

编译前确认：

1. `ASCEND_HOME_PATH` 已设置且 CANN 已 `source set_env.sh`；
2. 目标 SoC 与 `AddConfig`、`msopgen -c` 一致；
3. CMake ≥ 3.16。

## 6. 部署（二选一）

**方式 A：安装算子包**

```bash
bash build_out/custom_opp_*.run
```

**方式 B：指定 vendor 路径**

```bash
export ASCEND_CUSTOM_OPP_PATH=<build_out>/.../vendors/<vendor_name>:$ASCEND_CUSTOM_OPP_PATH
```

验证是否生效：

```bash
ls $ASCEND_CUSTOM_OPP_PATH
# 应能看到 op_impl/... 与算子信息库文件
```

## 7. 使用 MindSpore 的 custom_compiler（2.3+）

```bash
cp -r {MINDSPORE_INSTALL_PATH}/mindspore/lib/plugin/ascend/custom_compiler ./
cd custom_compiler

python setup.py \
  --op_host_path=<op_host 目录> \
  --op_kernel_path=<op_kernel 目录> \
  --vendor_name=myops \
  --ascend_cann_package_path=/usr/local/Ascend/latest
```

| 参数 | 含义 | 必选 |
|---|---|---|
| `--op_host_path` / `-o` | host 侧实现目录 | 是 |
| `--op_kernel_path` / `-k` | kernel 侧实现目录 | 是 |
| `--vendor_name` | 自定义算子厂商名，默认 `customize` | 否 |
| `--ascend_cann_package_path` | CANN 安装路径 | 否 |
| `--install_path` | 自定义算子安装路径 | 否 |
| `-i` | 直接安装到 `--install_path`（否则装到 `ASCEND_OPP_PATH`） | 否 |
| `-c` | 清理编译日志与中间产物 | 否 |

前提：MindSpore ≥ 2.3.0、CMake ≥ 3.16、已具备 op_host/op_kernel 源码。

> **2.11 核对**：参数表与 2.11 教程一致（`--op_host_path/-o`、`--op_kernel_path/-k`、`--vendor_name` 默认 `customize`、`--ascend_cann_package_path`、`--install_path`、`-i`、`-c`）。
> ⚠️ 待核实：教程"常见问题"里写的是 `--cann_package_path`，参数表写 `--ascend_cann_package_path`，实际接受哪个以 `python setup.py -h` 为准。

## 8. 动态图替代方案：`ops.CustomOpBuilder`（2.11 推荐）

动态图下用 `ops.Custom` 需要自己写 infer、注册等，官方为此提供了更轻的入口：用 C++ 实现算子并 `pybind11` 绑定，Python 侧用 `CustomOpBuilder` 自动编译加载。

```python
import numpy as np
from mindspore import Tensor
from mindspore.ops import CustomOpBuilder
import mindspore as ms

ms.set_device("CPU")     # 按实际后端设置为 "CPU"/"GPU"/"Ascend"

my_ops = CustomOpBuilder("cpu_add", ["./pyboost_cpu_add.cpp"], backend="CPU").load()
out = my_ops.add3(Tensor(np.array([1, 2], dtype=np.int32)),
                  Tensor(np.array([3, 4], dtype=np.int32)),
                  Tensor(np.array([5, 6], dtype=np.int32)))
print(out)
```

C++ 侧继承 `ms::pynative::PyboostRunner`，重写 `CalcWorkspace()` 与 `LaunchKernel()`，再用 `PYBIND11_MODULE` 导出函数名（与 Python 侧 `my_ops.add3` 对应）。要点：

- `CustomOpBuilder(模块名, [cpp 文件列表], backend=...)` 之后必须调用 `.load()` 才会编译加载。
- 入口函数入参不能使用非常量引用（异步执行按值捕获）。
- 非连续内存张量默认会被转连续；需要保留时在 `Call` 前调用 `SetNeedContiguous(false)`。
- 适用于动态图；静态图仍走第 1~7 节的 Ascend C + `ops.Custom` 路线。

## 9. 最小验证脚本

```python
import numpy as np
import mindspore as ms

ms.set_device("Ascend", 0)
# 执行模式仍用 set_context；其余参数的新旧入口见 environment-and-versions.md 第 4 节
ms.set_context(mode=ms.GRAPH_MODE)

# 自定义算子场景固定用 O0 编译（等价于旧写法 jit_config={"jit_level": "O0"}）
@ms.jit(jit_level="O0")
def run(x, y):
    # net 定义见 SKILL.md 第 4 节
    return net(x, y)

x = np.random.randn(8, 2048).astype(np.float16)
y = np.random.randn(8, 2048).astype(np.float16)
out = run(ms.Tensor(x), ms.Tensor(y)).asnumpy()

ref = (x + y).astype(np.float16)
np.testing.assert_allclose(out, ref, rtol=1e-3, atol=1e-3)
print("add_custom OK")
```

## 10. 版本与依赖一览

| 项 | 要求 |
|---|---|
| MindSpore | 本文基线 2.11.0；Ascend C AOT 接入需 ≥ 2.3.0 |
| CANN | 与 MindSpore 配套（2.11.0 对应 CANN 9.0.x/9.1.x/9.2.x）；需含 `msopgen`、Ascend C 编译工具链 |
| CMake | ≥ 3.16 |
| Python | 3.10-3.12（与 2.11.0 安装要求一致） |
| 硬件 | Ascend 910 系列（具体型号决定 `-c`/`AddConfig` 取值） |

> ⚠️ 待核实：`msopgen` 的 `-f` framework 取值与子命令参数随 CANN 版本变化，以目标环境 `msopgen -h` 与官方文档为准。
