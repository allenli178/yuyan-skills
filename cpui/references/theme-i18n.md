# 主题、字体、动效与国际化（CPUI 0.4.3）

> 所属技能：[cpui](../SKILL.md)（单一技能结构；本文为主题参考文档）。本主题参考负责"界面长什么样、用什么语言显示"。布局间距的结构规则见 [layout](./layout.md)；组件样式链式方法见 [widgets-forms](./widgets-forms.md)。

## 1. 目标

- 用 CPUI 的令牌体系定制外观，而不是散落硬编码颜色：浅色/深色双主题、强调色、字号、圆角、密度、字体与动效。
- 让应用正确显示中文等多语言：内置组件语言（`Locale`）与应用文案（Fluent `t!`）两层分别处理。

## 2. 适用与不适用

**适用**：深浅色与跟随系统、品牌色/灰阶/圆角/紧凑密度、运行时换肤与局部主题、系统/自定义/嵌入字体、字重与 CJK 字形、无障碍文字缩放、动画曲线与关闭动效、内置 Locale 切换、`.ftl` 翻译组织、复数与属性消息、译文完整性测试、日期数字与 RTL 限制说明。

**不适用**：容器布局与尺寸 → [layout](./layout.md)；自绘控件中用 `Painter` 读主题色 → [custom-ui](./custom-ui.md)（本主题参考给出 `p.theme()` 的取色原则）；打包时的字体许可 → [delivery](./delivery.md)。

## 3. 主题工作流

1. **选外观策略**：默认 `Appearance::System` 跟随系统；单一外观用 `Options::theme(t)`；双主题用 `Options::themes(light, dark)`。
2. **从内置主题派生**：优先 `Theme::light()/dark()` + `with_base_color/with_accent/with_font_size/with_radius/compact`，不要从零构造全字段。
3. **界面内取色**：链式设置开始前 `let t = ui.theme();`；颜色混合用 `Color::mix`，保证深色主题下同样协调。
4. **运行时切换**：`ui.set_appearance(..)`、`ui.set_themes(light, dark)`、`ui.set_theme(t)`；所有窗口下一帧生效，颜色在约 `2 × motion` 时长内渐变（尺寸立即变化）。
5. **局部覆盖**：`ui.with_theme(theme, |ui| …)` 只影响闭包子树（含其中菜单/Tooltip），适合紧凑工具条或单个彩色按钮。
6. **持久化**：主题是普通结构体，可用 JSON/TOML 存强调色等少数字段，启动时重建；运行时热更新可按文件 mtime 轮询（`request_repaint_after`）。

```rust
let tune = |t: Theme| {
    t.with_accent(Color::hex(0x16a34a))
        .with_font_size(15.0)
        .with_radius(8.0)
        .compact()
};
cpui::run(
    Options::new("笔记").themes(tune(Theme::light()), tune(Theme::dark())),
    Notes,
)
```

## 4. 关键令牌速查

| 类别 | 令牌 |
|---|---|
| 颜色对 | `background/foreground`、`surface`、`muted/muted_foreground`、`border/border_strong`、`accent/accent_hover/accent_active/accent_foreground`、`secondary/..`、`danger/..`、`success`、`warning`、`ring`、`shadow/scrim`、`tooltip/..`、`selection` |
| 字号 | `font_size`（macOS 13 / 其他 14）、`font_size_sm`（11/12）、`font_size_heading`（17/18）、`font_size_title`（22/24）、`text_scale` |
| 形状/密度 | `radius_sm/radius/radius_lg`、`control_height_sm/control_height/control_height_lg`（24/32/40）、`row_height`（28）、`spacing`、`disabled_opacity`（0.5） |
| 动效 | `motion`（秒，默认 0.12；0 关闭全部）、`motion_effects`（`Scroll/Reorder/Popup/Feedback`） |

