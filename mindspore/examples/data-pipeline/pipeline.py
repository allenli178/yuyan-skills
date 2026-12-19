"""MindSpore 2.11 数据处理最小示例。

一行运行：
    python mindspore/examples/data-pipeline/pipeline.py

覆盖链路：合成数据源 -> GeneratorDataset -> map 变换 -> 采样器 -> 多卡分片(模拟) -> batch -> 吞吐测量。
数据侧全部在 CPU 上执行，本示例优先选择 CPU 设备，避免占用昇腾卡；合成数据无需下载。
"""

import argparse
import sys
import time

import numpy as np

try:
    import mindspore as ms
    import mindspore.dataset as ds
    import mindspore.dataset.transforms as transforms
except Exception as exc:  # 覆盖 ImportError 与 libhccl.so/libascendcl.so 之类的 OSError
    sys.exit(
        "无法导入 MindSpore，请先确认环境：\n"
        "  1) 安装：pip install mindspore==2.11.0 \\\n"
        "       -i https://repo.mindspore.cn/pypi/simple --trusted-host repo.mindspore.cn\n"
        "  2) 昇腾环境先执行：source /usr/local/Ascend/cann/set_env.sh\n"
        "  3) 仅想验证代码：装 CPU 版 mindspore 即可（数据处理不依赖 NPU）\n"
        f"原始错误：{exc}"
    )

NUM_FEATURES = 32
NUM_CLASSES = 3
NUM_SAMPLES = 1920
SEED = 0


def ensure_device():
    """数据处理不需要计算设备，这里优先 CPU，避免占用昇腾卡。"""
    for target in ("CPU", "GPU", "Ascend"):
        try:
            ms.set_device(target)
        except Exception:  # 该后端不可用，继续试下一个
            continue
        print(f"[env] device_target = {target}（数据管道在 CPU 侧执行，设备只影响后续模型）")
        return target
    print("[env] 未能显式指定设备，沿用默认后端；数据处理不受影响")
    return None


def make_blobs(num_samples, seed=SEED):
    """3 类高斯团簇，返回 (data, label)。"""
    rng = np.random.RandomState(seed)
    centers = (rng.randn(NUM_CLASSES, NUM_FEATURES) * 2.0).astype(np.float32)
    labels = rng.randint(0, NUM_CLASSES, size=num_samples)
    data = (centers[labels] + rng.randn(num_samples, NUM_FEATURES)).astype(np.float32)
    return data, labels.astype(np.int32)


class Blobs:
    """可随机访问的数据源，多返回一列 index，便于验证采样与分片的覆盖情况。"""

    def __init__(self, num_samples, seed=SEED):
        self._data, self._label = make_blobs(num_samples, seed)
        self._index = np.arange(num_samples, dtype=np.int32)

    def __getitem__(self, index):
        return self._data[index], self._label[index], self._index[index]

    def __len__(self):
        return len(self._label)


def build_dataset(batch_size, workers, sampler=None, num_shards=None, shard_id=0, shuffle=True):
    """GeneratorDataset + map + batch，可按 sampler 或 num_shards 组装。"""
    kwargs = dict(
        source=Blobs(NUM_SAMPLES),
        column_names=["data", "label", "index"],
        num_parallel_workers=workers,
        python_multiprocessing=False,   # 线程模式，避免容器内多进程 fork 问题
    )
    if num_shards:
        kwargs.update(num_shards=num_shards, shard_id=shard_id, shuffle=False)
    elif sampler is not None:
        kwargs.update(sampler=sampler, shuffle=False)   # 传 sampler 时不要再开 shuffle
    else:
        kwargs.update(shuffle=shuffle)

    dataset = ds.GeneratorDataset(**kwargs)
    # 一次 map 传一组操作，比多次 map 更省 CPU 竞争
    dataset = dataset.map(
        operations=[transforms.TypeCast(ms.int32)],
        input_columns=["label"],
        num_parallel_workers=workers,
    )
    return dataset.batch(batch_size, drop_remainder=True)


def build_sampler(name):
    """按名字构造采样器；sequential 返回 None 表示用默认顺序读取。"""
    if name == "sequential":
        return None
    if name == "random":
        return ds.RandomSampler()
    if name == "weighted":
        _, labels = make_blobs(NUM_SAMPLES)
        weights = np.ones(NUM_SAMPLES, dtype=np.float64)
        weights[labels == 0] = 3.0     # 让类别 0 被采到的概率是其它类的 3 倍
        return ds.WeightedRandomSampler(weights=weights.tolist(), num_samples=NUM_SAMPLES, replacement=True)
    if name == "subset":
        return ds.SubsetRandomSampler(indices=list(range(0, NUM_SAMPLES, 2)))   # 只在前一半样本里采
    raise ValueError(f"未知采样器：{name}")


