# MindSpore 技能包示例

本目录只放**能独立跑通**的最小工程，用于验证技能包里的写法在真实环境可用。与 `fastmcp-mcp-builder/examples/` 的定位一致：每个子目录自带依赖清单与运行命令。

## 目录

| 示例 | 覆盖内容 | 运行命令 | 环境 |
|---|---|---|---|
| [quickstart-train](./quickstart-train/) | 2.11 上下文写法（`set_device` + `ms.jit`）、`GeneratorDataset` 数据管道、`value_and_grad` 训练闭环、评估、ckpt 保存与回灌 | `python mindspore/examples/quickstart-train/train.py` | CPU 可跑 |
| [data-pipeline](./data-pipeline/) | 数据源 → `GeneratorDataset` → `map` 变换 → Random/Weighted/Subset 采样器 → 多卡分片覆盖校验 → `batch` → 吞吐测量 | `python mindspore/examples/data-pipeline/pipeline.py` | CPU 可跑 |
| [custom-ops](./custom-ops/) | `ops.Custom(func_type="pyfunc")` 自定义算子：前向对齐、`bprop` 梯度校验；`--mode aot` 打印 Ascend C 完整步骤 | `python mindspore/examples/custom-ops/custom_op_demo.py` | CPU 可跑（pyfunc 仅 CPU） |
| [torch-migrate](./torch-migrate/) | `Linear→Dense` 结构映射、逐层 logits 与单步 loss 对齐、torch 风格 state_dict → ckpt → `load_param_into_net`、语义差异清单 | `python mindspore/examples/torch-migrate/migrate_linear.py` | CPU 可跑（torch 可选） |
| [perf-tuning](./perf-tuning/) | 基线 step time/吞吐、`jit_level=O0` vs `O1` 单变量对比、AMP/Profiler/多卡命令开关 | `python mindspore/examples/perf-tuning/bench.py` | CPU 可跑基线（AMP/Profiler/多卡需昇腾） |

对应关系：`quickstart-train` 与 `perf-tuning` 覆盖 [model-development](../skills/model-development/SKILL.md) 与 [performance-tuning](../skills/performance-tuning/SKILL.md)，`data-pipeline` 对应 [data-processing](../skills/data-processing/SKILL.md)，`custom-ops` 对应 [custom-operator](../skills/custom-operator/SKILL.md)，`torch-migrate` 对应 [torch-migration](../skills/torch-migration/SKILL.md)。

## 环境要求

- Python 3.10-3.12
- MindSpore **2.11.0**（CPU / GPU / Ascend 均可；Ascend 需先装配套 CANN 9.0.x/9.1.x/9.2.x）
- 示例数据全部是**合成数据**，不下载任何数据集，CPU 上秒级跑完
- `torch-migrate` 的 PyTorch 对拍是可选段：装了 `torch` 就多跑一段，没装会自动跳过并提示

安装依赖（CPU 场景最省事；各示例目录的 `requirements.txt` 结构一致，`torch-migrate` 里的 `torch` 是可选注释）：

```bash
cd mindspore/examples/quickstart-train
pip install -r requirements.txt -i https://repo.mindspore.cn/pypi/simple --trusted-host repo.mindspore.cn
```

## 设备选择与降级路径

`quickstart-train`、`torch-migrate`、`perf-tuning` 都按 **Ascend → GPU → CPU** 顺序尝试 `ms.set_device()`；`data-pipeline` 优先 CPU（数据侧不占卡）；`custom-ops` 的 pyfunc 路线强制 CPU。

```bash
python train.py                    # 自动选择，缺昇腾时降级 CPU
python train.py --device CPU       # 强制 CPU（无 NPU/GPU 的机器推荐）
python train.py --device Ascend    # 强制昇腾，不可用时报错并打印原因
```

没有昇腾环境时不需要改代码，会自动落到 CPU；如果连 `import mindspore` 都失败，各脚本都会直接给出三条提示（安装命令、`source set_env.sh`、改用 CPU 版）。

## 各示例说明

### quickstart-train

训练闭环冒烟：`dataset.py` 生成 4 类高斯团簇（64 维，训练 480 / 验证 32），`train.py` 跑 5 epoch 后评估、存 ckpt 并回灌。末尾三条断言：ckpt 无遗漏、loss 下降、验证准确率 ≥ 0.7。

### data-pipeline

