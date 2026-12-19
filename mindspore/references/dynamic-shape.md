# 动态 shape 全链路（MindSpore 2.11.0）

> 所属总技能：[mindspore](../SKILL.md)。动态 shape 的问题会横跨数据、编译、导出、端侧四段，本文按链路顺序串起来；单段的写法约束见 [graph-mode-constraints.md](./graph-mode-constraints.md)，导出细节见 [inference-and-export.md](../skills/model-development/references/inference-and-export.md)。

## 0. 先判断要不要动态 shape

| 场景 | 建议 |
|---|---|
| 训练时最后一个 batch 不满 | `batch(drop_remainder=True)` 丢掉尾 batch，**不要**为它开动态 shape |
| 图像尺寸固定（Resize 到固定分辨率） | 固定 shape，性能最好 |
| NLP 变长序列 | 优先 `bucket_by_sequence_length` + padding；确实要变长再考虑 `dynamic=1` |
| 推理侧输入尺寸不定（端侧相机、可变分辨率） | 需要动态 shape，走本文第 3、4 节 |
| 多尺度训练（每 step 换分辨率） | 动态 shape 会反复重编译，收益通常为负，改用多组固定 shape 的 dataset 轮换 |

结论：**动态 shape 是最后手段**，固定 shape + padding/分桶在训练侧几乎总是更快。

## 1. 数据侧：让 batch 形状可变

```python
import mindspore.dataset as ds

dataset = ds.ImageFolderDataset("./data/train", shuffle=True)
dataset = dataset.batch(batch_size=32, drop_remainder=False)   # 保留尾 batch
print(dataset.get_dataset_size())      # 最后一个 batch 的 shape 会不同
```

- `drop_remainder=False` 是"形状可变"的来源；`True` 则形状恒定，不会触发重编译。
- 变长序列用 `bucket_by_sequence_length` 把同长度区间样本凑批，再配合 `pad_info` 补齐到桶内最大长度。
- 数据侧不要用 `output_numpy=True` 的迭代器配合下沉模式。

## 2. 图编译：`jit(dynamic=1)`

```python
import mindspore as ms

@ms.jit(dynamic=1, jit_level="O1")
def step(x):
    return net(x)
```

| 约束 | 说明 |
|---|---|
| 编译等级 | 动态 shape 只在 `jit_level` 为 `O0`/`O1` 时可用；2.11 已无 `O2`，下沉用 `exc_mode="sink"`，而下沉要求静态 shape |
| `dynamic` 取值 | `0` 关闭；`1` 自动检测输入 shape 变化并重编译 |
| 代价 | 每种新 shape 都要编译一次，step time 会出现"阶梯状跳变"，直到形状集合收敛 |
| `exc_mode` | `sink`（整图下沉）与动态 shape 冲突，选一个 |
| 数据下沉 | `Model.train(dataset_sink_mode=True)` 要求每 step 形状一致，与动态 batch 组合需实测 |

> ⚠️ 待核实：`jit(dynamic=1)` 与 `exc_mode="sink"` 是否严格互斥，以及 `O1` 下动态 shape 是否要求某些维固定（如 batch 维），需在 2.11 环境实测（doc-sources #3、#7）。

## 3. 导出：MINDIR 的动态维

```python
import numpy as np
import mindspore as ms

net.set_train(False)
ms.export(net,
          ms.Tensor(np.ones([1, 3, 224, 224], np.float32)),   # 具体输入
          file_name="net", file_format="MINDIR")
```

- `file_format` 用 `MINDIR`（`AIR` 已弃用）；导出前 `set_train(False)`。
- 需要动态轴时，通常要构造带 `None` 维的输入描述再导出；能否直接导出 `None` 维、需要哪些上下文配置，2.11 文档未明确。
  > ⚠️ 待核实：`ms.export` 对 `None` 维（动态轴）的支持情况与所需配置（doc-sources #17）。
- `@ms.jit` 修饰的函数也可导出 MINDIR，但函数内不能包含类属性参与的计算；MINDIR 不支持带字典属性的算子导出。

## 4. Lite 推理：转换期固定 or 保留动态

```bash
converter_lite --fmk=MINDIR \
               --modelFile=net.mindir \
               --outputFile=net \
               --inputShape="input:1,3,224,224"
```

- `--inputShape` 在转换期固定输入形状，格式为 `输入名:维度列表`；这是最稳的部署方式。
- 想要端侧保留动态维（如 `-1`），需要转换工具与运行时同时支持，且推理时按实际 shape 申请内存，性能与兼容性都更差。

> ⚠️ 待核实：MindSpore Lite 2.11 转换工具对动态维（`-1`/`dynamic_dims`）的写法与运行时约束，需查 Lite 转换工具文档后在 `--inputShape` 上实测（doc-sources #17）。

## 5. 验证清单

1. **形状覆盖**：打印训练前若干 step 的 `x.shape`，确认形状集合是否收敛；集合过大说明该开 `drop_remainder=True`。
2. **重编译证据**：`step time` 是否阶梯跳变、日志中图编译次数是否随形状增长。
3. **数值一致**：同一批数据在固定 shape 与动态 shape 下 loss/输出 `allclose`。
4. **导出可用**：导出的 MINDIR 能加载、输入 shape 与预期一致。
5. **端侧对齐**：Lite 推理结果与框架侧同输入结果比对。

## 6. 常见错误

| 现象 | 原因 | 处理 |
|---|---|---|
| 训练越跑越慢、step 时间锯齿 | 每个 batch 形状都不同，反复重编译 | `drop_remainder=True`，或把形状归一化（padding/分桶） |
| `dynamic=1` 报不支持 | 用了 `exc_mode="sink"` 或后端不支持 | 关掉下沉，`jit_level` 退回 `O0` 验证 |
| 下沉模式报 shape 不一致 | 尾 batch 与常规 batch 形状不同 | 训练改 `drop_remainder=True` |
| 导出报动态维不支持 | 直接传了 `None` 维输入 | 先按固定 shape 导出验证链路，再按 #17 核实动态维写法 |
| Lite 推理 shape 不匹配 | `--inputShape` 与推理输入不一致 | 对齐转换参数与推理 Tensor |
| 多卡动态 shape 卡间不同步 | 各卡尾 batch 形状不一致 | 统一 drop 策略或对齐各卡 batch 数 |
