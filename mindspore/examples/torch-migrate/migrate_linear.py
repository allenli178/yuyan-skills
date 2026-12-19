"""MindSpore 2.11 PyTorch 迁移最小示例。

一行运行（CPU 即可跑）：
    python mindspore/examples/torch-migrate/migrate_linear.py

演示迁移验收的三步：
  1) 结构对齐：nn.Linear -> nn.Dense 的参数名/形状映射
  2) 逐层 + 单步对齐：同一份输入下前向 logits 与 loss 和 numpy 参照实现 allclose
     （装了 torch 时会额外与 torch.nn 对拍，未装则自动跳过并提示安装命令）
  3) 权重对齐：torch 风格 state_dict（layers.0.weight 这类序号命名）-> ckpt -> load_param_into_net 无残留
最后打印迁移最高频的语义差异清单。
"""

import argparse
import sys

import numpy as np

try:
    import mindspore as ms
    from mindspore import nn, ops
except Exception as exc:  # 覆盖 ImportError 与 libhccl.so/libascendcl.so 之类的 OSError
    sys.exit(
        "无法导入 MindSpore，请先确认环境：\n"
        "  1) 安装：pip install mindspore==2.11.0 \\\n"
        "       -i https://repo.mindspore.cn/pypi/simple --trusted-host repo.mindspore.cn\n"
        "  2) 昇腾环境先执行：source /usr/local/Ascend/cann/set_env.sh\n"
        "  3) 本示例只需 CPU 版 mindspore；torch 为可选项（用于对拍）\n"
        f"原始错误：{exc}"
    )

IN_DIM, HIDDEN_DIM, NUM_CLASSES = 8, 16, 3
BATCH = 8

# torch 风格键名 -> MindSpore 参数名（顺序索引命名是最常见的差异来源）
NAME_MAP = {
    "layers.0.weight": "fc1.weight",
    "layers.0.bias": "fc1.bias",
    "layers.2.weight": "fc2.weight",
    "layers.2.bias": "fc2.bias",
}

SEMANTIC_CHECKLIST = [
    ("前向方法", "forward", "construct", "不改名不生效"),
    ("线性层", "nn.Linear(in, out)", "nn.Dense(in, out)", "权重形状同为 (out, in)，无需转置"),
    ("BatchNorm 动量", "momentum=0.1（新统计量占比）", "momentum=0.9（旧统计量保留比例）", "显式写 momentum=1-torch_momentum"),
    ("Conv2d padding", "padding=0", "pad_mode='same' 为默认", "显式写 pad_mode='pad', padding=p"),
    ("Dropout", "p=0.1", "p=0.1（2.11 已支持 p）", "旧代码 keep_prob=0.9 等价 p=0.1"),
    ("维度参数名", "dim", "多数算子用 axis", "mint 侧仍按 dim"),
    ("梯度清零", "optimizer.zero_grad()", "不需要", "反向一次即清"),
    ("截断梯度", "x.detach()", "ops.stop_gradient(x)", "图模式不支持原地改写"),
    ("训练/推理切换", "model.train()/eval()", "net.set_train(True/False)", "影响 BN/Dropout"),
    ("设备迁移", "model.to('cuda')", "ms.set_device('Ascend', 0)", "没有显式 .to(device)"),
    ("优化器参数名", "lr", "learning_rate", "nn.Adam(params, learning_rate=...)"),
    ("随机种子", "torch.manual_seed", "ms.set_seed", "两边随机序列不同，不可逐位对比"),
]


class Net(nn.Cell):
    """两个 Linear + ReLU 的最小分类网络（nn 路线）。"""

    def __init__(self):
        super().__init__()
        self.fc1 = nn.Dense(IN_DIM, HIDDEN_DIM)
        self.fc2 = nn.Dense(HIDDEN_DIM, NUM_CLASSES)

    def construct(self, x):
        return self.fc2(ops.relu(self.fc1(x)))


def ensure_device(prefer=None):
    """默认按 Ascend -> GPU -> CPU 尝试；示例只需 CPU 也能验证全部检查项。"""
    for target in ([prefer] if prefer else ["Ascend", "GPU", "CPU"]):
        try:
            ms.set_device(target)
        except Exception:  # 该后端不可用
            continue
        print(f"[env] device_target = {target}")
        return target
    print("[env] 未能显式指定设备，沿用默认后端")
    return None


def numpy_forward(params, x):
    """numpy 参照实现：Dense 权重形状为 (out, in)，等价 x @ W.T + b。"""
    h = np.maximum(x @ params["fc1.weight"].T + params["fc1.bias"], 0.0)
    return h @ params["fc2.weight"].T + params["fc2.bias"]


def numpy_cross_entropy(logits, label):
    """numpy 参照的交叉熵（按样本求均值），用于单步 loss 对齐。"""
    shifted = logits - logits.max(axis=1, keepdims=True)
    log_prob = shifted - np.log(np.exp(shifted).sum(axis=1, keepdims=True))
    return float(-log_prob[np.arange(len(label)), label].mean())


def check_structure(net):
    """结构对齐：逐个参数打印 torch 侧键名与 MindSpore 侧键名/形状。"""
    params = net.parameters_dict()
    print("[struct] torch 键名 -> MindSpore 键名 / 形状")
    for torch_name, ms_name in NAME_MAP.items():
        print(f"         {torch_name:18s} -> {ms_name:12s} {tuple(params[ms_name].shape)}")
    assert set(NAME_MAP.values()) == set(params.keys()), "参数名映射与网络参数不一一对应"


