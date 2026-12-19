"""MindSpore 2.11 最小可运行训练示例。

一行运行：
    python mindspore/examples/quickstart-train/train.py

设备选择：默认按 Ascend -> GPU -> CPU 顺序自动尝试，可用 --device 强制指定。
没有昇腾环境时无需改代码，会自动降级到 CPU（数据为合成数据，CPU 上也能在秒级跑完）。
"""

import argparse
import sys

try:
    import mindspore as ms
    from mindspore import nn
except Exception as exc:  # 覆盖 ImportError 与 libhccl.so/libascendcl.so 之类的 OSError
    sys.exit(
        "无法导入 MindSpore，请先确认环境：\n"
        "  1) 安装：pip install mindspore==2.11.0 \\\n"
        "       -i https://repo.mindspore.cn/pypi/simple --trusted-host repo.mindspore.cn\n"
        "  2) 昇腾环境先执行：source /usr/local/Ascend/cann/set_env.sh\n"
        "  3) 仅想验证代码：装 CPU 版 mindspore 即可（本示例不依赖 NPU）\n"
        f"原始错误：{exc}"
    )

from dataset import create_dataset


class MLP(nn.Cell):
    """两层全连接分类网络。"""

    def __init__(self, num_features, num_classes):
        super().__init__()
        self.net = nn.SequentialCell(
            nn.Dense(num_features, 128),
            nn.ReLU(),
            nn.Dense(128, num_classes),
        )

    def construct(self, x):
        return self.net(x)


def select_device(prefer=None):
    """按 Ascend -> GPU -> CPU 顺序选择可用设备，返回实际使用的 device_target。"""
    candidates = [prefer] if prefer else ["Ascend", "GPU", "CPU"]
    errors = []
    for target in candidates:
        try:
            ms.set_device(target)
        except Exception as exc:  # 该后端不可用
            errors.append(f"  {target}: {exc}")
            continue
        print(f"[env] device_target = {target}")
        return target
    raise RuntimeError("没有可用设备：\n" + "\n".join(errors))


def evaluate(net, dataset):
    """返回验证集准确率。"""
    net.set_train(False)
    correct, total = 0, 0
    for data, label in dataset.create_tuple_iterator():
        pred = net(data).asnumpy().argmax(axis=1)
        correct += int((pred == label.asnumpy()).sum())
        total += len(pred)
    net.set_train(True)
    return correct / total if total else 0.0


def main():
    parser = argparse.ArgumentParser(description="MindSpore 2.11 最小训练示例")
    parser.add_argument("--device", default=None, choices=["Ascend", "GPU", "CPU"],
                        help="强制指定 device_target；缺省则自动按 Ascend->GPU->CPU 降级")
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=1e-3)
    args = parser.parse_args()

    select_device(args.device)
    ms.set_context(mode=ms.GRAPH_MODE)   # 仅 mode 仍走 set_context，其余见 environment-and-versions.md 第 4 节
    ms.set_seed(0)

    train_ds, num_features, num_classes = create_dataset("train", batch_size=args.batch_size)
    val_ds, _, _ = create_dataset("val", batch_size=args.batch_size)

    net = MLP(num_features, num_classes)
    loss_fn = nn.CrossEntropyLoss()
    optimizer = nn.Adam(net.trainable_params(), learning_rate=args.lr)

    def forward_fn(data, label):
        return loss_fn(net(data), label)

    grad_fn = ms.value_and_grad(forward_fn, None, optimizer.parameters)

    @ms.jit(jit_level="O0")
    def train_step(data, label):
        loss, grads = grad_fn(data, label)
        optimizer(grads)          # MindSpore 不需要手动 zero_grad
        return loss

    print(f"[run] train batches/epoch = {train_ds.get_dataset_size()}")
    first_loss, last_loss = None, None
    for epoch in range(args.epochs):
        losses = []
        for data, label in train_ds.create_tuple_iterator():
            losses.append(float(train_step(data, label).asnumpy()))
        epoch_loss = sum(losses) / len(losses)
        first_loss = epoch_loss if first_loss is None else first_loss
        last_loss = epoch_loss
        print(f"[train] epoch {epoch + 1}/{args.epochs} loss = {epoch_loss:.4f}")

    acc = evaluate(net, val_ds)
    print(f"[eval] val acc = {acc:.4f}")

    ckpt = "quickstart.ckpt"
    ms.save_checkpoint(net, ckpt)
    param_dict = ms.load_checkpoint(ckpt)
    not_loaded, not_in_ckpt = ms.load_param_into_net(net, param_dict)
    print(f"[ckpt] saved {ckpt}; not_loaded={not_loaded}, not_in_ckpt={not_in_ckpt}")

    # 验证：loss 有下降、准确率达标、ckpt 能完整回灌
    assert not_loaded == [] and not_in_ckpt == [], "ckpt 与网络参数不匹配"
    assert last_loss < first_loss, f"loss 未下降：{first_loss:.4f} -> {last_loss:.4f}"
    assert acc >= 0.7, f"验证准确率过低：{acc:.4f}"
    print("[ok] 环境、训练、评估、ckpt 读写四段全部通过")


if __name__ == "__main__":
    main()