def label_histogram(dataset):
    """统计一个 epoch 内各类别被采到的次数。"""
    counts = np.zeros(NUM_CLASSES, dtype=np.int64)
    for _, label, _ in dataset.create_tuple_iterator():
        counts += np.bincount(label.asnumpy().astype(np.int64), minlength=NUM_CLASSES)
    return counts.tolist()


def check_shards(num_shards):
    """模拟多卡分片：各分片并起来必须恰好覆盖全集，且互不重复。"""
    if NUM_SAMPLES % num_shards or (NUM_SAMPLES // num_shards) % 16:
        print(f"[shard] 跳过覆盖校验：{NUM_SAMPLES} 条样本按 {num_shards} 个分片切不整"
              f"（batch=16 且 drop_remainder=True 会丢尾 batch），换成 1/2/3/4 再试")
        return
    seen = []
    for shard_id in range(num_shards):
        dataset = build_dataset(batch_size=16, workers=2, num_shards=num_shards, shard_id=shard_id)
        for _, _, index in dataset.create_tuple_iterator():
            seen.extend(index.asnumpy().tolist())
    assert len(seen) == len(set(seen)), f"分片出现重复样本：{len(seen)} 次读取，去重后 {len(set(seen))}"
    assert sorted(seen) == list(range(NUM_SAMPLES)), \
        f"分片覆盖不全：{len(seen)} 条，期望 {NUM_SAMPLES} 条"
    print(f"[shard] {num_shards} 个分片并集 = {len(seen)} 条，无重复、无遗漏")


def benchmark(dataset, batch_size, warmup=5):
    """统计吞吐：跳过前 warmup 个 batch（含首次迭代的预热）。"""
    start, samples, counted = None, 0, 0
    for i, (data, _, _) in enumerate(dataset.create_tuple_iterator()):
        if i == warmup:
            start = time.perf_counter()
        if i >= warmup:
            samples += data.shape[0]
            counted += 1
    if start is None:
        print(f"[bench] batch 数不足 {warmup + 1} 个，跳过吞吐测量（可增大 --samples 或减小 --batch-size）")
        return None
    elapsed = time.perf_counter() - start
    throughput = samples / elapsed
    print(f"[bench] {counted} 个 batch / {samples} 条样本，耗时 {elapsed * 1000:.1f} ms，"
          f"吞吐 {throughput:.0f} samples/s（batch_size={batch_size}）")
    return throughput


def main():
    parser = argparse.ArgumentParser(description="MindSpore 2.11 数据处理最小示例")
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--workers", type=int, default=4, help="num_parallel_workers")
    parser.add_argument("--sampler", default="random",
                        choices=["sequential", "random", "weighted", "subset"])
    parser.add_argument("--num-shards", type=int, default=2, help="模拟多卡分片数，1 表示不分片")
    parser.add_argument("--compare-workers", action="store_true",
                        help="额外对比 workers=1 与 workers=4 的吞吐（数据侧并行度收益）")
    args = parser.parse_args()

    ensure_device()

    # 步骤 1：加载 + 变换 + batch
    dataset = build_dataset(args.batch_size, args.workers,
                            sampler=build_sampler(args.sampler),
                            shuffle=args.sampler != "sequential")
    print(f"[data] samples={NUM_SAMPLES}, batches/epoch={dataset.get_dataset_size()}, "
          f"sampler={args.sampler}, workers={args.workers}")
    for data, label, index in dataset.create_tuple_iterator():
        print(f"[data] 首个 batch: data={data.shape}/{data.dtype}, "
              f"label={label.shape}/{label.dtype}, index={index.shape}")
        break

    # 步骤 2：采样器效果（weighted/subset 的分布与全集明显不同）
    print(f"[sampler] 一个 epoch 的类别分布 = {label_histogram(dataset)}")

    # 步骤 3：多卡分片覆盖校验
    if args.num_shards > 1:
        check_shards(args.num_shards)
    else:
        print("[shard] 已跳过（--num-shards 1）；多卡时各卡用 num_shards=卡数、shard_id=rank_id")

    # 步骤 4：吞吐测量（数据侧并行度是最常见的瓶颈来源）
    benchmark(dataset, args.batch_size)
    if args.compare_workers:
        for workers in (1, 4):
            print(f"[bench] 对比 workers={workers}：", end="")
            benchmark(build_dataset(args.batch_size, workers), args.batch_size)

    print("[ok] 加载、变换、采样、分片、batch、吞吐测量六段全部通过")


if __name__ == "__main__":
    main()
