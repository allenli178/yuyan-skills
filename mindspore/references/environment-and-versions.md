# 环境、版本与校验（MindSpore 2.11.0）

## 1. 安装路径选择

| 场景 | 推荐安装方式 | 备注 |
|---|---|---|
| CPU / GPU | `pip install mindspore==2.11.0` | GPU 需与本机 CUDA/cuDNN 配套 |
| Ascend（昇腾） | 先安装配套 CANN（**9.0.x / 9.1.x / 9.2.x**），再按官网命令安装 2.11.0 | 官方安装源为 `repo.mindspore.cn`，不再依赖公共 PyPI 默认源 |
| 端侧推理 | 另行安装 MindSpore Lite（`mindspore_lite`） | 与训练框架版本解耦 |

2.11.0 官方安装命令（Ascend / CPU / GPU 通用，按需替换 `mindspore` 包名）：

```bash
pip install mindspore==2.11.0 -i https://repo.mindspore.cn/pypi/simple \
    --trusted-host repo.mindspore.cn \
    --extra-index-url https://repo.huaweicloud.com/repository/pypi/simple
```

安装前必须确认三件事：**Python 版本（3.10-3.12）、CANN 版本（9.0.x/9.1.x/9.2.x）、芯片型号**。

> **2.11 结论**：依赖基线为 Python 3.10-3.12、GCC 9.5.0-11.3.0（优选 9.5.0），Python 3.9 已不支持。差异全量见 [主 SKILL §2.1 版本差异总表](../SKILL.md#ver-diff)。

## 2. 冒烟验证

```python
import mindspore as ms

print(ms.__version__)                 # 期望 2.11.0
ms.set_device("Ascend", 0)            # 2.11 推荐的设备设置接口
print(ms.get_context("device_target"))

# 官方冒烟接口：跑一个最小用例并返回设备信息
ms.run_check()                        # 输出 MindSpore version: 2.11.0 / result: SUCCESS
```

一行版（与安装页一致）：

```bash
python -c "import mindspore;mindspore.set_device('Ascend');mindspore.run_check()"
```

昇腾额外确认：

```bash
echo $ASCEND_HOME_PATH                          # 应指向 CANN 安装目录
source /usr/local/Ascend/cann/set_env.sh        # CANN 9.x 的环境脚本路径
python -c "import mindspore as ms; print(ms.get_context('device_target'))"
```

> **2.11 结论**：CANN 9.x 的环境变量脚本在 `${LOCAL_ASCEND}/cann/set_env.sh`（旧路径 `${LOCAL_ASCEND}/set_env.sh` 会报找不到 `libhccl.so`）。差异全量见 [主 SKILL §2.1 版本差异总表](../SKILL.md#ver-diff)。

## 3. 常用环境变量

2.11 把不少 `set_context` 参数改由环境变量控制，下表是排查时最常用的一组。

| 变量 | 作用 | 使用场景 |
|---|---|---|
| `ASCEND_HOME_PATH` / `source set_env.sh` | 让进程找到 CANN 运行时库（如 `libhccl.so`） | 昇腾上任何运行前 |
| `ASCEND_CUSTOM_OPP_PATH` | 指定自定义算子包（vendor）路径 | Ascend C 算子部署后调用 |
| `MS_DEV_CUSTOM_OPP_PATH` | 指定 `tbe` / `aicpu` 类型自定义算子信息目录（GE 后端） | 旧式 TBE/AICPU 自定义算子 |
| `ASCEND_GLOBAL_LOG_LEVEL` | CANN 日志级别（0=DEBUG … 3=ERROR） | 定位底层算子/通信报错 |
| `ASCEND_SLOG_PRINT_TO_STDOUT` | 置 `1` 时 CANN 日志打到标准输出 | 容器内看不到 plog 时 |
| `GLOG_v` | MindSpore 自身日志级别（0~4） | 定位框架层报错 |
| `DEVICE_ID` | 进程绑定的设备号 | 多进程/多卡手动拉起（`msrun` 场景下由启动器注入） |
| `MS_DEV_SAVE_GRAPHS` / `MS_DEV_SAVE_GRAPHS_PATH` | 保存中间编译图及路径（替代 `set_context(save_graphs=...)`） | 查算子、查 IR |
| `MS_COMPILER_CACHE_ENABLE` / `MS_COMPILER_CACHE_PATH` | 图编译缓存开关与路径 | 缩短启动编译时间 |
| `MS_DEV_GRAPH_KERNEL_FLAGS` | 图算融合融合策略，如 `--opt_level=2` | 调优或关闭可疑融合 |
| `MS_ALLOC_CONF` | 内存分配配置，如 `enable_vmm:true,memory_tracker:true` | 内存分析、OOM 排查 |
| `MS_ENABLE_THM` | 框架/通信相关开关，如 `"{HCCL_WATCHDOG:1}"`（替代 `ascend_config.hccl_watchdog`） | 集合通信卡死定位 |
| `MS_PROFILER_OPTIONS` | 环境变量方式开启 Profiler，如 `'{"start": true, "output_path": "/xxx"}'` | 不想改脚本时采集性能数据 |

> ⚠️ 待核实：`MS_ASCEND_CHECK_OVERFLOW_MODE` 的取值集合与是否仍生效——2.11 的环境变量清单未收录该变量，溢出检测可改用 `nn.TrainOneStepWithLossScaleCell` 返回的 overflow 标志，或 `MS_ALLOC_CONF` 中与溢出检测相关的配置项（key 与取值需按 env_var_list 核对）。`RANK_ID`/`RANK_SIZE` 在 `msrun` 启动下仍会由启动器导出，无需手动设置。

## 4. 运行上下文基线

```python
import mindspore as ms

ms.set_device("Ascend", 0)          # = device_target + device_id（2.11 推荐）
ms.set_context(mode=ms.GRAPH_MODE)  # 执行模式仍用 set_context；其余参数的新旧入口见本节下方对照表
```

> **2.11 结论**：`set_context(device_target=..., device_id=...)` 已弃用，改用 `ms.set_device(device_target, device_id=None)`，并建议在 `ms.communication.init()` 之前调用。差异全量见 [主 SKILL §2.1 版本差异总表](../SKILL.md#ver-diff)。

其余常用配置的新旧入口对照：

| 需求 | 2.11 推荐写法 | 旧写法（可用但弃用） |
|---|---|---|
| 设备与卡号 | `ms.set_device("Ascend", 0)` | `set_context(device_target=..., device_id=...)` |
| 内存池/内存优化 | `ms.runtime.set_memory(init_size="2GB", max_size="30GB", optimize_level="O1")` | `set_context(memory_optimize_level=..., max_device_memory=...)` |
| 同步执行（调试） | `ms.runtime.launch_blocking()` | `set_context(pynative_synchronize=True)` |
| 确定性计算 | `ms.set_deterministic("ON")` | `set_context(deterministic="ON")` |
| 递归深度 | `ms.set_recursion_limit(2000)` | `set_context(max_call_depth=2000)` |
| 编译缓存 | 环境变量 `MS_COMPILER_CACHE_ENABLE=1`、`MS_COMPILER_CACHE_PATH=./cache` | `set_context(enable_compile_cache=True, compile_cache_path=...)` |
| 存图 | 环境变量 `MS_DEV_SAVE_GRAPHS=2`、`MS_DEV_SAVE_GRAPHS_PATH=./ir` | `set_context(save_graphs=2, save_graphs_path=...)` |
| 昇腾精度模式 | `ms.device_context.ascend.op_precision.precision_mode("allow_mix_precision")` | `set_context(ascend_config={"precision_mode": ...})` |

- 默认 `mode` 为 `PYNATIVE_MODE`，但官方教程与性能基线通常以 `GRAPH_MODE` 为准；两者行为差异见 [graph-mode-constraints.md](./graph-mode-constraints.md)。
- 2.11 的快速入门与数据并行教程都**不再显式设置 `device_target`**：不设置时框架按所装 MindSpore 包对应的后端选择（Ascend 包默认 Ascend）。多卡或需要指定卡号时仍建议显式 `ms.set_device()`。
- 一旦网络初始化，不要切换 `mode`，部分算子在两种模式下实现不同。
- 图编译相关参数（`jit_level`、`exc_mode`、内存参数、精度模式）必须在建网/初始化之前设置（编译等级也可在函数级用 `ms.jit(jit_level=...)` 指定）。

## 5. 常见安装与环境报错

| 现象 | 常见原因 | 处理 |
|---|---|---|
| `ImportError: libhccl.so: cannot open shared object file` | 未 source CANN 的 `set_env.sh`，或 CANN 与 MindSpore 不配套 | `source $ASCEND_HOME_PATH/cann/set_env.sh` 后重试；核对配套表 |
| `ImportError: libascendcl.so...` | 同上，CANN 运行时未加载 | 同上 |
| 运行即报驱动/固件版本不匹配 | 驱动或固件低于 CANN 要求 | 升级驱动/固件，不要靠改代码绕过 |
| `pip install mindspore` 装到了旧版本 | 环境中已有多版本 MindSpore，或用了默认 PyPI 源 | `pip show mindspore` 确认；按第 1 节命令指定版本与索引源 |
| `set_context` 大量 deprecation 告警 | 2.11 起该接口整体弃用 | 按第 4 节对照表换成 `set_device`/`runtime.*`/`device_context.*` |
| 多卡启动只有 1 卡生效 | 未通过 `msrun`/`mpirun` 拉起，`get_group_size()` 返回 1 | 改用启动器，并检查 `device_num` 设置 |

## 6. 一个最小可用的自检脚本

```python
import numpy as np
import mindspore as ms
from mindspore import nn, ops

ms.set_device("Ascend", 0)
ms.set_context(mode=ms.GRAPH_MODE)   # 仅 mode 走 set_context，其余见第 4 节对照表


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