- 焦点环统一为 3px `ring`；复选/单选/开关的环只围绕框本身。
- 直接改 `accent` 字段时必须同时设置 `accent_hover/accent_active/ring/selection`；用 `with_accent` 会一次性算好。
- macOS 字号比其他平台小 1px：macOS 刚好放下的布局在 Windows/Linux 可能换行/截断，需在 14px 下复查或用 `with_font_size` 统一。

## 5. 字体与文字缩放要点

- 默认系统字体；追加后备字体：`Options::font(FontSpec::Name("Menlo".into()))` / `FontSpec::Path` / `FontSpec::Bytes` / `FontSpec::Generic(GenericFamily::Serif)`；等宽用 `Options::mono_font(..)`，文字 `.mono()` 选用。
- 完整控制用 `Options::fonts(FontSet { .. })`：`ui`/`mono` 字族、`weights`（界面/等宽基础字重 100–900）、`cjk_language`（`Some("ja")` 等，决定汉字地区字形，缺省跟随系统语言）、`FontSet::add(FontStack::proportional(..))` 得到 `FontKind` 供 `.font(kind)` 与画布 `Font::new(kind, size)` 使用；OpenType 特性通过 `features` 开关（如 `zero`、`ss01`、`liga`/`calt`）。
- 字重：`.font_thin()/.font_light()/.font_normal()/.font_medium()/.font_semibold()/.font_bold()/.font_black()`，任意值 `.font_weight(FontWeight(650))`；字体不足时 CPUI 只加粗不变细。
- 抗锯齿跟随系统（Linux fontconfig/子像素顺序、Windows ClearType），可用 `ui.set_text_antialias(TextAntialias::Subpixel(SubpixelOrder::Rgb)/Grayscale)` 覆盖；透明背景图片上的文字始终灰度。
- 系统文字大小辅助功能自动生效；`Theme::with_text_scale` 缩放主题；`Options::text_scale(TextScale::Fixed(1.0))`/`ui.set_text_scale(..)` 固定；`Options::zoom`/`ui.set_zoom`（0.5–3）整体缩放界面（含间距图标），与文字缩放相乘。

## 6. 动效要点

- 内置过渡由 `theme.motion` 统一控制；浮层淡入淡出时长为 `motion`，展开/折叠与对话框为 `5/3 × motion`。
- 自定义动画：`ui.animate("key", target)` 按主题节奏趋近；`ui.animate_with("key", target, Motion::new(0.18).cubic_bezier(..))` 指定曲线（`linear/ease_in/ease_in_out/cubic_bezier`）。
- 弹簧：`ui.spring_with("key", target, Spring::critically_damped().frequency(30.0))`；拖拽中用 `ui.snap_spring("key", pointer_x)` 接管；稳定前自行 `request_repaint`。
- 分类开关：`theme.with_motion_effect(MotionEffect::Popup, false)`；自定义控件用 `theme.motion_enabled(MotionEffect::Feedback)` 保持一致；`motion = 0` 时所有自定义动画直接跳到目标。

## 7. 国际化两层模型

**第一层：框架自带文案（`Locale`，无需 feature）**

- 内置：`Locale::en()`（默认）、`zh_cn()`、`zh_tw()`、`ja()`、`ko()`；`Options::new("…").locale(Locale::zh_cn())` 启动设置，`ui.set_locale(Locale::ja())` 运行时切换，所有窗口下一帧更新。
- `Locale::for_language("zh-Hant-TW")` 按语言标签匹配，无则 `None`；`Locale::system()` 取系统首选，无匹配回英文——**仅当应用自身文案也跟随系统时才用它**，否则会中英混杂。
- 其他语言从 `Locale::en()` 出发替换 `&'static str` 字段（运行时字符串用 `Box::leak` 转一次），再用 `Translations::locale("de-DE", german)` 注册。

**第二层：应用文案（Fluent，需 `i18n` feature）**

```toml
cpui = { version = "0.4.3", features = ["i18n"] }
```

