# 图模式约束与 `construct` 写法规范（MindSpore 2.11.0）

MindSpore 有两种执行模式，写法约束不同。绝大多数"在 PyTorch 能跑、在 MindSpore 报错"的迁移问题都出在这里。

## 1. 两种模式对比

| 维度 | `ms.PYNATIVE_MODE` | `ms.GRAPH_MODE` |
|---|---|---|
| 执行方式 | 逐算子解释执行，类似 PyTorch eager | 先编译成计算图再执行 |
| 调试体验 | 可直接 `print`、`asnumpy()`、断点 | 报错信息偏编译期，定位难 |
| 性能 | 有 Python 调度开销 | 可做整图优化，通常更快 |
| 动态 shape | 天然支持 | 受 `jit_level` / `jit(dynamic=...)` 约束 |
| 建议用途 | 开发调试、单步数值对齐 | 训练/推理基线、性能调优 |

`nn.Cell.construct` 与 `@ms.jit` 修饰的函数 **在两种模式下都会被编译成图**，因此下面的约束对两者都成立。

> **2.11 结论**：设备用 `ms.set_device("Ascend", 0)`，执行模式仍用 `ms.set_context(mode=ms.GRAPH_MODE)`。其余差异见 [主 SKILL §2.1 版本差异总表](../SKILL.md#ver-diff)。

## 2. `construct` 内的写法规范

**允许**

- 调用 `nn.Cell` 子模块、`mindspore.ops` 算子、`mindspore.Tensor` 方法。
- 使用 Python 常量、`if`/`for` 等控制流——但**分支条件依赖运行时 Tensor 数值**时最稳妥的写法是显式用算子表达（见第 3 节）。
- 在 `__init__` 中创建 `Parameter`、子 Cell、初始化器。

**禁止或慎用**

| 写法 | 问题 | 替代方案 |
|---|---|---|
| `x.asnumpy()` / `x.numpy()` | 图中无法回传到 NumPy | 把转换放到训练循环外（`construct` 返回值后再转） |
| `print(...)` / `logging` | 图编译期只执行一次或直接报错 | `ops.Print()(x)`，或环境变量 `MS_DEV_SAVE_GRAPHS` 存图排查 |
| `open()`、读写文件、`requests` | 图中不允许宿主侧 IO | 移到 dataset 管道或训练脚本层 |
| `x[0] = 1` 之类原地改写 | 图为函数式数据流，in-place 不安全 | 用 `ops.assign` / 生成新 Tensor |
| 依赖 Tensor 数值的 `if` | 图编译期无法确定分支 | `ops.cond`、`ops.while_loop`，或把判断移到图外 |
| 在 `construct` 中新建随机 `numpy` 数组 | 编译期常量折叠，行为与预期不符 | `ops.randn`、`ops.uniform` 等算子 |
| 在 `construct` 中动态创建 Cell | 图结构在编译期固定 | 在 `__init__` 中提前建好 |

## 3. 动态控制流与语法级别

- **Python 原生控制流**：2.x 对 `if`/`for`/`while` 有 JIT Fallback 支持，能覆盖相当一部分场景，但支持范围受"语法级别"控制。
- **语法级别在 2.11 的表达方式**：

| 需求 | 2.11 推荐写法 | 说明 |
|---|---|---|
| 最大兼容 Python 语法（默认） | `@ms.jit(fullgraph=False)` | 等价于 `jit_syntax_level=LAX` |
| 整函数必须可入图 | `@ms.jit(fullgraph=True)` | 等价于 `jit_syntax_level=STRICT`，有不可捕获语法即报错 |

- 旧写法 `ms.set_context(jit_syntax_level=ms.STRICT)` 仍可用，但已标注"将在后续版本中废弃"；`JitConfig(jit_syntax_level="STRICT"/"LAX")` 也仍可传。
  > ⚠️ 待核实：`if <Tensor 比较结果>` 在各小版本的具体支持边界，需按目标版本查"静态图语法支持"文档并实测。
- **明确写法**：条件依赖运行期数值时，用算子实现分支：

```python
from mindspore import ops

# y = x if cond else -x，cond 为标量 Tensor
y = ops.cond(cond, lambda: x, lambda: -x)
```

- **循环**：固定次数循环可直接用 Python `for`；次数依赖运行期数值时用 `ops.while_loop`。

## 4. 动态 shape 与编译等级

> **2.11 结论**：`jit_level` 只接受 `O0`/`O1`，整图下沉改用 `JitConfig(exc_mode="sink")`。其余差异见 [主 SKILL §2.1 版本差异总表](../SKILL.md#ver-diff)。

```python
import mindspore as ms

ms.set_device("Ascend", 0)
# 执行模式仍用 set_context；其余参数的新旧入口见 environment-and-versions.md 第 4 节
ms.set_context(mode=ms.GRAPH_MODE)


# 常用优化 + 逐算子执行（函数级写法，net 为已定义网络）
@ms.jit(jit_level="O1")
def step(x):
    return net(x)
```

- 整图下沉（2.11 之前的 `O2` 语义）不再由 `jit_level` 表达，官方改为 `JitConfig(exc_mode="sink")`；`ms.jit` 的关键字参数只有 `capture_mode`/`jit_level`/`dynamic`/`fullgraph`/`backend` 与 `disable_format_transform`/`exec_order`/`infer_boost`/`auto_offload` 等 options，**没有** `exc_mode`。

`JitConfig` 的 `exc_mode` 取值：`auto`（框架自选）、`sink`（整图下发，仅昇腾支持）、`no_sink`（逐算子异步下发）。

- 动态 shape 依赖 `O0`/`O1` + `ms.jit(dynamic=1)`（自动检测 shape 变化），下沉模式（`exc_mode="sink"`）要求静态 shape；完整链路（数据侧 → 编译 → 导出 → Lite）见 [dynamic-shape.md](./dynamic-shape.md)。
  > ⚠️ 待核实：O1 对动态 shape 的具体限制（例如是否要求 batch 维固定），以及 `jit(dynamic=1)` 与 `exc_mode="sink"` 的组合是否互斥，需实测。
- 数据管道侧建议 `dataset.batch(batch_size, drop_remainder=True)`，避免最后一个不完整 batch 触发重编译。
- 若网络中存在 `None` 形状，优先在数据侧 padding 到固定长度，性能更可控。

## 5. 随机数与训练/推理模式

- 全局种子：`ms.set_seed(1)`（多卡场景各进程都要设，或配合 `parameter_broadcast`）。
- `Dropout`、`BatchNorm` 的行为由 `net.set_train(True/False)` 控制；推理前必须 `net.set_train(False)`。
- 同一份代码在 PyNative 与 Graph 下随机数消耗顺序可能不同，**跨模式对比数值时不要依赖固定随机结果**，应固定输入。

## 6. `@ms.jit` 的定位与 2.11 签名

- `nn.Cell` 天然按图编译；独立函数需要加速时用 `@ms.jit`。
- 2.11 的 `mindspore.jit` 签名：

```python
ms.jit(function=None, *, capture_mode="ast", jit_level="O0",
        dynamic=0, fullgraph=False, backend="", **options)
```

| 参数 | 取值 | 说明 |
|---|---|---|
| `capture_mode` | `ast`（默认）/`bytecode`/`trace` | `bytecode`、`trace` 为实验特性；`bytecode` 不支持 Python 3.12+ |
| `jit_level` | `O0`/`O1` | 仅 `ms_backend` 生效；不再有 `O2` |
| `dynamic` | `0`/`1` | `1` 表示允许动态 shape 编译 |
| `fullgraph` | `False`/`True` | `True` 要求整函数可捕获成图 |
| `backend` | 留空即 `ms_backend` | `"GE"` 自 2.9.0 弃用 |
| `**options` | `disable_format_transform`、`exec_order`、`auto_offload` 等 | 按平台生效，见 API 页表格 |

```python
import mindspore as ms

@ms.jit(jit_level="O1", dynamic=1)
def forward_fn(data, label):
    logits = net(data)
    return loss_fn(logits, label)
```

- `@ms.jit` 修饰的函数同样受第 2 节约束；调试期可先去掉装饰器用 PyNative 跑通。

## 7. 图模式问题定位套路

1. **先降级**：`ms.set_context(mode=ms.PYNATIVE_MODE)` 跑同一段代码。若 PyNative 正常、Graph 报错，问题基本在写法约束而非逻辑。
2. **同步执行抓栈**：`ms.runtime.launch_blocking()`（旧写法 `set_context(pynative_synchronize=True)`）可让异步算子错误落到具体 Python 行（有性能损耗，仅调试用）。
3. **存图**：`export MS_DEV_SAVE_GRAPHS=2; export MS_DEV_SAVE_GRAPHS_PATH=./ir`（旧写法 `set_context(save_graphs=2, save_graphs_path="./ir")`），查看 `*.ir` 中的算子与形状。
4. **打印中间值**：`ops.Print()(x)`；`set_context(print_file_path="...")` + `ms.parse_print()` 仍可用但相关参数已弃用。
5. **最小复现**：把可疑 Cell 抽成独立脚本，固定输入 shape/dtype 复现，再逐步加回上下文。
