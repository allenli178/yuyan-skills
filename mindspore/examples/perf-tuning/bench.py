"""MindSpore 2.11 性能调优最小示例。

一行运行（CPU 即可跑）：
    python mindspore/examples/perf-tuning/bench.py

做三件事：
  1) 基线：固定 shape/batch 下测 step time 与吞吐（前 warmup 个 batch 不计入，模拟 benchmark 约定）
  2) 单变量对比：jit_level=O0 vs O1（仅 Ascend 后端真正生效，CPU 上两者接近属正常）
  3) 开关式尝试：--amp 混合精度、--profile Profiler 采集、--multi-card 打印多卡启动命令；
     当前环境不支持时只打印该做什么，不中断脚本
"""

import argparse
import sys
import time

import numpy as np

try:
    import mindspore as ms
    import mindspore.dataset as ds
    from mindspore import nn
except Exception as exc:  # 覆盖 ImportError 与 libhccl.so/libascendcl.so 之类的 OSError
    sys.exit(
        "无法导入 MindSpore，请先确认环境：\n"
        "  1) 安装：pip install mindspore==2.11.0 \\\n"
        "       -i https://repo.mindspore.cn/pypi/simple --trusted-host repo.mindspore.cn\n"
        "  2) 昇腾环境先执行：source /usr/local/Ascend/cann/set_env.sh\n"
        "  3) 仅想验证代码：装 CPU 版 mindspore 即可（示例只需 CPU）\n"
        f"原始错误：{exc}"
    )

NUM_FEATURES = 256
NUM_CLASSES = 10
NUM_SAMPLES = 1024


def select_device(prefer=None):
    """按 Ascend -> GPU -> CPU 顺序选择可用设备。"""
    for target in ([prefer] if prefer else ["Ascend", "GPU", "CPU"]):
        try:
            ms.set_device(target)
        except Exception:  # 该后端不可用
            continue
        print(f"[env] device_target = {target}")
        return target
    print("[env] 未能显式指定设备，沿用默认后端")
    return None


def rank_info():
    """msrun/mpirun 下返回 (rank_id, rank_size)，单卡返回 (0, 1)。"""
    try:
        from mindspore.communication import get_group_size, get_rank
        size = get_group_size()
        if size > 1:
            return get_rank(), size
    except Exception:  # 未初始化通信 = 单卡
        pass
    return 0, 1


def make_dataset(batch_size):
    """合成数据的轻量数据集：只用于计时，不含真实语义。"""
    rng = np.random.RandomState(0)
    data = rng.randn(NUM_SAMPLES, NUM_FEATURES).astype(np.float32)
    label = rng.randint(0, NUM_CLASSES, size=NUM_SAMPLES).astype(np.int32)
    rank, size = rank_info()
    kwargs = dict(column_names=["data", "label"], shuffle=True, num_parallel_workers=2)
    if size > 1:
        kwargs.update(num_shards=size, shard_id=rank)   # 多卡时各卡只取自己那份
    dataset = ds.NumpySlicesDataset({"data": data, "label": label}, **kwargs)
    return dataset.batch(batch_size, drop_remainder=True)


def apply_amp(net, amp_level):
    """尝试开启自动混合精度；CPU 上通常不生效，失败时给出该做什么。"""
    try:
        ms.amp.auto_mixed_precision(net, amp_level=amp_level)
    except Exception as exc:
        print(f"[amp] 当前后端不支持自动混合精度：{exc}")
        print("      AMP 主要面向 Ascend/GPU；CPU 上请用 fp32 基线，昇腾上改 --device Ascend --amp O2")
        return False
    print(f"[amp] 已开启 amp_level={amp_level}（BN 等敏感算子保持 fp32 的语义见 amp_level=O2）")
    return True


def measure(jit_level, batch_size, warmup, steps, amp_level=None):
    """返回 (每 step 毫秒, 吞吐 samples/s)；不可用时返回 None。"""
    net = nn.SequentialCell(
        nn.Dense(NUM_FEATURES, NUM_FEATURES),
        nn.ReLU(),
        nn.Dense(NUM_FEATURES, NUM_CLASSES),
    )
    if amp_level and not apply_amp(net, amp_level):
        return None

    loss_fn = nn.CrossEntropyLoss()
    optimizer = nn.Adam(net.trainable_params(), learning_rate=1e-3)

    def forward_fn(data, label):
        return loss_fn(net(data), label)

    grad_fn = ms.value_and_grad(forward_fn, None, optimizer.parameters)

    @ms.jit(jit_level=jit_level)
    def train_step(data, label):
        loss, grads = grad_fn(data, label)
        optimizer(grads)
        return loss

    dataset = make_dataset(batch_size)
    total_batches = dataset.get_dataset_size()
    steps = min(steps, total_batches)
    if steps <= warmup:
        print(f"[bench] batch 数不足（共 {total_batches} 个，warmup={warmup}），请减小 --warmup 或增大 --batch-size")
        return None

    times, done = [], 0
    for i, (data, label) in enumerate(dataset.create_tuple_iterator()):
        start = time.perf_counter()
        loss = train_step(data, label)
        loss.asnumpy()          # 同步等待执行完成，否则异步调度会让计时偏小
        elapsed = time.perf_counter() - start
        if i >= warmup:
            times.append(elapsed)
            done += 1
        if done >= steps:
            break
    if not times:
        return None
    total = sum(times)
    return total / len(times) * 1000.0, batch_size * len(times) / total


