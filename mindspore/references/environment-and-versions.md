# 环境、版本与校验

## 1. 安装路径选择

| 场景 | 推荐安装方式 | 备注 |
|---|---|---|
| CPU / GPU | `pip install mindspore==<2.x.y>` | GPU 需与本机 CUDA/cuDNN 配套 |
| Ascend（昇腾） | 先安装配套 CANN，再安装官网提供的 `mindspore-<2.x.y>-cp3x-cp3x-linux_<arch>.whl` | 昇腾包不在公共 PyPI 上，需按官网"安装"页选择版本 |
| 端侧推理 | 另行安装 MindSpore Lite（`mindspore_lite`） | 与训练框架版本解耦 |

安装前必须确认三件事：**Python 版本、CANN 版本、芯片型号**。官方的版本配套表随版本更新，务必以 https://www.mindspore.cn/install 的表格为准。

> ⚠️ 待核实：MindSpore 2.x 各小版本与 CANN 的具体配套区间（例如 2.4.1 对应 CANN 8.0/8.1 的哪一段）请以安装页表格核对，本技能不写死版本号，避免过期。

## 2. 冒烟验证

```python
import mindspore as ms

print(ms.__version__)
print(ms.get_context("device_target"))

# 官方冒烟接口：跑一个最小用例并返回设备信息
ms.run_check()          # 输出类似 MindSpore version: 2.x.x / result: SUCCESS
```

昇腾额外确认：

```bash
echo $ASCEND_HOME_PATH          # 应指向 CANN 安装目录
python -c "import mindspore as ms; print(ms.context.get_context('device_target'))"
```

## 3. 常用环境变量

| 变量 | 作用 | 使用场景 |
|---|---|---|
| `ASCEND_HOME_PATH` / `source set_env.sh` | 让进程找到 CANN 运行时库（如 `libhccl.so`） | 昇腾上任何运行前 |
| `ASCEND_CUSTOM_OPP_PATH` | 指定自定义算子包（vendor）路径 | Ascend C 算子部署后调用 |
| `MS_DEV_CUSTOM_OPP_PATH` | 指定 `tbe` / `aicpu` 类型自定义算子信息目录（GE 后端） | 旧式 TBE/AICPU 自定义算子 |
| `ASCEND_GLOBAL_LOG_LEVEL` | CANN 日志级别（0=DEBUG … 3=ERROR） | 定位底层算子/通信报错 |
| `ASCEND_SLOG_PRINT_TO_STDOUT` | 置 `1` 时 CANN 日志打到标准输出 | 容器内看不到 plog 时 |
| `GLOG_v` | MindSpore 自身日志级别（0~4） | 定位框架层报错 |
| `DEVICE_ID` | 进程绑定的设备号 | 多进程/多卡手动拉起（`msrun`/`mpirun` 场景下由启动器注入） |
| `MS_ASCEND_CHECK_OVERFLOW_MODE` | 溢出检测模式（如 `INFNAN_MODE`） | 混合精度出现 NaN/Inf 时 |

> ⚠️ 待核实：`MS_ASCEND_CHECK_OVERFLOW_MODE` 的取值集合与生效版本；`RANK_ID`/`RANK_SIZE`/`RANK_TABLE_FILE` 在新版 `msrun` 启动方式下是否仍需手动设置。

## 4. 运行上下文基线

```python
import mindspore as ms

ms.set_context(
    mode=ms.GRAPH_MODE,          # 训练默认图模式；调试可切 ms.PYNATIVE_MODE
    device_target="Ascend",      # "Ascend" / "GPU" / "CPU"
    device_id=0,
)
```

- 默认 `mode` 为 `PYNATIVE_MODE`，但官方教程与性能基线通常以 `GRAPH_MODE` 为准；两者行为差异见 [graph-mode-constraints.md](./graph-mode-constraints.md)。
- 一旦网络初始化，不要切换 `mode`，部分算子在两种模式下实现不同。
- 图编译相关参数（`jit_config`、`memory_optimize_level`、`ascend_config`）必须在建网/初始化之前设置。

## 5. 常见安装与环境报错

| 现象 | 常见原因 | 处理 |
|---|---|---|
| `ImportError: libhccl.so: cannot open shared object file` | 未 source CANN 的 `set_env.sh`，或 CANN 与 MindSpore 不配套 | `source $ASCEND_HOME_PATH/set_env.sh` 后重试；核对配套表 |
| `ImportError: libascendcl.so...` | 同上，CANN 运行时未加载 | 同上 |
| 运行即报驱动/固件版本不匹配 | 驱动或固件低于 CANN 要求 | 升级驱动/固件，不要靠改代码绕过 |
| `pip install mindspore` 装到了旧版本 | 环境中已有多版本 MindSpore | `pip show mindspore` 确认，必要时在干净虚拟环境安装 |
| 多卡启动只有 1 卡生效 | 未通过 `msrun`/`mpirun` 拉起，`get_group_size()` 返回 1 | 改用启动器，并检查 `device_num` 设置 |

## 6. 一个最小可用的自检脚本

```python
import numpy as np
import mindspore as ms
from mindspore import nn, ops

ms.set_context(mode=ms.GRAPH_MODE, device_target="Ascend", device_id=0)


class TinyNet(nn.Cell):
    def __init__(self):
        super().__init__()
        self.dense = nn.Dense(8, 2)

    def construct(self, x):
        return self.dense(x)


net = TinyNet()
x = ms.Tensor(np.random.randn(4, 8).astype(np.float32))
print(net(x).shape)      # 期望 (4, 2)

# 反向是否可用
grad_fn = ms.value_and_grad(lambda inp: net(inp).sum(), None, net.trainable_params())
grads = grad_fn(x)
print([g.shape for g in grads])
```

该脚本同时验证：设备可用、图模式编译、前向形状、自动微分链路。
