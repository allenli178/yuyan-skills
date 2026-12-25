---
name: cpui-theme-i18n
description: CPUI 0.4.3 主题样式与国际化子技能。覆盖 Theme 设计令牌（颜色/字号/圆角/控件高/行高/间距/动效）、Appearance 跟随系统与运行时切换、with_base_color/with_accent/with_font_size/with_radius/compact 定制、Options::themes 与 ui.set_themes/with_theme 局部主题、字体配置（FontSpec/FontSet/字重/CJK 字形/OpenType/抗锯齿/文字缩放/zoom）、动效（motion/MotionEffect/ui.animate/spring）、Locale 内置五语言与自定义、Fluent .ftl 翻译、t! 宏、Translations 安装与完整性测试、日期数字格式与 RTL 现状。当用户问 CPUI 深色模式/配色/主题/字体/字号/圆角/密度/动画关闭/中文多语言/Fluent 翻译/RTL 时使用。
version: 1.0.0
author: YuYan
license: MIT (完整条款见仓库根 LICENSE.md)
---

# 主题、字体、动效与国际化（CPUI 0.4.3）

> 所属总技能：[cpui](../../SKILL.md)。本技能负责"界面长什么样、用什么语言显示"。布局间距的结构规则见 [layout](../layout/SKILL.md)；组件样式链式方法见 [widgets-forms](../widgets-forms/SKILL.md)。

## 1. 目标

- 用 CPUI 的令牌体系定制外观，而不是散落硬编码颜色：浅色/深色双主题、强调色、字号、圆角、密度、字体与动效。
- 让应用正确显示中文等多语言：内置组件语言（`Locale`）与应用文案（Fluent `t!`）两层分别处理。

## 2. 适用与不适用

**适用**：深浅色与跟随系统、品牌色/灰阶/圆角/紧凑密度、运行时换肤与局部主题、系统/自定义/嵌入字体、字重与 CJK 字形、无障碍文字缩放、动画曲线与关闭动效、内置 Locale 切换、`.ftl` 翻译组织、复数与属性消息、译文完整性测试、日期数字与 RTL 限制说明。

**不适用**：容器布局与尺寸 → [layout](../layout/SKILL.md)；自绘控件中用 `Painter` 读主题色 → [custom-ui](../custom-ui/SKILL.md)（本技能给出 `p.theme()` 的取色原则）；打包时的字体许可 → [delivery](../delivery/SKILL.md)。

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
6. 跑 `Translations::check` 测试；截图/快照测试见 [testing](../testing/SKILL.md)。

## 9. 参考

- 深度参考：[theme-and-locale.md](./references/theme-and-locale.md)
- 官方主题指南：<https://cpui.io/zh-cn/guides/theming/>
- 官方国际化指南：<https://cpui.io/zh-cn/guides/i18n/>
- 上游示例：`theme.rs`（外观/强调色/字号/圆角/密度全演示）
- 待核实：i18n 示例路径（doc-sources #4）；精确字段以 `cargo doc -p cpui` 为准（#3）
