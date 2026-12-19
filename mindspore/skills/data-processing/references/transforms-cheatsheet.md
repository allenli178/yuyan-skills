# 常用数据变换速查（vision / text / audio）

> 所属子技能：[data-processing](../SKILL.md)。给"该用哪个变换"的快速检索；参数全集与默认值以 `mindspore.dataset.vision` / `text` / `audio` API 索引页为准。

## 1. 图像（`mindspore.dataset.vision`）

| 变换 | 典型写法 | 用途 |
|---|---|---|
| `Decode` | `vision.Decode()` | 把 JPEG/PNG 等编码字节解码成 HWC uint8 数组，读图第一步 |
| `Resize` | `vision.Resize((224, 224))` | 统一分辨率；插值方式由 `interpolation` 控制 |
| `CenterCrop` | `vision.CenterCrop(224)` | 推理/验证阶段中心裁剪，不引入随机性 |
| `RandomCrop` | `vision.RandomCrop(224, padding=4)` | 训练期随机裁剪 + 平移增强 |
| `RandomResizedCrop` | `vision.RandomResizedCrop((224, 224), scale=(0.08, 1.0))` | 随机面积/长宽比裁剪再缩放，分类任务主力增强 |
| `RandomHorizontalFlip` | `vision.RandomHorizontalFlip(prob=0.5)` | 水平翻转；分类常用，检测/分割需同步翻转标注 |
| `RandomRotation` | `vision.RandomRotation(degrees=15)` | 小角度旋转，提升对姿态变化的鲁棒性 |
| `RandomColorAdjust` / `ColorJitter` | `vision.RandomColorAdjust(brightness=0.4, contrast=0.4)` | 亮度/对比度/饱和度/色相扰动，缓解色彩过拟合 |
| `Rescale` + `Normalize` | `vision.Rescale(1/255.0, 0.0)`、`vision.Normalize(mean, std)` | 归一化：先缩放到 [0,1] 再按数据集均值方差标准化 |
| `HWC2CHW` / `ToTensor` | `vision.HWC2CHW()` | 通道前置，匹配 `Conv2d` 的 NCHW 输入 |
| `RandomErasing` | `vision.RandomErasing(probability=0.5, scale=(0.02, 0.33))` | 随机遮挡一块区域，提升抗遮挡能力（Norm 之后用） |
| `MixUp` | `vision.MixUp(batch_size=32, alpha=0.2)` | batch 级混样增强，作用于 `batch` 之后 |

## 2. 文本（`mindspore.dataset.text`）

| 变换 | 典型写法 | 用途 |
|---|---|---|
| `WhitespaceTokenizer` | `text.WhitespaceTokenizer()` | 按空白切词，英文/代码类文本的基线分词 |
| `BasicTokenizer` | `text.BasicTokenizer(lower_case=True)` | 标点切分 + 可选小写，BERT 风格预处理第一步 |
| `WordpieceTokenizer` | `text.WordpieceTokenizer(vocab=vocab, max_bytes_per_token=100)` | 按词表做子词切分，处理未登录词（OOV） |
| `JiebaTokenizer` | `text.JiebaTokenizer()` | 中文分词，需安装 jieba |
| `Lookup` | `text.Lookup(vocab=vocab, unknown_token="<unk>")` | 词 → id 映射，输出定长 int 序列供 `Embedding` 使用 |
| `Vocab.from_dataset` / `from_file` | `text.Vocab.from_dataset(dataset, columns=["text"])` | 从数据或词表文件构建词表对象 |
| `CaseFold` | `text.CaseFold()` | 统一大小写（比 `lower()` 更彻底） |
| `NormalizeUTF8` | `text.NormalizeUTF8(normalize_form="NFKC")` | Unicode 归一化，消除全角/兼容字符差异 |
| `RegexReplace` | `text.RegexReplace(pattern, replace)` | 正则清洗（去 HTML 标签、连续空白等） |
| `TruncateSequencePair` | `text.TruncateSequencePair(max_length=512)` | 成对序列（src/tgt）总长截断，控制显存 |
| `SlidingWindow` | `text.SlidingWindow(width=5, stride=1)` | 长文本滑窗切段，生成重叠样本 |
| `ToVoid` | `text.ToVoid()` | 丢弃中间列，只把需要的列交给网络 |

## 3. 音频（`mindspore.dataset.audio`）

