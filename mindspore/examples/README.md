# MindSpore 技能包示例

本目录只放**能独立跑通**的最小工程，用于验证技能包里的写法在真实环境可用。与 `fastmcp-mcp-builder/examples/` 的定位一致：每个子目录自带依赖清单与运行命令。

## 目录

| 示例 | 覆盖内容 | 运行命令 |
|---|---|---|
| [quickstart-train](./quickstart-train/) | 2.11 上下文写法（`set_device` + `ms.jit`）、`GeneratorDataset` 数据管道、`value_and_grad` 训练闭环、评估、ckpt 保存与回灌 | `python mindspore/examples/quickstart-train/train.py` |

## 环境要求

- Python 3.10-3.12
- MindSpore **2.11.0**（CPU / GPU / Ascend 均可；Ascend 需先装配套 CANN 9.0.x/9.1.x/9.2.x）
- 示例数据为**合成高斯团簇**，不下载任何数据集，CPU 上秒级跑完

安装依赖（CPU 场景最省事）：

```bash
cd mindspore/examples/quickstart-train
pip install -r requirements.txt -i https://repo.mindspore.cn/pypi/simple --trusted-host repo.mindspore.cn
```

## 设备选择与降级路径

`train.py` 默认按 **Ascend → GPU → CPU** 顺序尝试 `ms.set_device()`：

```bash
python train.py                    # 自动选择，缺昇腾时降级 CPU
python train.py --device CPU       # 强制 CPU（无 NPU/GPU 的机器推荐）
python train.py --device Ascend    # 强制昇腾，不可用时报错并打印原因
```

没有昇腾环境时不需要改代码，会自动落到 CPU；如果连 `import mindspore` 都失败，脚本会直接给出三条提示（安装命令、`source set_env.sh`、改用 CPU 版）。

## 预期输出

```text
[env] device_target = CPU
[run] train batches/epoch = 15
[train] epoch 1/5 loss = 1.2345
...
[eval] val acc = 0.9xxx
[ckpt] saved quickstart.ckpt; not_loaded=[], not_in_ckpt=[]
[ok] 环境、训练、评估、ckpt 读写四段全部通过
```

脚本末尾有三条断言：ckpt 能完整回灌、loss 下降、验证准确率 ≥ 0.7。任一条不满足都会以非零码退出，可直接当作冒烟测试。

## 常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| `ImportError: libhccl.so: cannot open shared object file` | 装了昇腾版 MindSpore 但没加载 CANN 环境 | `source /usr/local/Ascend/cann/set_env.sh` 后重试；或改装 CPU 版 |
| 自动选择落到 CPU、想用 NPU | 昇腾不可用（驱动/CANN/设备占用） | 用 `--device Ascend` 强制指定，看具体报错 |
| `RuntimeError: ... device id` | 卡被其它进程占用 | 换 `--device CPU` 验证代码，再排查设备占用 |
| 训练很慢 | 用的是 CPU 且 `epochs` 较大 | 示例默认 5 epoch、480 条样本，正常应在秒级完成 |

更多环境问题见 [environment-and-versions.md](../references/environment-and-versions.md)。
