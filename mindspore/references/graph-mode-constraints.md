# 图模式约束与 `construct` 写法规范

MindSpore 有两种执行模式，写法约束不同。绝大多数"在 PyTorch 能跑、在 MindSpore 报错"的迁移问题都出在这里。

## 1. 两种模式对比

| 维度 | `ms.PYNATIVE_MODE` | `ms.GRAPH_MODE` |
|---|---|---|
| 执行方式 | 逐算子解释执行，类似 PyTorch eager | 先编译成计算图再执行 |
| 调试体验 | 可直接 `print`、`asnumpy()`、断点 | 报错信息偏编译期，定位难 |
| 性能 | 有 Python 调度开销 | 可做整图优化，通常更快 |
| 动态 shape | 天然支持 | 受 `jit_level` 限制 |
| 建议用途 | 开发调试、单步数值对齐 | 训练/推理基线、性能调优 |

`nn.Cell.construct` 与 `@ms.jit` 修饰的函数 **在两种模式下都会被编译成图**，因此下面的约束对两者都成立。

## 2. `construct` 内的写法规范

**允许**

- 调用 `nn.Cell` 子模块、`mindspore.ops` 算子、`mindspore.Tensor` 方法。
- 使用 Python 常量、`if`/`for` 等控制流——但**分支条件不能依赖运行时 Tensor 的数值**时最稳妥（见第 3 节）。
- 在 `__init__` 中创建 `Parameter`、子 Cell、初始化器。

**禁止或慎用**

| 写法 | 问题 | 替代方案 |
|---|---|---|
| `x.asnumpy()` / `x.numpy()` | 图中无法回传到 NumPy | 把转换放到训练循环外（`construct` 返回值后再转） |
| `print(...)` / `logging` | 图编译期只执行一次或直接报错 | `ops.Print()(x)`，或 `ms.set_context(print_file_path=...)` |
| `open()`、读写文件、`requests` | 图中不允许宿主侧 IO | 移到 dataset 管道或训练脚本层 |
| `x[0] = 1` 之类原地改写 | 图为函数式数据流，in-place 不安全 | 用 `ops.assign` / 生成新 Tensor |
| 依赖 Tensor 数值的 `if` | 图编译期无法确定分支 | `ops.cond`、`ops.while_loop`，或把判断移到图外 |
| 在 `construct` 中新建随机 `numpy` 数组 | 编译期常量折叠，行为与预期不符 | `ops.randn`、`ops.uniform` 等算子 |
| 在 `construct` 中动态创建 Cell | 图结构在编译期固定 | 在 `__init__` 中提前建好 |

## 3. 动态控制流

- **Python 原生控制流**：MindSpore 2.x 对 `if`/`for`/`while` 有 JIT Fallback 支持，能覆盖相当一部分场景，但支持范围随版本变化。
  > ⚠️ 待核实：具体版本对 `if <Tensor 比较结果>` 的支持边界，以及 `jit_syntax_level`（`STRICT`/`LAX`）的实际生效范围，需按目标小版本查"静态图语法支持"文档。
- **明确写法**：条件依赖运行期数值时，用算子实现分支：

```python
from mindspore import ops

# y = x if cond else -x，cond 为标量 Tensor
y = ops.cond(cond, lambda: x, lambda: -x)
```

- **循环**：固定次数循环可直接用 Python `for`；次数依赖运行期数值时用 `ops.while_loop`。

## 4. 动态 shape

- 图模式下动态 shape 需要 `jit_level` 为 `O0` 或 `O1`，**O2（图下沉）不支持动态 shape**。
  > ⚠️ 待核实：各小版本对"O1 支持动态 shape"的表述与限制（例如是否要求 batch 维固定）。
- 数据管道侧建议 `dataset.batch(batch_size, drop_remainder=True)`，避免最后一个不完整 batch 触发重编译。
- 若网络中存在 `None` 形状，优先在数据侧 padding 到固定长度，性能更可控。

## 5. 随机数与训练/推理模式

- 全局种子：`ms.set_seed(1)`（多卡场景各进程都要设，或配合 `parameter_broadcast`）。
- `Dropout`、`BatchNorm` 的行为由 `net.set_train(True/False)` 控制；推理前必须 `net.set_train(False)`。
- 同一份代码在 PyNative 与 Graph 下随机数消耗顺序可能不同，**跨模式对比数值时不要依赖固定随机结果**，应固定输入。

## 6. `@ms.jit` 的定位

- `nn.Cell` 天然按图编译；独立函数需要加速时用 `@ms.jit`：

```python
import mindspore as ms

@ms.jit
def forward_fn(data, label):
    logits = net(data)
    return loss_fn(logits, label)
```

- `@ms.jit` 修饰的函数同样受第 2 节约束；调试期可先去掉装饰器用 PyNative 跑通。

## 7. 图模式问题定位套路

1. **先降级**：`ms.set_context(mode=ms.PYNATIVE_MODE)` 跑同一段代码。若 PyNative 正常、Graph 报错，问题基本在写法约束而非逻辑。
2. **同步执行抓栈**：`ms.set_context(pynative_synchronize=True)` 可让异步算子错误落到具体 Python 行（有性能损耗，仅调试用）。
3. **存图**：`ms.set_context(save_graphs=2, save_graphs_path="./ir")`，查看 `*.ir` 中的算子与形状。
4. **打印中间值**：`ops.Print()(x)` 或 `ms.set_context(print_file_path="...")` + `ms.parse_print()`。
5. **最小复现**：把可疑 Cell 抽成独立脚本，固定输入 shape/dtype 复现，再逐步加回上下文。
