"""合成数据管道：无需下载任何数据集即可跑通，用于验证环境与训练链路。

数据为 4 类高斯团簇（64 维特征），训练集 480 条、验证集 32 条，
均由固定随机种子生成，保证每次运行结果可复现。
"""

import numpy as np

import mindspore.dataset as ds

NUM_FEATURES = 64
NUM_CLASSES = 4
SPLIT_SIZES = {"train": 480, "val": 32}
SEED = 0


class SyntheticBlobs:
    """可随机访问的数据集对象（实现 __getitem__ / __len__）。"""

    def __init__(self, num_samples, num_features, num_classes, seed):
        rng = np.random.RandomState(seed)
        centers = (rng.randn(num_classes, num_features) * 2.0).astype(np.float32)
        labels = rng.randint(0, num_classes, size=num_samples)
        noise = rng.randn(num_samples, num_features).astype(np.float32)
        self._data = centers[labels] + noise
        self._label = labels.astype(np.int32)

    def __getitem__(self, index):
        return self._data[index], self._label[index]

    def __len__(self):
        return len(self._label)


def create_dataset(split="train", batch_size=32, num_parallel_workers=2):
    """构建训练/验证数据集，返回 (dataset, num_features, num_classes)。"""
    if split not in SPLIT_SIZES:
        raise ValueError(f"split 只能是 {list(SPLIT_SIZES)}，收到 {split}")

    num_samples = SPLIT_SIZES[split]
    if num_samples % batch_size != 0:
        raise ValueError(f"{split} 的样本数 {num_samples} 必须能被 batch_size {batch_size} 整除")

    source = SyntheticBlobs(num_samples, NUM_FEATURES, NUM_CLASSES,
                            seed=SEED + (0 if split == "train" else 1))
    dataset = ds.GeneratorDataset(
        source=source,
        column_names=["data", "label"],
        shuffle=(split == "train"),
        num_parallel_workers=num_parallel_workers,
        python_multiprocessing=False,   # 示例用线程模式，避免容器内多进程 fork 问题
    )
    dataset = dataset.batch(batch_size, drop_remainder=True)
    return dataset, NUM_FEATURES, NUM_CLASSES


if __name__ == "__main__":
    train_ds, num_features, num_classes = create_dataset("train")
    val_ds, _, _ = create_dataset("val", batch_size=32)
    print(f"num_features={num_features}, num_classes={num_classes}")
    print(f"train batches={train_ds.get_dataset_size()}, val batches={val_ds.get_dataset_size()}")
    for data, label in train_ds.create_tuple_iterator():
        print("batch:", data.shape, data.dtype, label.shape, label.dtype)
        break