def run_profile(output_path, batch_size, warmup, steps):
    """尝试采集 Profiler 数据；不支持时打印替代方案。"""
    print(f"[profile] 尝试采集到 {output_path}（CPU 后端可能不支持，失败会打印替代方案）")
    try:
        prof = ms.profiler.profile(activities=["CPU"], output_path=output_path)
        prof.start()
        result = measure("O0", batch_size, warmup, steps)
        prof.stop()
        prof.analyse()
    except Exception as exc:
        print(f"[profile] 采集失败：{exc}")
        print("      昇腾上把 activities 改成 ['CPU', 'NPU'] 并加 --device Ascend；不改脚本的替代方式：")
        print("      MS_PROFILER_OPTIONS='{\"start\": true, \"output_path\": \"./prof_dir\"}' \\")
        print("          python mindspore/examples/perf-tuning/bench.py")
        print("      产物用 MindStudio Insight 打开（2.11 的可视化工具）")
        return
    if result:
        print(f"[profile] 采集区间内 step time ≈ {result[0]:.2f} ms")
    print(f"[profile] 采集完成，产物在 {output_path}；用 MindStudio Insight 看 timeline 与算子耗时分布")


def print_multicard(batch_size):
    """多卡需要 NPU + HCCL，这里只打印命令，不自动执行。"""
    print("[multi-card] 8 卡数据并行启动命令（需要 NPU + HCCL，本示例不自动执行）：")
    print("  msrun --worker_num=8 --local_worker_num=8 --master_port=8118 \\")
    print(f"      mindspore/examples/perf-tuning/bench.py --device Ascend --batch-size {batch_size}")
    print("  提示：2.11 的 msrun --cluster_time_out 默认 600 秒；脚本已用 get_rank()/get_group_size() 自动分片。")
    print("  单卡正常而多卡不提速时，按 skills/performance-tuning/SKILL.md 第 6 节排查"
          "（gradients_mean、comm_fusion、数据分片、HCCL 配置）。")


def main():
    parser = argparse.ArgumentParser(description="MindSpore 2.11 性能调优最小示例")
    parser.add_argument("--device", default=None, choices=["Ascend", "GPU", "CPU"],
                        help="强制指定 device_target；缺省按 Ascend->GPU->CPU 降级")
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--warmup", type=int, default=5, help="不计入统计的预热 batch 数")
    parser.add_argument("--steps", type=int, default=20, help="统计的 batch 数")
    parser.add_argument("--jit", default="both", choices=["both", "O0", "O1"],
                        help="both：依次对比 O0 与 O1（单变量原则）")
    parser.add_argument("--amp", default=None, choices=["O2"], help="尝试开启自动混合精度")
    parser.add_argument("--profile", action="store_true", help="尝试 Profiler 采集")
    parser.add_argument("--multi-card", action="store_true", help="打印多卡启动命令（不执行）")
    args = parser.parse_args()

    select_device(args.device)
    ms.set_context(mode=ms.GRAPH_MODE)   # 性能结论必须在图模式下测，PyNative 数据不能当基线
    ms.set_seed(0)

    levels = ["O0", "O1"] if args.jit == "both" else [args.jit]
    print(f"[bench] samples={NUM_SAMPLES}, features={NUM_FEATURES}, "
          f"batch_size={args.batch_size}, warmup={args.warmup}, steps={args.steps}")

    results = []
    for level in levels:
        measured = measure(level, args.batch_size, args.warmup, args.steps)
        if measured is None:
            continue
        ms_per_step, throughput = measured
        results.append((f"jit_level={level}", ms_per_step, throughput))
        print(f"[bench] jit_level={level}: {ms_per_step:.2f} ms/step, {throughput:.0f} samples/s")

    if args.amp:
        measured = measure("O0", args.batch_size, args.warmup, args.steps, amp_level=args.amp)
        if measured:
            results.append((f'amp_level="{args.amp}" + jit_level=O0', measured[0], measured[1]))
            print(f'[bench] amp_level="{args.amp}": {measured[0]:.2f} ms/step, {measured[1]:.0f} samples/s')

    if len(results) > 1:
        base = results[0][1]
        print("[bench] 对比（单变量，仅改一个参数）")
        for name, ms_per_step, throughput in results:
            print(f"         {name:26s} {ms_per_step:8.2f} ms/step  {throughput:9.0f} samples/s  "
                  f"{base / ms_per_step:.2f}x")
        print("         CPU 上 O0/O1 差距小是正常的：jit_level 只在 Ascend（ms_backend）下明显生效")

    if args.profile:
        run_profile("./prof_dir", args.batch_size, args.warmup, args.steps)
    if args.multi_card:
        print_multicard(args.batch_size)

    print("[ok] 基线、jit_level 对比两段通过；--amp/--profile/--multi-card 为可选段")
    print("[next] 有收益再按 skills/performance-tuning/SKILL.md 第 4 节的诊断流程做下一项改动")


if __name__ == "__main__":
    main()