1. 建 `locales/<语言标签>/app.ftl`，第一种为源语言，缺失消息回退源语言；可按区域拆 `files.ftl`/`settings.ftl`，消息 id 全局不重复。
2. 消息支持 `{ $var }` 变量、CLDR 复数分支（`[0]`/`[one]`/`*[other]`）与 `.attribute`（如 `.tooltip`）。
3. 启动安装：`Translations::new().add("en-US", include_str!("../locales/en-US/app.ftl")).add("zh-CN", include_str!("../locales/zh-CN/app.ftl")).install();`
4. 界面取词：`t!("title")`、`t!("files-selected", count = files)`、`t!("add-file.tooltip")`；无参数消息零分配，可每帧调用。
5. 运行时切换：`ui.set_language("zh-CN")`（选最匹配的已安装语言，框架文案随之切换）；`cpui::i18n::languages()`/`language()` 列出/读取当前语言；切换窗口标题用 `ui.set_title(t!("title"))`。
6. 完整性：`Translations::check()` 返回无法解析的文件、缺失/多余消息、变量不一致列表，写成 `#[test] fn translations_are_complete() { assert_eq!(translations().check(), Vec::<String>::new()); }`。

**注意**：无障碍 `.aria_label(..)`、图片 `.alt(..)`、Tooltip 也要翻译；翻译带变量的整句而不是拼接片段；日期组件跟随 `Locale`（月份名、每周首日、12/24 小时制），`Date` 本身显示为 ISO 8601（`2026-11-27`），数字输入用 `.` 小数点，应用内货币/日期格式自行处理；阿拉伯文/希伯来文在文本内按 RTL 排版，但**布局不镜像**（子元素仍从左到右、图标朝向不变），RTL 镜像在官方路线图上。

## 8. 工作流清单

1. 确认是否需要 `i18n`/`word-break` feature 与要支持的语言。
2. 先定双主题派生函数（accent/字号/圆角/密度），再写界面；界面内一律用 `ui.theme()` 取色。
3. 中文应用启动设置 `Locale::zh_cn()`；有多语言文案时建 `.ftl` 并在 `main` 安装。
4. 提供语言/外观切换入口（`select` 或按钮组），切换后检查标题与所有窗口。
5. `cargo run` 检查：系统深浅色切换、14px 字号下是否截断、Windows/Linux 字体回退、长译文（德语等）是否溢出、RTL 文本混排。
6. 跑 `Translations::check` 测试；截图/快照测试见 [testing](./testing.md)。

## 9. 参考