def check_forward(net, x_np, label_np):
    """逐层对齐：MindSpore 前向 logits 与 numpy 参照 allclose。"""
    params = {k: v.asnumpy() for k, v in net.parameters_dict().items()}
    ms_logits = net(ms.Tensor(x_np)).asnumpy()
    ref_logits = numpy_forward(params, x_np)
    np.testing.assert_allclose(ms_logits, ref_logits, rtol=1e-5, atol=1e-5)
    print(f"[fwd] logits {ms_logits.shape} 与 numpy 参照 allclose 通过（atol=1e-5）")

    # 单步 loss 对齐：同一 batch、同一权重
    loss_fn = nn.CrossEntropyLoss()
    loss_ms = float(loss_fn(ms.Tensor(ms_logits), ms.Tensor(label_np)).asnumpy())
    loss_ref = numpy_cross_entropy(ref_logits, label_np)
    rel = abs(loss_ms - loss_ref) / max(abs(loss_ref), 1e-12)
    assert rel < 1e-3, f"单步 loss 相对误差过大：ms={loss_ms:.6f} ref={loss_ref:.6f}"
    print(f"[loss] ms={loss_ms:.6f} numpy={loss_ref:.6f} 相对误差={rel:.2e}（<1e-3）")
    return ms_logits


def check_torch(ms_params, x_np, label_np, ms_logits):
    """可选：装了 torch 就与 torch.nn 对拍，证明 '逐层对齐' 的目标形态。"""
    try:
        import torch
    except Exception:
        print("[torch] 未安装，跳过与 PyTorch 的对拍；需要时执行：pip install torch")
        return
    model = torch.nn.Sequential(
        torch.nn.Linear(IN_DIM, HIDDEN_DIM),
        torch.nn.ReLU(),
        torch.nn.Linear(HIDDEN_DIM, NUM_CLASSES),
    )
    state_dict = {
        "0.weight": torch.tensor(ms_params["fc1.weight"]),
        "0.bias": torch.tensor(ms_params["fc1.bias"]),
        "2.weight": torch.tensor(ms_params["fc2.weight"]),
        "2.bias": torch.tensor(ms_params["fc2.bias"]),
    }
    model.load_state_dict(state_dict)
    model.eval()
    with torch.no_grad():
        torch_logits = model(torch.tensor(x_np)).numpy()
    np.testing.assert_allclose(ms_logits, torch_logits, rtol=1e-5, atol=1e-5)
    loss = torch.nn.CrossEntropyLoss()(torch.tensor(torch_logits), torch.tensor(label_np)).item()
    print(f"[torch] logits allclose 通过；torch loss={loss:.6f}（与 MindSpore 单步 loss 对齐）")


def check_weights(net, params):
    """权重对齐：torch 风格 state_dict -> 改名 -> ckpt -> load_param_into_net。"""
    torch_style = {
        "layers.0.weight": params["fc1.weight"],
        "layers.0.bias": params["fc1.bias"],
        "layers.2.weight": params["fc2.weight"],
        "layers.2.bias": params["fc2.bias"],
    }
    new_params = [{"name": NAME_MAP[k], "data": ms.Tensor(v)} for k, v in torch_style.items()]
    ckpt = "migrate_linear.ckpt"
    ms.save_checkpoint(new_params, ckpt)
    param_dict = ms.load_checkpoint(ckpt)
    not_loaded, not_in_ckpt = ms.load_param_into_net(net, param_dict)
    assert not not_loaded and not not_in_ckpt, (not_loaded, not_in_ckpt)
    print(f"[ckpt] {ckpt} 回灌成功：not_loaded={not_loaded}, not_in_ckpt={not_in_ckpt}")


def print_checklist():
    print("[diff] 迁移时必须逐项确认的语义差异")
    for item, torch_side, ms_side, action in SEMANTIC_CHECKLIST:
        print(f"       {item:12s} torch: {torch_side:28s} ms: {ms_side:26s} -> {action}")


def main():
    parser = argparse.ArgumentParser(description="MindSpore 2.11 PyTorch 迁移最小示例")
    parser.add_argument("--device", default=None, choices=["Ascend", "GPU", "CPU"],
                        help="强制指定 device_target；缺省按 Ascend->GPU->CPU 降级")
    parser.add_argument("--no-torch", action="store_true", help="即使装了 torch 也跳过对拍")
    args = parser.parse_args()

    ensure_device(args.device)
    # 推理/对齐阶段不需要图编译，PyNative 下逐层对齐更容易定位问题
    ms.set_context(mode=ms.PYNATIVE_MODE)
    ms.set_seed(0)

    rng = np.random.RandomState(0)
    x_np = rng.randn(BATCH, IN_DIM).astype(np.float32)
    label_np = rng.randint(0, NUM_CLASSES, size=BATCH).astype(np.int32)

    net = Net()
    params = {k: v.asnumpy() for k, v in net.parameters_dict().items()}

    check_structure(net)
    ms_logits = check_forward(net, x_np, label_np)
    if not args.no_torch:
        check_torch(params, x_np, label_np, ms_logits)
    check_weights(net, params)
    print_checklist()

    print("[ok] 结构、逐层、单步 loss、权重回灌四段全部通过")
    print("[next] 迁移完成后再按 performance-tuning 技能做图模式/混合精度/多卡，"
          "顺序见 mindspore/SKILL.md 场景 A")


if __name__ == "__main__":
    main()
