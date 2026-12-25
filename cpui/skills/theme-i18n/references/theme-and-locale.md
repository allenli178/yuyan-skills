# 主题令牌、字体配置与 Fluent 国际化速查

> 属于 [cpui-theme-i18n](../SKILL.md)。整理自官方主题页与国际化页（0.4.3，2026-12-25 核对）。

## 1. 外观与主题装配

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

## 2. 主题令牌字段

### 2.1 颜色（按用途命名）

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

### 2.2 尺寸、密度与动效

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

## 3. 常用定制方法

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

## 4. 字体配置

### 4.1 `FontSpec` 四种来源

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

### 4.2 `FontSet` 完整控制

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

### 4.3 渲染与缩放

- 抗锯齿：Linux 跟随 fontconfig/桌面设置（含子像素顺序与 hinting），Windows 跟随 ClearType；可用 `ui.set_text_antialias(TextAntialias::Subpixel(SubpixelOrder::Rgb))` 或 `Grayscale` 覆盖；透明底图片文字强制灰度。
- 系统文字缩放（Windows 辅助功能、GNOME 文字缩放、Android/iOS 字体大小）自动生效；`Options::text_scale(TextScale::Fixed(1.0))` 可固定。
- 应用自定尺寸规则：`text_size`/`line_height`/列表表格行高按缩放 1 给出并随文字增大；`w/h/p` 与图标尺寸不变——固定高度装文字的盒子在放大后可能放不下，尽量让内容决定高度。
- `Options::zoom(0.5..=3.0)` / `ui.set_zoom(..)` 缩放整个界面（含间距、图标），窗口尺寸不变；与文字缩放相乘。

## 5. 动画 API

| API | 用途 |
|---|---|
| `ui.animate(key, target)` | 以主题节奏趋近 f32 目标，同 key 保持速度 |
| `ui.animate_with(key, target, Motion::new(0.18).cubic_bezier(..))` | 自定义时长/曲线：`linear`/`ease_in`/`ease_in_out`/`cubic_bezier(x1,y1,x2,y2)` |
| `ui.spring(key, target)` | 临界阻尼弹簧（不过冲），反向保留滑行 |
| `ui.spring_with(key, target, Spring { frequency, damping })` | `frequency` 弧度/秒决定速度，`damping` 阻尼比决定过冲 |
| `ui.snap_spring(key, value)` | 拖拽接管：立即停在指定值并清除速度 |

`motion = 0` 时以上全部直接跳到目标；稳定后不应继续请求重绘。

## 6. 内置 Locale 与自定义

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

## 7. Fluent 译文组织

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

## 8. 排版与区域格式注意

- 文字整形与断行由 CPUI 全平台自行完成：中日韩、阿拉伯、希伯来、泰文、印度文字与 emoji 混排；`word-break` feature 支持泰/老/高棉/缅甸按词断行。
- 输入法支持中日韩组字；缺字形时按字体后备链回退；汉字地区字形由 `FontSet::cjk_language` 决定。
- `Date` 显示为 ISO 8601；日历月份名/每周首日/12 小时制来自 `Locale`；数字输入固定 `.` 小数点；应用层货币、日期格式自行按地区处理。
- RTL：阿拉伯/希伯来文本在标签、段落、输入框内正确双向排版，但**界面布局不镜像**（行内子元素仍 LTR、图标朝向不变）；布局镜像在官方路线图。
- 网页目标无系统字体，需自行内嵌每种文字的字体（Web 为非官方目标，见 [doc-sources](../../../references/doc-sources.md) #1）。

> ⚠️ 待核实：国际化指南给出的官方综合示例运行命令为 `cargo run -p cpui --example i18n --features i18n`，但本次抓取的 `crates/cpui/examples/` 目录列表（9 个文件）中未见 `i18n.rs`，可能位于其他路径或较新 main 提交。跟随示例前先在克隆仓库中 `find . -iname '*i18n*'` 确认；核实结果登记于 [doc-sources.md](../../../references/doc-sources.md) 第 3 节 #4。

## 9. 参考

- 主题指南：<https://cpui.io/zh-cn/guides/theming/>
- 国际化指南：<https://cpui.io/zh-cn/guides/i18n/>
- 上游示例：`crates/cpui/examples/theme.rs`
- 版本与 feature 基线：[../../../references/ecosystem-and-versioning.md](../../../references/ecosystem-and-versioning.md)
