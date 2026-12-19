# 精度调试：Dump 采集、比对与溢出定位（MindSpore 2.11.0）

> 所属子技能：[performance-tuning](../SKILL.md)。训练 loss 异常、与参考实现数值对不齐、偶发 NaN 时用本文；性能问题见 [profiling-and-memory.md](./profiling-and-memory.md)。

## 0. 工具边界（先选对入口）

| 场景 | 入口 | 说明 |
|---|---|---|
| 静态图 + Ascend（`ms_backend`） | 框架入口：`MINDSPORE_DUMP_CONFIG` + JSON 配置 | 本文重点 |
| 静态图 + CPU/GPU | 同上，但支持能力更少 | 不支持溢出 dump、数据采样 dump；统计信息 dump 在 CPU 不支持、GPU 仅 host |
| 动态图（PyNative） | **msprobe 工具**（MindStudio Training Tools） | 2.11 起动态图 Dump 已完全迁移到 msprobe，框架入口不再覆盖 |
| 大模型（显存吃紧） | 异步 Dump（`e2e_dump_settings.enable=false`）或 msprobe | 同步 Dump 容易 OOM |

- 官方明示：Dump 功能正在陆续迁移到 [msprobe](https://atomgit.com/Ascend/msprobe)，msprobe 提供精度预检、溢出检测与精度比对，已适配 PyTorch/MindSpore 两种框架；迁移期以官方页面为准。
- Dump 不支持异构训练（CPU/Ascend、GPU/Ascend 混合）。

## 1. 采集：三步

### 步骤 1：写 JSON 配置

```json
{
  "common_dump_settings": {
    "op_debug_mode": 0,
    "dump_mode": 0,
    "path": "/absolute_path",
    "net_name": "ResNet50",
    "iteration": "0|5-8|100-120",
    "saved_data": "tensor",
    "input_output": 0,
    "kernels": ["Default/Conv-op12"],
    "support_device": [0, 1, 2, 3, 4, 5, 6, 7],
    "statistic_category": ["max", "min", "l2norm"]
  },
  "e2e_dump_settings": {
    "enable": true,
    "trans_flag": true,
    "stat_calc_mode": "host"
  }
}
```

`common_dump_settings` 关键字段：

| 字段 | 取值 | 作用 |
|---|---|---|
| `op_debug_mode` | `0` / `3` / `4` | `0` 正常 Dump（全部或指定算子）；`3` **只 Dump 溢出算子**；`4` 只 Dump 异常算子的输入 |
| `dump_mode` | `0` / `1` / `2` | `0` 整网；`1` 按 `kernels` 指定算子/算子类型；`2` 由 `mindspore.set_dump` 指定对象（仅 `op_debug_mode=0` 可用） |
| `path` | 绝对路径 | 落盘目录，需有写权限 |
| `net_name` | 自定义名 | 生成 `{net_name}/` 子目录 |
| `iteration` | 如 `"0\|5-8\|100-120"` 或 `"all"` | 控制采集 step，避免全量落盘 |
| `saved_data` | `tensor` / `statistic` / `full` | 完整张量 / 仅统计量（体积小，先粗筛）/ 两者都要 |
| `input_output` | `0` / `1` / `2` | 输入+输出 / 仅输入 / 仅输出 |
| `kernels` | 算子名或算子类型列表 | 只采可疑算子，显著降低开销 |
| `statistic_category` | 如 `["max","min","l2norm"]` | 统计量项，配合 `statistic` 使用 |

`e2e_dump_settings` 关键字段：

| 字段 | 默认 | 作用 |
|---|---|---|
| `enable` | `false` | `true` 同步 Dump（影响执行、易 OOM）；`false` 异步 Dump（对原执行影响小） |
| `trans_flag` | `true` | 把 Device 侧数据格式转成 Host 侧 4D（NCHW）保存 |
| `stat_calc_mode` | `"host"` | 统计量在 host 还是 device 计算；`op_debug_mode=3` 只支持 `host` |
| `sample_mode` / `sample_num` | `0` / `100` | 切片 Dump 开关与切片大小（仅 `op_debug_mode=0`、`ms_backend`） |
| `save_kernel_args` | `false` | 保存算子初始化参数（如 `Matmul` 的 `transpose_a/b`），仅同步 Dump 生效 |

### 步骤 2：设环境变量

```bash
export MINDSPORE_DUMP_CONFIG=/path/to/data_dump.json
# 配置里 path 为空时，落盘到 $MS_DIAGNOSTIC_DATA_PATH/debug_dump
export MS_DIAGNOSTIC_DATA_PATH=/path/to/dir
```

- 必须在**网络脚本执行前**设置；脚本内设置不生效。
- 分布式场景必须在 `mindspore.communication.init()` **之前**设置。

### 步骤 3：跑一个短区间

Dump 会顺带生成最终执行图 `ms_output_trace_code_graph_{graph_id}.ir`（含算子堆栈信息）与 `ms_execution_order_graph_{graph_id}.csv`（节点执行序），这是后续"按算子定位"的关键依据。

## 2. 产物结构与读取

```
{path}/
├── rank_{rank_id}/
│   └── {net_name}/{graph_id}/{iteration_id}/
│       ├── {op_type}.{op_name}.{task_id}.{stream_id}.{timestamp}.{io}.{slot}.{format}.{dtype}.npy
│       ├── statistic.csv
│       └── {op_type}.{op_name}.json          # save_kernel_args=true 时
├── .dump_metadata/
└── ms_output_trace_code_graph_{graph_id}.{ir,pb}
```

```python
import glob
import numpy as np

f = glob.glob("/absolute_path/**/Conv2D.Conv2D-op*.output.0.*.npy", recursive=True)[0]
arr = np.load(f)
print(arr.shape, arr.dtype, np.isnan(arr).any(), np.abs(arr).max())
```

- `.npy` 可直接 `numpy.load`；`bfloat16`/`int4`/`uint1` 落盘时分别转成 `float32`/`int8`/`uint8`。
- `statistic.csv` 每行一个张量，含 Op Type、Op Name、Task ID、Stream ID、IO、Slot、Size、dtype、Shape 与自定义统计量；用 `vi`/`cat` 查看，Excel 直接打开易乱码。

## 3. 比对：定位到具体算子

1. **先粗筛**：`saved_data="statistic"` + `statistic_category=["max","min","l2norm"]`，逐层比对统计量，找出第一个统计量偏差超阈值的算子（通常偏差从某个算子开始持续放大）。
2. **再精查**：把上一步的可疑算子写进 `kernels`，`saved_data="tensor"`、`input_output=0`，只采该算子的输入输出。
3. **逐层对齐基准**：用同一份固定输入（固定随机种子、固定 batch）分别跑 MindSpore 与基准实现（PyTorch/CPU 参考实现），对同名算子的 `.npy` 计算 `max|Δ|`、`allclose(atol, rtol)`。
4. **读 IR 回溯代码**：在 `ms_output_trace_code_graph_{graph_id}.ir` 中按算子名查堆栈，定位是哪个 Cell/API 生成该算子；`kernels` 里的算子名也应从这份 IR 取（若开了 `MS_DEV_SAVE_GRAPHS=2`，取名字前后要保持该设置不变，否则算子 id 会变）。
5. **常见根因**：dtype 隐式降精度（`precision_mode` 默认 `must_keep_origin_dtype`，确认是否被改成 `force_fp16`）、BN/Dropout 是否处于 `set_train(False)`、混合精度下 loss scale 溢出、in-place 语义差异、算子输入 layout 不一致。

## 4. 溢出定位

```json
{
  "common_dump_settings": {
    "op_debug_mode": 3,
    "dump_mode": 0,
    "path": "/absolute_path",
    "saved_data": "tensor",
    "input_output": 0,
    "overflow_number": 1
  },
  "e2e_dump_settings": {"enable": true, "trans_flag": true}
}
```

- `op_debug_mode=3`：只落盘发生溢出的算子；`overflow_number` 限制溢出样本数（`0` = 全部），便于在复现概率低时先抓到一例。
- 溢出算子定位后，回看其输入是否已含 Inf/NaN，逐步向上游回溯到首个异常算子。
- Ascend 侧的溢出检测开关（`MS_ASCEND_CHECK_OVERFLOW_MODE`）在 2.11 环境变量清单中未收录，见 [doc-sources.md](../../../references/doc-sources.md) 待核实 #2。
- 混合精度训练优先用 loss scale（`DynamicLossScaleManager` / `FixedLossScaleManager`）兜底，再配合 Dump 定位。

> ⚠️ 待核实：CPU/GPU 后端 Dump 的 JSON 字段差异（是否同样支持 `op_debug_mode`/`statistic_category`）与 `sample_mode` 的支持范围，需按 `debug/dump` 教程对应小节确认（doc-sources #35）。

## 5. 开销控制

| 手段 | 效果 |
|---|---|
| `iteration` 只采前几个 step | 体积与耗时降一个量级 |
| `saved_data="statistic"` | 只落统计量，适合第一轮粗筛 |
| `kernels` 只列可疑算子 | 精准采集，避免整网落盘 |
| 异步 Dump（`enable=false`） | 减小对执行流的影响；大模型必选 |
| `support_device` 限定卡 | 多卡时只采问题卡 |

## 6. 验证

1. 采集完整性：`statistic.csv` 行数与配置的算子范围匹配，`iteration` 目录数与设定一致。
2. 比对有效性：固定输入 + 固定种子下，基准与待测的算子名、shape 一一对应。
3. 结论可回溯：每个结论都能指到具体 `{op_type}.{op_name}` 与 IR 中的堆栈行。