| 变换 | 典型写法 | 用途 |
|---|---|---|
| `Resample` | `audio.Resample(orig_freq=48000, new_freq=16000)` | 统一采样率，跨数据集混训必做 |
| `Spectrogram` | `audio.Spectrogram(n_fft=400, win_length=400, hop_length=160)` | 短时傅里叶变换得到线性频谱图 |
| `MelSpectrogram` | `audio.MelSpectrogram(sample_rate=16000, n_fft=400, n_mels=80)` | 梅尔频谱，语音识别/音频分类最常用特征 |
| `MFCC` | `audio.MFCC(sample_rate=16000, n_mfcc=40)` | 梅尔倒谱系数，轻量声学特征 |
| `Dct` | `audio.Dct(n_mfcc=40)` | 对梅尔频谱做 DCT 得到倒谱系数（自定义 MFCC 流程时用） |
| `AmplitudeToDB` | `audio.AmplitudeToDB(stype="power")` | 幅度转分贝，压缩动态范围，稳定训练 |
| `ComputeDeltas` | `audio.ComputeDeltas()` | 计算一阶/二阶差分，补充时序动态特征 |
| `FrequencyMasking` / `TimeMasking` | `audio.FrequencyMasking(freq_mask_param=20)` | SpecAugment 频域/时域遮挡，音频版"随机擦除" |
| `InvertSpectrogram` | `audio.InvertSpectrogram()` | 频谱反变换回波形，用于重建/校验 |
| `Vol` | `audio.Vol(linear=2.0)` | 线性调整音量，做幅度增强 |

## 4. 通用与组合（`mindspore.dataset.transforms`）

| 变换 | 用途 |
|---|---|
| `Compose([...])` | 把一组操作打包，一次 `map` 内顺序执行 |
| `TypeCast(dtype)` | 转换列数据类型（如 `label` 转 `ms.int32`） |
| `OneHot(num_classes)` | 标签转 one-hot |
| `RandomApply([...], prob=0.5)` | 以概率整体执行一组操作 |
| `RandomChoice([...])` | 从候选操作里等概率选一个执行 |
| `RandomSelectSubpolicy([...])` | 按预置子策略组合增强（AutoAugment 风格） |

## 5. 三段典型组合模板

```python
import mindspore as ms
from mindspore.dataset import vision, text, audio, transforms

# 图像分类（训练）
train_vision = vision.Compose([
    vision.Decode(),
    vision.RandomResizedCrop((224, 224)),
    vision.RandomHorizontalFlip(),
    vision.Rescale(1.0 / 255.0, 0.0),
    vision.Normalize(mean=(0.485, 0.456, 0.406), std=(0.229, 0.224, 0.225)),
    vision.HWC2CHW(),
])

# 文本分类（BERT 风格）
nlp_ops = [
    text.BasicTokenizer(lower_case=True),
    text.WordpieceTokenizer(vocab=vocab),
    text.Lookup(vocab=vocab, unknown_token="<unk>"),
    text.TruncateSequencePair(max_length=512),
]

# 语音识别（特征提取）
audio_ops = [
    audio.Resample(orig_freq=48000, new_freq=16000),
    audio.MelSpectrogram(sample_rate=16000, n_fft=400, n_mels=80),
    audio.AmplitudeToDB(stype="power"),
    audio.FrequencyMasking(freq_mask_param=20),
    audio.TimeMasking(time_mask_param=10),
]

dataset = dataset.map(operations=train_vision, input_columns="image", num_parallel_workers=8)
dataset = dataset.map(operations=transforms.TypeCast(ms.int32), input_columns="label")
```

## 6. 使用要点

1. **顺序不能乱**：`Decode → 几何变换 → Rescale → Normalize → HWC2CHW`；`RandomErasing` 放在归一化之后。
2. **随机增强只在训练集上挂**，验证/推理用确定性的 `Resize` + `CenterCrop`。
3. **`MixUp` 是 batch 级**，必须放在 `dataset.batch()` 之后，且标签会变成软标签（损失函数需匹配）。
4. **文本列宽不一时**先 `TruncateSequencePair` / 滑窗，再 `batch`，否则会因形状不一致触发重编译。
5. **音频链路的采样率要统一**，`Resample` 放在最前面，避免后续特征参数错配。
6. 同一组操作尽量放进一个 `Compose`，一次 `map` 完成，减少多次 `map` 的队列开销。

> ⚠️ 待核实：本文档只列高频变换与典型用法，各变换的完整参数、默认值与可用平台未逐条核对，使用前请查对应 API 页（doc-sources #39）。
