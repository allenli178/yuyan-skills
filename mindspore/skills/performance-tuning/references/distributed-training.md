# 分布式训练（MindSpore 2.11.0）

## 1. 并行模式选型

| `parallel_mode` | 含义 | 适用 |
|---|---|---|
| `stand_alone` | 单卡（默认） | 调试、基线 |
| `data_parallel` | 数据并行：每卡一份完整模型，切分数据，梯度 AllReduce | 模型能单卡放下，想加速 |
| `semi_auto_parallel` | 半自动并行：用户指定关键算子的切分策略，框架传播 | 模型单卡放不下，需张量/流水并行 |
| `auto_parallel` | 自动并行：框架搜索切分策略 | 大模型、不想手写策略 |
| `hybrid_parallel` | 手动实现数据+模型并行 | 特殊场景，需自行插入通信 |

选型顺序：

1. 单卡放得下 → `data_parallel`。
2. 单卡放不下、层结构清晰 → `semi_auto_parallel`（配合 `shard`）。
3. 层数很多、想少调参 → `auto_parallel` + `search_mode`。
4. 以上都不满足 → 考虑流水线并行 / 重计算 / offload。

> **2.11 结论**：`set_auto_parallel_context` 已弃用，新工程用 `AutoParallel`（`parallel_mode` 的 5 种取值不变）。差异全量见 [主 SKILL §2.1 版本差异总表](../../../SKILL.md#ver-diff)。

## 2. 数据并行完整模板

```python
import mindspore as ms
import mindspore.dataset as ds
from mindspore import nn
from mindspore.communication import init, get_rank, get_group_size

ms.set_device("Ascend", 0)                       # 应在 init() 之前
ms.set_context(mode=ms.GRAPH_MODE)
ms.set_auto_parallel_context(parallel_mode=ms.ParallelMode.DATA_PARALLEL,
                             gradients_mean=True)
init()
ms.set_seed(1)

rank_id, rank_size = get_rank(), get_group_size()


def create_dataset(batch_size=32):
    dataset = ds.MnistDataset("./data/train",
                              num_shards=rank_size,
                              shard_id=rank_id,
                              shuffle=True)
    dataset = dataset.map(operations=ds.vision.Rescale(1.0 / 255.0, 0.0),
                          input_columns="image")
    dataset = dataset.map(operations=ds.transforms.TypeCast(ms.int32),
                          input_columns="label")
    return dataset.batch(batch_size, drop_remainder=True)


net = Net()
loss_fn = nn.CrossEntropyLoss()
optimizer = nn.SGD(net.trainable_params(), learning_rate=1e-2)


def forward_fn(data, label):
    logits = net(data)
    return loss_fn(logits, label), logits


grad_fn = ms.value_and_grad(forward_fn, None, optimizer.parameters, has_aux=True)
grad_reducer = nn.DistributedGradReducer(optimizer.parameters)   # 自定义循环必需

for epoch in range(10):
    net.set_train(True)
    for data, label in create_dataset().create_tuple_iterator():
        (loss, _), grads = grad_fn(data, label)
        grads = grad_reducer(grads)
        optimizer(grads)
```

要点：

- `gradients_mean=True`：AllReduce 后是否对梯度求平均。开启后等价于"全局 batch 平均"，通常与单卡超参一致。
- `nn.DistributedGradReducer` 只在**自定义训练循环**里需要；用 `ms.Model` 时框架自动处理。
- 每卡加载同一份数据集，靠 `num_shards/shard_id` 切分；**不要**给不同卡指定不同文件。
- 参数初始化一致性：`ms.set_seed(1)`，或 `set_auto_parallel_context(parameter_broadcast=True)`。

## 3. 启动方式

### 3.1 `msrun`（推荐）

```bash
# 单机 8 卡
msrun --worker_num=8 --local_worker_num=8 \
      --master_port=8118 \
      --log_dir=msrun_log \
      --join=True \
      --cluster_time_out=300 \
      net.py
```

- `msrun` 会拉起 1 个 Scheduler 与 `worker_num` 个 Worker；单机默认 `master_addr=127.0.0.1`，无需 `node_rank`。
- 2.11 中 `--cluster_time_out` 默认 **600** 秒（上面显式写 300 更保守），并支持 `--tail_worker_log=<rank_id>`；对应差异见 [主 SKILL §2.1 版本差异总表](../../../SKILL.md#ver-diff)。
- `msrun` 会导出 `MS_ROLE`、`MS_SCHED_HOST`、`MS_SCHED_PORT`、`MS_WORKER_NUM`、`MS_TOPO_TIMEOUT`，同时兼容 `RANK_ID`/`RANK_SIZE`。
- 多机时需额外指定 `--master_addr`、`--node_rank`。
  > ⚠️ 待核实：多机 `msrun` 的 `--master_addr/--node_rank` 与 `--worker_num` 组合要求，按目标版本文档核对。

### 3.2 `mpirun`

```bash
mpirun -n 8 --output-filename log_output --merge-stderr-to-stdout \
       python net.py
# 以 root 运行时通常需追加：--allow-run-as-root
```

- 日志在 `log_output/<n>/rank.<id>/stdout`。
- 多机需要 hostfile 或 `-H host1:8,host2:8`，并保证各节点 `ASCEND_HOME_PATH` 一致。
- 老的 `RANK_TABLE_FILE` 动态组网方式仍可用，但新版本推荐 `msrun`。
  > ⚠️ 待核实：`RANK_TABLE_FILE` 相关环境变量在新版本中的弃用状态。

## 4. 半自动并行要点

```python
import mindspore as ms

ms.set_auto_parallel_context(
    parallel_mode=ms.ParallelMode.SEMI_AUTO_PARALLEL,
    device_num=8,
    gradients_mean=True,
    search_mode="sharding_propagation",   # 把已配置的切分策略传播到全网
)
```

- 关键算子用 `shard` 指定切分策略（`in_strategy`/`out_strategy` 为每个输入/输出的切分元组）：

```python
import mindspore as ms

@ms.shard(in_strategy=((1, 1), (1, 8)), out_strategy=((1, 8),))
def matmul_fn(x, w):
    return ms.ops.matmul(x, w)
```

> ⚠️ 待核实：`shard` 的导入位置（`ms.shard` / `mindspore.parallel.shard.shard`）与 `Cell.shard()` 方法在各 2.x 小版本中的可用性。

- `search_mode` 可选 `recursive_programming`（默认）、`sharding_propagation`、`dynamic_programming`（官方标注不推荐）。
- 策略可复用：`strategy_ckpt_config={"save_file": "./stra.json"}` / `{"load_file": "./stra.json"}`，避免每次重新搜索。
- 数据集切分：`dataset_strategy` 显式声明，例如 `((1, 8), (1, 8))` 表示两个输入都按第 0 维切 8 份。

### 4.1 推荐写法：`AutoParallel`（2.11 新增入口，差异见 [主 SKILL §2.1](../../../SKILL.md#ver-diff)）

```python
from mindspore.parallel.auto_parallel import AutoParallel

net = AutoParallel(net, parallel_mode="semi_auto") \
        .dataset_strategy(((1, 8), (1, 8))) \
        .hsdp(shard_size=-1, threshold=64, optimizer_level="level2")

model = ms.Model(net, loss_fn=loss_fn, optimizer=optimizer)
model.train(epoch=10, train_dataset=dataset, dataset_sink_mode=True)
```

- `parallel_mode` 取 `semi_auto`（默认）/`sharding_propagation`/`recursive_programming`。
- 常用链式方法：`dataset_strategy(config)`、`comm_fusion(config)`、`enable_gradients_mean()`、`enable_fp32_communication()`、`hsdp(...)`、`pipeline(...)`、`save_param_strategy_file(path)` / `load_param_strategy_file(path)`；策略传播模式下另有 `save_operator_strategy_file` / `load_operator_strategy_file`（实验性）。
- 用 `Model` 时传入的 network 必须已被 `AutoParallel` 包装；用函数式训练时要在最外层包装（对 `AutoParallel` 编译），且暂不支持数据下沉。
- 启动仍需 `msrun`。

## 5. 优化器并行与通信优化

```python
ms.set_auto_parallel_context(
    enable_parallel_optimizer=True,
    parallel_optimizer_config={"parallel_optimizer_threshold": 64,   # KB
                               "optimizer_level": "level2"},          # 2.11 推荐用它替代 gradient_accumulation_shard
    comm_fusion={"allreduce": {"mode": "size", "config": 32}},        # 32MB 阈值
)
```

- `enable_parallel_optimizer`：把优化器状态按数据并行维切分，显著降低显存占用。
  > ⚠️ 待核实：数据并行模式下可用的优化器范围（官方说明数据并行仅支持 Ascend 的 Lamb/AdamWeightDecay，半自动/自动并行支持更广）。
- `parallel_optimizer_config.optimizer_level`：`level1` 切权重+优化器状态，`level2` 再切梯度，`level3` 额外在反向开始前 allgather 权重（省前向 allgather 显存）。
- `comm_fusion`：按大小或索引融合 AllReduce，减少小包通信；`mode` 支持 `auto/size/index`。
- `all_reduce_fusion_config=[...]`：按梯度索引手动指定融合点（与 `comm_fusion` 二选一即可）。

## 6. 流水线并行（简述）

```python
ms.set_auto_parallel_context(pipeline_stages=2,
                             pipeline_config={"pipeline_interleave": False,
                                              "pipeline_scheduler": "1f1b"})
```

- 需要先把网络按 stage 划分成多个 Cell，再 `PipelineCell` 包装（具体写法随版本变化）。
- `pipeline_scheduler` 在 2.11 支持 `gpipe`/`1f1b`/`seqpipe`/`seqvpp`/`seqsmartvpp`/`zero_bubble_v`（应用 `seqsmartvpp` 时流水线并行数必须为偶数）。
- `AutoParallel.pipeline(stages=2, output_broadcast=False, interleave=False, scheduler="1f1b")` 是 2.11 的推荐写法。
  > ⚠️ 待核实：`PipelineCell` 在 2.11 的推荐写法与 `pipeline_config` 各可选项的实际生效条件。

## 7. 多机注意事项

1. 所有节点 MindSpore/CANN/驱动版本一致。
2. 各节点数据集路径一致，且通过 `num_shards/shard_id` 切分（`shard_id` 为全局 rank）。
3. HCCL 端口互通；容器内需映射/放通通信端口。
4. 多机启动参数（`master_addr`、`node_rank`）必须唯一且正确。
5. 先跑通 2 机 2 卡，再扩到目标规模；避免一上来全规模排错。

## 8. 常见错误

| 现象 | 原因 | 处理 |
|---|---|---|
| `get_group_size()` 返回 1 | 未用启动器拉起，或 `init()` 未调用 | 用 `msrun`/`mpirun` 启动 |
| `HCCL init failed` / 端口占用 | 通信端口冲突、环境未 source | 换端口、`source set_env.sh`、检查防火墙 |
| `device_num` 与实际进程数不一致 | 手动设置 `device_num` 错误 | 去掉手动设置或与 `worker_num` 对齐 |
| 多卡 loss 与单卡差异大 | `gradients_mean` 未开、数据重复、未设种子 | 开 `gradients_mean=True`、核对分片、`ms.set_seed` |
| 8 卡不提速甚至更慢 | 通信成为瓶颈、小 batch | 增大 per-device batch、开 `comm_fusion`、优化器并行 |
| 个别 rank OOM | 切分不均、策略只覆盖部分算子 | 用 `sharding_propagation` 补齐策略、开重计算 |
| 多卡指标异常偏高 | 指标跨卡重复累加 | 只在 rank 0 汇总，或对指标做 AllReduce |

## 9. 验证清单

- [ ] 单卡与 8 卡在相同全局 batch 下的 loss 曲线趋势一致。
- [ ] 每卡 `rank_id` 唯一、`shard_id` 正确、数据不重复。
- [ ] 扩展效率有数据：`8 卡吞吐 / 单卡吞吐` 的实际倍数与瓶颈说明。
- [ ] 启动命令、环境变量、`device_num` 记录完整。
- [ ] 通信相关改动后重新做了精度回归。