- 深度参考：[theme-i18n.md](#deep-reference)
- 官方主题指南：<https://cpui.io/zh-cn/guides/theming/>
- 官方国际化指南：<https://cpui.io/zh-cn/guides/i18n/>
- 上游示例：`theme.rs`（外观/强调色/字号/圆角/密度全演示）、`i18n.rs`（Fluent 中英切换，`--features i18n`，已对照 v0.4.3 tag 确认，见 doc-sources 2.5 #4）

---

<a id="deep-reference"></a>
## 附录：主题令牌、字体配置与 Fluent 国际化速查

### 1. 外观与主题装配

| 入口 | 作用 |
|---|---|
| `Appearance::System`（默认）/ `Light` / `Dark` | `Options::appearance(..)` 指定初始外观；标题栏同步 |
| `Theme::light()` / `Theme::dark()` | 两套内置主题；`ui.theme()` 取当前副本（链式调用前先取） |
| `Options::themes(light, dark)` | 提供双主题，CPUI 按当前外观选择 |
| `Options::theme(theme)` | 只有一套外观，外观切换不再影响界面 |
| `ui.set_appearance(a)` | 运行时切换外观，所有窗口下一帧生效 |
| `ui.set_themes(light, dark)` / `ui.set_theme(t)` | 运行时换肤；颜色在约 `2×motion` 内渐变，尺寸立即变 |
| `ui.with_theme(theme, \|ui\| …)` | 局部主题：仅闭包子树（含其菜单/Tooltip） |
| `ui.theme().is_dark()` | 当前是否深色，用于选择配套图片等 |

### 2. 主题令牌字段

#### 2.1 颜色（按用途命名）

| 字段 | 用途 |
|---|---|
| `background` / `foreground` | 窗口背景 / 正文 |
| `surface` | 卡片、输入框等浮层底色 |
| `muted` / `muted_foreground` | 悬停/分组/面板浅底色 / 次要文字与占位提示 |
| `border` / `border_strong` | 分隔线与边框 / 悬停加强边框 |
| `accent` / `accent_hover` / `accent_active` / `accent_foreground` | 强调色三态与其上文字 |
| `secondary` / `secondary_foreground` | 中性按钮及文字 |
| `danger` / `danger_hover` / `danger_active` / `danger_foreground` | 危险操作三态及文字 |
| `success` / `success_foreground`、`warning` / `warning_foreground` | 成功/警告状态 |
| `ring` | 键盘焦点环（统一 3px） |
| `shadow` / `scrim` | 阴影色 / 对话框遮罩 |
| `tooltip` / `tooltip_foreground` | 提示底色与文字 |
| `selection` | 选中文字底色 |

派生颜色用 `Color::mix(a, b, ratio)`，例如 `t.background.mix(t.accent, 0.12)`，避免写死只有浅色主题协调的色值。

#### 2.2 尺寸、密度与动效

| 字段 | 默认/说明 |
|---|---|
| `font_size` / `font_size_sm` / `font_size_heading` / `font_size_title` | macOS：13/11/17/22；其他平台：14/12/18/24 |
| `text_scale` | 系统文字缩放（主题实际值），见第 5 节 |
| `radius_sm` / `radius` / `radius_lg` | 行/复选/标签；按钮/输入/菜单；卡片/对话框/toast |
| `control_height_sm` / `control_height` / `control_height_lg` | 24 / 32 / 40 |
| `row_height` | 28（菜单、下拉、列表、表格、树、侧栏、手风琴行）；字号增大时增加 |
| `spacing` | 基准间距；行左右留白固定 8px |
| `motion` | 过渡秒数，默认 0.12；0 关闭全部动效；浮层时长为 motion，展开/对话框为 5/3×motion |
| `motion_effects` | `Scroll` / `Reorder` / `Popup` / `Feedback` 四类，默认全开 |
| `disabled_opacity` | 0.5 |

### 3. 常用定制方法

| 方法 | 说明 |
|---|---|
| `Theme::with_base_color(BaseColor::Zinc)` | 灰阶：`Neutral`/`Stone`/`Zinc`（默认）/`Gray`/`Slate`；深色用对应深色色阶 |
| `.with_accent(Color::hex(0x16a34a))` | 一键更新 accent 三态、ring、selection、accent_foreground（自动黑白对比） |
| `.with_font_size(15.0)` | 正文字号，其他档位按比例缩放取整；控件在行高不足时增高 |
| `.with_radius(8.0)` | 控件圆角，sm/lg 自动推导；0 为直角 |
| `.compact()` | 控件/行高约降 1/8，间距缩 1/4，字号不变 |
| `.with_text_scale(..)` | 按系统文字大小缩放（一般由框架设置） |
| `.with_motion_effect(effect, on)` / `.with_motion_effects(..)` | 单类动效开关 |
| `.motion_enabled(effect)` | 查询某类动效是否启用（自定义控件保持一致） |

结构体字段覆盖必须以 `..Theme::light()` 等结尾：

```rust
let t = Theme {
    radius: 10.0,
    radius_lg: 16.0,
    muted: Color::hex(0xeef2ff),
    motion: 0.0,
    ..Theme::light().with_accent(Color::hex(0x4f46e5))
};
```

### 4. 字体配置

#### 4.1 `FontSpec` 四种来源

| 变体 | 用途 |
|---|---|
| `FontSpec::Name("Menlo".into())` | 按字体名/字族名查已安装字体 |
| `FontSpec::Path("fonts/Custom.ttf".into())` | 加载字体文件 |
| `FontSpec::Bytes(..)` | 使用嵌入二进制的字体 |
| `FontSpec::Generic(GenericFamily::Serif)` | 系统通用字族 |

```rust
let options = Options::new("编辑器")
    .font(FontSpec::Name("Inter".into()))
    .font(FontSpec::Path("fonts/Custom.ttf".into()))
    .mono_font(FontSpec::Name("JetBrains Mono".into()));
```

后备链：缺字符时依次使用后续字体；配置彩色 emoji 字体会先于系统 emoji 字体（可补国旗字形）。

#### 4.2 `FontSet` 完整控制

```rust
let mut fonts = FontSet::default();
fonts.ui.push(FontSpec::Name("Inter".into()));
fonts.weights = FontWeights::uniform(FontWeight(450)); // 100–900
fonts.cjk_language = Some("ja".into());                // 缺省跟随系统
let body = fonts.add(FontStack::proportional(vec![FontSpec::Name("Georgia".into())]));
let options = Options::new("阅读器").fonts(fonts);
// 文字：ui.text("…").font(body)；画布：p.text(Font::new(body, 16.0).bold(), pos, s, color)
```

- 文字字重是相对 `weights` 基础值的偏移：基础 450 时 `.font_bold()` 按 750 绘制。
- `FontKind::Math` 为内置公式字体种类。
- OpenType 特性：`features` 项如 `("zero", true)`、`("ss01", 1)`；关闭 `liga`/`calt` 全局禁用连字。

#### 4.3 渲染与缩放

- 抗锯齿：Linux 跟随 fontconfig/桌面设置（含子像素顺序与 hinting），Windows 跟随 ClearType；可用 `ui.set_text_antialias(TextAntialias::Subpixel(SubpixelOrder::Rgb))` 或 `Grayscale` 覆盖；透明底图片文字强制灰度。
- 系统文字缩放（Windows 辅助功能、GNOME 文字缩放、Android/iOS 字体大小）自动生效；`Options::text_scale(TextScale::Fixed(1.0))` 可固定。
- 应用自定尺寸规则：`text_size`/`line_height`/列表表格行高按缩放 1 给出并随文字增大；`w/h/p` 与图标尺寸不变——固定高度装文字的盒子在放大后可能放不下，尽量让内容决定高度。
- `Options::zoom(0.5..=3.0)` / `ui.set_zoom(..)` 缩放整个界面（含间距、图标），窗口尺寸不变；与文字缩放相乘。

### 5. 动画 API

| API | 用途 |
|---|---|
| `ui.animate(key, target)` | 以主题节奏趋近 f32 目标，同 key 保持速度 |
| `ui.animate_with(key, target, Motion::new(0.18).cubic_bezier(..))` | 自定义时长/曲线：`linear`/`ease_in`/`ease_in_out`/`cubic_bezier(x1,y1,x2,y2)` |
| `ui.spring(key, target)` | 临界阻尼弹簧（不过冲），反向保留滑行 |
| `ui.spring_with(key, target, Spring { frequency, damping })` | `frequency` 弧度/秒决定速度，`damping` 阻尼比决定过冲 |
| `ui.snap_spring(key, value)` | 拖拽接管：立即停在指定值并清除速度 |

`motion = 0` 时以上全部直接跳到目标；稳定后不应继续请求重绘。

### 6. 内置 Locale 与自定义

| `Locale` 构造 | 语言 |
|---|---|
| `Locale::en()` | 英文（默认） |
| `Locale::zh_cn()` | 简体中文 |
| `Locale::zh_tw()` | 繁体中文 |
| `Locale::ja()` | 日文 |
| `Locale::ko()` | 韩文 |

- `Options::locale(..)` 初始设置；`ui.set_locale(..)` 运行时切换；`Locale::for_language("zh-Hant-TW") -> Option<Locale>`；`Locale::system()`。
- 自定义语言：克隆一个内置 Locale，替换其 `pub` 字段（如 `ok`、`cancel`、`copy`、`paste`、`week_starts_on_sunday`、`twelve_hour_clock`）；`&'static str` 字段可由运行时 `String` 经 `Box::leak(s.into_boxed_str())` 获得。
- 注册自定义语言：`Translations::locale("de-DE", german)`。

### 7. Fluent 译文组织

目录约定（第一种语言为源语言，缺消息回退源语言）：

```text
locales/
├─ en-US/app.ftl
└─ zh-CN/app.ftl
```

`en-US/app.ftl`：

```fluent
title = Notes
add-file = Add a file
    .tooltip = Adds an empty file
files-selected = { $count ->
    [0] No files
    [one] One file
   *[other] { $count } files
}
```

`zh-CN/app.ftl`：

```fluent
title = 笔记
add-file = 添加文件
    .tooltip = 添加一个空文件
files-selected = { $count ->
    [0] 没有文件
   *[other] { $count } 个文件
}
```

安装与使用：

```rust
use cpui::i18n::Translations;
use cpui::{t, Options};

fn translations() -> Translations {
    Translations::new()
        .add("en-US", include_str!("../locales/en-US/app.ftl"))
        .add("zh-CN", include_str!("../locales/zh-CN/app.ftl"))
}

fn main() -> Result<(), cpui::Error> {
    translations().install(); // 按用户首选语言选择已安装语言，否则源语言
    cpui::run(Options::new(t!("title").to_string()), App::default())
}

// 组件中：
// ui.heading(t!("title"));
// ui.text(t!("files-selected", count = files)).muted();
// ui.button(t!("add-file")).tooltip(t!("add-file.tooltip"));
```

运行时切换：`ui.set_language("zh-CN")`；已安装语言列表 `cpui::i18n::languages()`，当前语言 `cpui::i18n::language()`；切换后窗口标题需手动 `ui.set_title(t!("title"))`。

完整性测试：

```rust
#[test]
fn translations_are_complete() {
    assert_eq!(translations().check(), Vec::<String>::new());
}
```

### 8. 排版与区域格式注意

- 文字整形与断行由 CPUI 全平台自行完成：中日韩、阿拉伯、希伯来、泰文、印度文字与 emoji 混排；`word-break` feature 支持泰/老/高棉/缅甸按词断行。
- 输入法支持中日韩组字；缺字形时按字体后备链回退；汉字地区字形由 `FontSet::cjk_language` 决定。
- `Date` 显示为 ISO 8601；日历月份名/每周首日/12 小时制来自 `Locale`；数字输入固定 `.` 小数点；应用层货币、日期格式自行按地区处理。
- RTL：阿拉伯/希伯来文本在标签、段落、输入框内正确双向排版，但**界面布局不镜像**（行内子元素仍 LTR、图标朝向不变）；布局镜像在官方路线图。
- 网页目标无系统字体，需自行内嵌每种文字的字体（Web 为非正式支持目标；`scripts/web.sh` 可把示例构建为 WASM，见 [ecosystem-and-versioning.md](./ecosystem-and-versioning.md) 第 5 节与 [doc-sources.md](./doc-sources.md) 2.5 #1）。

> 已核实（2026-12-25，v0.4.3 tag）：该示例**确实存在**——`crates/cpui/examples/i18n.rs`（文件头注释给出的命令正是 `cargo run -p cpui --example i18n --features i18n`），资源在 `crates/cpui/examples/locales/{en-US,zh-CN}/app.ftl`；`crates/cpui/Cargo.toml` 中登记 `[[example]] name = "i18n"` 且 `required-features = ["i18n"]`，源码使用 `cpui::i18n::Translations::new().add("en-US", include_str!(…))` 与 `cpui::t!` 宏，另有 `tests/i18n.rs` 校验译文。早先目录抓取遗漏了该文件（tag 下共 10 个示例 `.rs` 与 `common/`、`locales/` 目录）。

### 9. 参考

- 主题指南：<https://cpui.io/zh-cn/guides/theming/>
- 国际化指南：<https://cpui.io/zh-cn/guides/i18n/>
- 上游示例：`crates/cpui/examples/theme.rs`
- 版本与 feature 基线：[ecosystem-and-versioning.md](./ecosystem-and-versioning.md)