```bash
python mindspore/examples/data-pipeline/pipeline.py                    # 默认 RandomSampler
python mindspore/examples/data-pipeline/pipeline.py --sampler weighted # 类别 0 权重 3 倍，看分布变化
python mindspore/examples/data-pipeline/pipeline.py --sampler subset --num-shards 4
python mindspore/examples/data-pipeline/pipeline.py --compare-workers  # workers=1 与 4 的吞吐对比
```

- 数据源多返回一列 `index`，因此能直接验证「各分片并集 = 全集且无重复」，不需要真的多卡。
- `--sampler` 与 `num_shards` 互斥的语义按 2.11 约定演示：传 `sampler` 时不再开 `shuffle`，分片时用 `num_shards`/`shard_id`。
- 吞吐统计跳过前 5 个 batch，避免把管道预热算进结果。

### custom-ops

```bash
python mindspore/examples/custom-ops/custom_op_demo.py           # pyfunc：前向 + bprop 梯度校验
python mindspore/examples/custom-ops/custom_op_demo.py --mode aot # 只打印 Ascend C 步骤，不编译
```

- `pyfunc` 仅支持 CPU 后端，所以本示例固定 CPU、PyNative 模式；它只用于验证语义与梯度，性能不代表 Ascend C。
- `--mode aot` 会打印算子原型 JSON、`msopgen gen` 命令、`build.sh`/`.run` 安装、`ASCEND_CUSTOM_OPP_PATH`、`ops.Custom(func="AddCustom", func_type="aot")` 与 `ms.jit(jit_level="O0")` 的完整步骤，没有昇腾环境也不会报错。
- 自研 Ascend C 算子不需要 `reg_info`；接 CANN 内置算子才需要，区别见 [custom-operator/SKILL.md](../skills/custom-operator/SKILL.md) 第 3、5 节。

### torch-migrate

```bash
python mindspore/examples/torch-migrate/migrate_linear.py            # 装了 torch 会额外对拍
python mindspore/examples/torch-migrate/migrate_linear.py --no-torch # 只用 numpy 参照
```

- 逐层对齐不依赖 PyTorch：用网络自身权重做 numpy 参照前向（`x @ W.T + b`），先证明 MindSpore 侧算得对，再与 torch 对拍。
- 权重转换演示「torch 序号命名 → MindSpore 参数名」的改名表，转换后 `load_param_into_net` 必须无残留。
- 末尾打印迁移最高频的语义差异（BN 动量、Conv2d `pad_mode`、Dropout `p`、`axis`/`dim`、`zero_grad` 等），与 [SKILL.md §2.1](../SKILL.md#ver-diff) 的结论一致。

### perf-tuning

```bash
python mindspore/examples/perf-tuning/bench.py                  # O0 vs O1 对比
python mindspore/examples/perf-tuning/bench.py --jit O1         # 只测一档
python mindspore/examples/perf-tuning/bench.py --amp O2         # 尝试 AMP（非昇腾/GPU 会提示跳过）
python mindspore/examples/perf-tuning/bench.py --profile        # 尝试 Profiler 采集
python mindspore/examples/perf-tuning/bench.py --multi-card     # 打印 msrun 命令，不执行
```

- 计时包含 warmup 排除，并在每个 step 后读一次 loss 做同步，避免异步调度导致时间偏小。
- CPU 上 `O0`/`O1` 差距小是正常的：`jit_level` 只在 Ascend（`ms_backend`）下明显生效。
- AMP、Profiler、多卡三段都是「能力探测」：支持就跑、不支持打印该做什么，不会让脚本失败退出。

## 常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| `ImportError: libhccl.so: cannot open shared object file` | 装了昇腾版 MindSpore 但没加载 CANN 环境 | `source /usr/local/Ascend/cann/set_env.sh` 后重试；或改装 CPU 版 |
| 自动选择落到 CPU、想用 NPU | 昇腾不可用（驱动/CANN/设备占用） | 用 `--device Ascend` 强制指定，看具体报错 |
| `RuntimeError: ... device id` | 卡被其它进程占用 | 换 `--device CPU` 验证代码，再排查设备占用 |
| 训练/基准很慢 | 用的是 CPU 且 epoch/steps 较大 | 各示例默认规模都在秒级，先降 `--steps`/`--epochs` |
| `pyfunc` 提示没有 CPU 后端 | 装的是 Ascend 版 MindSpore | 装 CPU 版验证代码，或走 `--mode aot` 的昇腾路线 |
| Profiler 采集失败 | CPU/该后端不支持 `activities` | 昇腾上改 `['CPU','NPU']`，或用 `MS_PROFILER_OPTIONS` 环境变量方式 |

更多环境问题见 [environment-and-versions.md](../references/environment-and-versions.md)。
