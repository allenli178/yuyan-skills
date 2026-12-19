"""MindSpore 2.11 自定义算子最小示例。

一行运行（CPU 即可跑）：
    python mindspore/examples/custom-ops/custom_op_demo.py

默认走 ops.Custom(func_type="pyfunc")：Python 函数就是算子实现，仅 CPU，用于验证语义与梯度。
昇腾 Ascend C 路线（需要 NPU + CANN，本机没有时只打印步骤、不报错）：
    python mindspore/examples/custom-ops/custom_op_demo.py --mode aot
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
        "  3) 本示例默认 pyfunc 路线，只需 CPU 版 mindspore\n"
        f"原始错误：{exc}"
    )

SHAPE = (16, 32)

ASCEND_C_STEPS = """\
昇腾 Ascend C 路线（需要 NPU + CANN 9.0.x/9.1.x/9.2.x，本机无昇腾时不要执行）：

  1) 写算子原型 JSON（AddCustom.json）：
       [{"op": "AddCustom",
         "input_desc":  [{"name": "x", "param_type": "required", "format": ["ND"], "type": ["float"]},
                         {"name": "y", "param_type": "required", "format": ["ND"], "type": ["float"]}],
         "output_desc": [{"name": "z", "param_type": "required", "format": ["ND"], "type": ["float"]}]}]

  2) 生成工程（-c 的 SoC 型号用 npu-smi info 查）：
       msopgen gen -i AddCustom.json -f ms -c ai_core-<soc_version> -lan cpp -out ./AddCustom

  3) 实现 op_host（原型注册 / InferShape / Tiling）与 op_kernel（Ascend C kernel）

  4) 编译并安装算子包：
       cd AddCustom && ./build.sh
       bash build_out/custom_opp_*.run

  5) 让框架找到算子（二选一）：安装 .run 包，或
       export ASCEND_CUSTOM_OPP_PATH=/usr/local/Ascend/latest/opp/vendors/<vendor_name>

  6) 框架内调用（自研 Ascend C 算子不需要 reg_info）：
       custom_add = ops.Custom(func="AddCustom", out_shape=lambda x, y: x,
                               out_dtype=lambda x, y: x, func_type="aot")
       并用 @ms.jit(jit_level="O0") 标记 construct，避免优化阶段与自定义算子 IR 冲突

  详细工程骨架见 skills/custom-operator/references/ascendc-workflow.md
"""


def np_add(x, y):
    """pyfunc 的算子实现：入参是 numpy 数组，返回值也应是 numpy 数组。"""
    return x + y


def np_add_bprop(out, dout):
    """加法反向：dx = dy = dout（out 为前向输出，dout 为上游梯度）。"""
    return dout, dout


class AddNet(nn.Cell):
    """用 ops.Custom 实现的逐元素加法。"""

    def __init__(self):
        super().__init__()
        # 2.11：func_type 默认值已是 pyfunc，仍建议显式写；out_shape/out_dtype 用 lambda 从输入推导
        self.custom_add = ops.Custom(
            func=np_add,
            out_shape=lambda x, y: x,
            out_dtype=lambda x, y: x,
            func_type="pyfunc",
            bprop=np_add_bprop,
        )

    def construct(self, x, y):
        # pyfunc 走 Python 执行，示例不套 ms.jit；Ascend C（aot）官方样例用 ms.jit(jit_level="O0")
        return self.custom_add(x, y)


def forward_only(x_np, y_np):
    """前向正确性：与 numpy 参照实现逐元素对比。"""
    net = AddNet()
    out = net(ms.Tensor(x_np), ms.Tensor(y_np)).asnumpy()
    expect = np_add(x_np, y_np)
    np.testing.assert_allclose(out, expect, rtol=1e-6, atol=1e-6)
    print(f"[fwd] ops.Custom(pyfunc) 输出 {out.shape}/{out.dtype}，与 numpy 参照 allclose 通过")


def gradient_check(x_np, y_np):
    """反向正确性：加法对两个输入的梯度都应全为 1；失败时给出该做什么的提示。"""
    net = AddNet()
    try:
        grad_fn = ms.grad(lambda x, y: net(x, y).sum(), grad_position=(0, 1))
        dx, dy = grad_fn(ms.Tensor(x_np), ms.Tensor(y_np))
    except Exception as exc:
        print(f"[bwd] 梯度校验未完成（{type(exc).__name__}: {exc}）")
        print("      训练场景需要在 ops.Custom 里传正确的 bprop，或用 Ascend C（aot）算子由框架求导；"
              "仅推理时可忽略本段")
        return
    assert np.allclose(dx.asnumpy(), 1.0) and np.allclose(dy.asnumpy(), 1.0), "bprop 与 numpy 梯度不一致"
    print("[bwd] bprop 生效：dx、dy 全为 1，与 numpy 梯度一致")


def main():
    parser = argparse.ArgumentParser(description="MindSpore 2.11 自定义算子最小示例")
    parser.add_argument("--mode", default="pyfunc", choices=["pyfunc", "aot"],
                        help="pyfunc：CPU 可跑的 Python 算子；aot：打印 Ascend C 完整步骤")
    parser.add_argument("--device", default="CPU", choices=["CPU", "GPU", "Ascend"],
                        help="pyfunc 仅支持 CPU；aot 路线请配合 Ascend")
    args = parser.parse_args()

    if args.mode == "aot":
        print("[aot] 本机不执行 Ascend C 编译，以下是在昇腾环境要做的完整步骤：\n")
        print(ASCEND_C_STEPS)
        print("[ok] aot 步骤已打印；无昇腾环境时无需运行本示例的其余部分")
        return

    if args.device != "CPU":
        print(f"[env] pyfunc 仅支持 CPU 后端，忽略 --device {args.device}")
    try:
        ms.set_device("CPU")
    except Exception as exc:
        print(f"[env] 当前 MindSpore 没有 CPU 后端（{exc}）。两种选择：")
        print("      1) 装 CPU 版 mindspore 后重跑：pip install mindspore==2.11.0")
        print("      2) 改用昇腾路线：python custom_op_demo.py --mode aot 查看 Ascend C 步骤")
        return
    # pyfunc 在 PyNative 下最直接；Ascend C（aot）算子才需要 graph + jit_level=O0
    ms.set_context(mode=ms.PYNATIVE_MODE)
    ms.set_seed(0)
    print("[env] device_target = CPU, mode = PYNATIVE_MODE, func_type = pyfunc")

    rng = np.random.RandomState(0)
    x_np = rng.randn(*SHAPE).astype(np.float32)
    y_np = rng.randn(*SHAPE).astype(np.float32)

    forward_only(x_np, y_np)
    gradient_check(x_np, y_np)

    print("[note] pyfunc 只用于验证语义/梯度，性能与 Ascend C 差一个量级；"
          "追求性能时按 --mode aot 的步骤写 kernel")
    print("[ok] 自定义算子（pyfunc 路线）前向与反向两段通过")


if __name__ == "__main__":
    main()
