# 推理与模型导出（MindSpore 2.11.0）

## 1. 三种推理形态

| 形态 | 入口 | 适用 |
|---|---|---|
| 训练框架内推理 | `net.set_train(False)` + 前向 / `model.predict()` | 验证、离线批量推理 |
| 导出静态图模型 | `ms.export(..., file_format="MINDIR")` | 交付给 Lite、跨平台部署 |
| Lite 端侧/云侧推理 | `converter_lite` 转换 + `mindspore_lite` 加载 | 生产部署、异构设备 |

> **2.11 变化**：`mindspore.export` 的 `file_format` 支持 `MINDIR`、`ONNX` 与 `AIR`，其中 **`AIR` 已弃用并将删除**（官方建议改用其他格式或 MindSpore Lite）；`@ms.jit` 修饰的函数也可导出 MINDIR（函数内不能包含类属性参与的计算），MINDIR 不支持带字典属性的算子导出。

## 2. 框架内推理

```python
import mindspore as ms
import numpy as np

net.set_train(False)

# 单条/单 batch
x = ms.Tensor(np.random.randn(8, 3, 224, 224).astype(np.float32))
logits = net(x)
pred = logits.argmax(1).asnumpy()

# 高阶接口
model = ms.Model(net)
out = model.predict(ms.Tensor(np.random.randn(1, 3, 224, 224).astype(np.float32)))
```

要点：

- `set_train(False)` 必须显式调用，否则 `Dropout`、`BatchNorm` 仍按训练模式执行。
- `Model.predict` 的输入是 `Tensor`，不是数据集；批量推理需自己遍历并拼接结果。
- `asnumpy()` 只能在图外调用（见 [graph-mode-constraints.md](../../../references/graph-mode-constraints.md)）。

## 3. 导出 MINDIR

```python
import mindspore as ms
import numpy as np

net.set_train(False)
dummy_input = ms.Tensor(np.ones([1, 3, 224, 224], np.float32))
ms.export(net, dummy_input, file_name="net", file_format="MINDIR")
```

- 常用 `MINDIR`（跨平台推荐）；`AIR` 已弃用；`ONNX` 可用但算子覆盖有限。
- 导出前确认：
  1. 网络不含宿主侧逻辑（NumPy、IO、`print`）；
  2. 输入 shape/dtype 与推理时完全一致；
  3. 自定义算子已在目标环境部署（见 [custom-operator](../../custom-operator/SKILL.md)）。
- 导出 ONNX：`ms.export(..., file_format="ONNX")`，单个 Tensor 不能超过 2GB。
  > ⚠️ 待核实：2.11 对 `file_format="ONNX"` 的后端与算子支持矩阵（官方仅给出格式支持，未给出逐算子覆盖清单）。

## 4. 动态 shape 导出

- 训练侧动态 shape 受 `jit_level` 限制（O0/O1）；导出侧一般要求**固定 shape**。
- 若业务必须变长输入，常用做法：导出固定最大 shape，或在 Lite 转换时指定输入 shape。
  > ⚠️ 待核实：`ms.export` 对 `None` 维（动态轴）的支持情况与所需上下文配置，需按目标版本查 `mindspore.export` 文档。

## 5. 转换为 MindSpore Lite 模型

```bash
# 以 MINDIR 为输入转换成 .ms 模型
converter_lite --fmk=MINDIR \
               --modelFile=net.mindir \
               --outputFile=net \
               --inputShape="input:1,3,224,224"
```

- `--fmk` 指定输入框架（`MINDIR`/`ONNX`/`TFLITE` 等，取决于 Lite 版本）。
- `--inputShape` 用于在转换期固定输入形状，格式为 `输入名:维度列表`。
- 转换日志中出现不支持的算子时，需要在算子侧解决（改用内置算子或实现自定义算子），不能靠调参绕过。

## 6. Lite 侧加载与推理

```python
import numpy as np
import mindspore_lite as mslite

context = mslite.Context()
context.target = ["Ascend"]          # 也可 ["CPU"] / ["GPU"]
context.ascend.device_id = 0

model = mslite.Model()
model.build_from_file("net.ms", mslite.ModelType.MINDIR, context)

inputs = model.get_inputs()
for i, inp in enumerate(inputs):
    inp.set_data_from_numpy(np.ones(inp.shape, np.float32))

outputs = model.predict(inputs)
print(outputs[0].get_data_to_numpy().shape)
```

> ⚠️ 待核实：`mslite.Context` 的设备字段命名（如 `context.ascend.device_id`）在小版本间有调整，以所装 `mindspore_lite` 的 API 页为准。

## 7. 导出后一致性校验

必须做一次"框架内推理 vs 导出模型推理"的对比，否则很容易在部署侧才发现精度问题。

```python
# 1) 框架内结果
ref = net(ms.Tensor(x_np)).asnumpy()

# 2) 导出模型结果（示例：Lite 侧）
# out = model.predict(...)[0].get_data_to_numpy()

# 3) 对比
# np.testing.assert_allclose(out, ref, rtol=1e-3, atol=1e-5)
```

判定标准：

- fp32 全流程：`atol=1e-5` 量级；
- 含 fp16/混合精度：放宽到 `atol=1e-3`，并关注最大值相对误差；
- 若差异集中在个别通道/位置，优先怀疑 padding、归一化参数或算子精度模式。

## 8. 推理侧常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| 推理精度明显低于训练验证 | 未 `set_train(False)` | 显式关闭训练模式后重新导出 |
| 导出成功但 Lite 加载失败 | 输入 shape 与 `--inputShape` 不一致 | 对齐转换参数与推理输入 |
| Lite 推理报不支持算子 | 使用了 Lite 未覆盖的算子 | 替换算子或补自定义算子 |
| batch > 1 时结果错位 | 预处理/后处理的 batch 维度处理错误 | 先用 batch=1 验证，再扩 batch |
| 昇腾上推理偏慢 | 未使用固定 shape/未开图下沉 | 固定 shape、参考 [performance-tuning](../../performance-tuning/SKILL.md) |

## 9. 交付清单

- [ ] 推理脚本（含预处理/后处理）与模型文件版本对应。
- [ ] 固定输入的期望输出（golden）与比对脚本。
- [ ] 导出命令、转换命令、Lite 加载代码可复现。
- [ ] 精度差异结论（是否在允许范围内）与原因说明。
