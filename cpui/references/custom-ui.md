# 自定义组件、自绘与无障碍（custom-ui）

> 所属技能：[cpui](../SKILL.md)（单一技能结构；本文为主题参考文档）

> 签名核对（2026-12-25，v0.4.3 rustdoc 与 tag 源码双重核对：[`Ui::canvas`](https://docs.rs/cpui/0.4.3/cpui/struct.Ui.html#method.canvas)、[`Canvas::paint`](https://docs.rs/cpui/0.4.3/cpui/struct.Canvas.html#method.paint)、[`Painter`](https://docs.rs/cpui/0.4.3/cpui/struct.Painter.html)、[`App::paint`](https://docs.rs/cpui/0.4.3/cpui/trait.App.html#method.paint)）：`Ui::canvas(width, height) -> Canvas`，终态方法 `Canvas::paint(self, impl FnOnce(&mut Painter)) -> Response`；`Painter` 共 17 个业务绘制方法（见 4.2 全量清单，**注意没有位图绘制方法**，位图走 `Frame`）；`Ui::custom_area(tag: u32, width, height) -> Element<CustomArea>`，由 `App::paint(&mut self, tag: u32, frame: &mut Frame<'_>, rect: Rect)` 按 tag 回调直绘。方法归属（rustdoc 已核实）：`.opaque()/.revision()` 在 `Element<CustomArea>` 特化 impl 上而非 `Canvas` 上；`.aria_role()/.aria_label()/.aria_description()/.aria_value()/.aria_range()` 来自泛型 `Element<W: Widget>` impl（custom_area 链可用），`.ime()` 在 `Canvas` 与 `Element<CustomArea>` 上均有。坐标为逻辑像素，物理像素比例用 [`Ui::scale_factor()`](https://docs.rs/cpui/0.4.3/cpui/struct.Ui.html#method.scale_factor) 取。核实记录见 [doc-sources.md](./doc-sources.md) 第 2.5 节 #6。

## 1. 目标

当内置组件组合不能满足需求时，按「函数 → `Widget` 构建器 → `canvas` 自绘 → `custom_area`/`Frame` 直绘」的渐进顺序选择合适的复用/定制层级，并保证自绘内容可键盘操作、可被屏幕阅读器理解。

## 2. 适用 / 不适用

- 适用：抽取可复用 UI 片段、带链式配置的组件库类型、图表/仪表/评分等自绘控件、组件本地临时状态、过渡动画、无障碍补全。
- 不适用：常规表单与列表（优先用内置组件，见 [widgets-forms](./widgets-forms.md)、[data-collections](./data-collections.md)）；像素级大规模渲染管线（需先评估 `custom_area` 与渲染层能力）。

## 3. 动手前先确认

1. 能否用内置组件 + 容器组合实现？能则不要自绘——组合组件自动保留焦点、动画与无障碍信息。
2. 状态归属：应用数据走 `&mut`；组件私有临时状态走 `ui.local/local_mut`；开合/动画/焦点由框架托管。
3. 自绘控件是否需要交互？需要则必须补 `focusable()` + `keys(&[...])` + ARIA 角色/值，并处理对应按键。

## 4. 工作流

### 4.1 三层复用方式

1. **函数组件**：`fn stat(ui: &mut Ui, caption: &str, value: impl Display)`，数据由参数传入；适合无配置的静态片段。
2. **`Widget` 构建器**：结构体持有配置与 `&mut` 值，链式 setter，实现 `cpui::Widget`：

```rust
impl Widget for Chip<'_> {
    fn show(self, ui: &mut Ui<'_>) -> Response {
        ui.button(self.text).small()
            .when(!self.selected, |b| b.outline())
            .response()
    }
}
// 使用：ui.add(Chip::new("全部").selected(*selected == i))
```

`ui.add` 返回 `Element`，同样支持 `.tooltip(..)`、`.disabled(..)` 与 `.clicked()` 等结果；`Element::with` 可在 `ui.add(...)` 之后追加组件库自定义设置。
3. **自绘**：`ui.canvas(width, height).paint(|p| { ... })`（闭包立即执行并记录命令）或 `ui.custom_area(tag, width, height)` + `App::paint` 直绘。

### 4.2 canvas + Painter

- 尺寸：`ui.canvas(Sizing::FILL, 48)`（宽填充、高 48 逻辑像素）或固定 `(w, h)`（两参均 `impl Into<Sizing>`）；终态 `.paint(|p| { ... }) -> Response`，命令与上一帧相同时不重绘。
- `Painter` 的 17 个公开方法（v0.4.3 `ui/painter.rs` 全量）：
  - 上下文：`size() -> (f32, f32)`、`response() -> Response`、`theme() -> &Theme`；
  - 形状：`rect(Rect, Color)`、`rounded(Rect, impl Into<Corners>, Color)`、`circle(center: (f32,f32), radius, width, Color)`、`line(from, to, width, Color)`；
  - 路径：`fill_path(&Path, FillRule, Color)`、`stroke_path(&Path, StrokeStyle, Color)`、`fill_path_gradient(...)`、`fill_gradient(...)`；
  - 内容：`icon(IconName, Rect, Color)`、`text(Font, at: (f32,f32), impl Display, Color)`、`measure(Font, &str) -> f32`；
  - 输入法与性能：`ime() -> Option<Ime>`、`ime_caret(Rect)`、`opaque()`（声明整块不透明以利合成优化）。
  - **没有** `image/bitmap` 方法：需要位图、裁剪或完整渲染 API 时改用 4.3 的 `custom_area` + `cpui_render::Frame`。
- 交互：canvas 返回的 `Response` 提供 `clicked/hovered/pressed/rect`；绘制闭包内 `p.response()` 同样可取；纯展示画布（如可点击行内的状态点）加 `.pointer_events_none`，让事件穿透给下层。
- 值变更：修改 `&mut` 值后调用 `response.mark_changed()`，框架据此感知变化（如测试与增量更新）。
- 光标：悬停可交互区域时 `ui.set_cursor(CursorIcon::Pointer)`。
- 触摸/拖动：可拖动组件用 `ui.grab(&response)` 声明（避免触摸拖动被识别为滚动、手指按下立即触发）；缩放手势用 `ui.pinch_on(&response)` 取缩放倍数与中心（触屏/触控板两指捏合，或 Ctrl/⌘+滚轮；Linux 不报告触控板捏合）。
- 动画：在画布前 `ui.animate(key, target)` 取平滑值。
- 随指针变化的提示：`ui.tooltip(&response, 文字)` 可显示图表中指针位置对应数值。

### 4.3 custom_area 与 Frame 直绘

- 需要位图、裁剪，或内容规模很大时用 `ui.custom_area(tag: u32, width, height)`；`tag` 在 `App::paint(&mut self, tag: u32, frame: &mut Frame<'_>, rect: Rect)` 回调中原样传回，用于区分多个区域（官方 doctest 签名）。`Frame` 即 `cpui_render` 的完整绘制 API（含位图等 `Painter` 未暴露的能力）。
- `.revision(u64)` 控制重绘（[`Element::revision`](https://docs.rs/cpui/0.4.3/cpui/struct.Element.html#method.revision)，`Element<CustomArea>` 专属；**Canvas 链没有此方法**）：默认每帧重绘；设置修订号后仅在修订号/位置变化或局部失效时重绘。`App::paint` 一帧内可能对多个 tag 各调用一次——回调中**只做绘制**，不做状态修改。
- `custom_area` 返回 `Element<CustomArea>`：特化链方法有 `.opaque()`（声明整块不透明以跳过背景填充，[`Element::opaque`](https://docs.rs/cpui/0.4.3/cpui/struct.Element.html#method.opaque)）、`.revision(u64)`、`.focusable()`、`.keys(&[Key])`、`.ime()`（配合 `ui.ime_on(&response)` 取输入、`ui.set_ime_caret(&response, rect)` 定位候选窗）、`.rounded(..)`、`.pointer_events_none()`、`.track_pointer()`；泛型 `Element<W: Widget>` impl 另提供 `.aria_role(accesskit::Role)`、`.aria_label(..)`、`.aria_description(..)`、`.aria_value(..)`、`.aria_range(value, min, max)`（rustdoc [`struct.Element`](https://docs.rs/cpui/0.4.3/cpui/struct.Element.html) 方法锚点可查）。
- 自行排版的文字（如编辑器）用 `ui.font_system()` 测量，其宽度/光标位置/度量与绘制用的 `Frame` 一致；所有坐标与 `Rect` 均为逻辑像素，`ui.scale_factor()` 给出逻辑像素→物理像素比例，用于按绘制尺寸准备位图。

### 4.4 组件本地状态 ui.local

| 状态类型 | 存放位置 |
| --- | --- |
| 组件值（文字、选中项、分数） | 应用字段，`&mut` 传入 |
| 分区展开、弹层开合 | 框架按 key 保存（`open_dialog(key)` 等） |
| 过渡进度 | 框架保存，`ui.animate` 读取 |
| 组件私有临时状态（拖动起点、详情开关、点击计数） | `ui.local("key", || default)` / `ui.local_mut("key", init, \|v\| …)`，每实例一份；组件不再显示时丢弃并执行 `Drop` |
| 焦点、光标、滚动 | 框架按组件标识保存；列表项用 `ui.key` 稳定身份 |

### 4.5 键盘与无障碍接入

- 可聚焦：`.focusable()`（成为 Tab 停靠点；按下获焦，键盘聚焦显示主题焦点环；`.rounded(r)` 设焦点环圆角）；`response.focused()` 查询。
- 按键：`.keys(&[Key::Left, Key::Right])` 声明聚焦时处理的键，用 `ui.key_pressed_on(&response, key)` 读取；持有焦点期间窗口其他位置的 `ui.key_pressed` 收不到这些键；`ui.input().shift` 取修饰键状态。
- ARIA（`cpui::accesskit::Role`，再导出 AccessKit）：
  - `.aria_role(Role::Slider/Meter/...)`：角色；给了名称/值但无角色的画布按图像描述；
  - `.aria_label("磁盘")`：名称（不绘制任何东西；名称需随国际化翻译）；
  - `.aria_value("3 of 5 stars")`：朗读值；
  - `.aria_range(value, min, max)`：仪表/滑块/进度类数值；
  - `.aria_description(...)`：补充说明（对辅助技术取代 tooltip；字段错误又取代它）；
  - 组合组件写作 `ui.add(widget).aria_role(…)`。
- 键盘可达性通则：指针能到的地方键盘也要能到；Tab/Shift+Tab 移动，Enter/Space 激活，方向键在单选/切换组与自定义滑块内移动，Esc 关弹层；对话框关闭后焦点回到打开者。
- 焦点管理：`ui.focus(&response)` 编程聚焦（表单首字段/出错字段）；`ui.focus_on_open(&response)` 对话框打开时指定初始焦点（每次打开仅一次，不抢回）；`.tab_stop(false)` 移出 Tab 序（谨慎，需有替代到达路径）；`.focusable_when_disabled(true)` 让禁用按钮仍可被找到并用 tooltip/description 解释原因。
- 调试：`ui.inspect_focus(true)` 在聚焦组件上绘制 id/角色/边界；`ui.focus_history()` 输出焦点变化来源（仅开发用）。
- 验证：`cpui-test` 按 Role+名称查找组件（与读屏朗读内容一致），严格查询会暴露重名；最后必须用真实读屏（macOS VoiceOver ⌘F5、Windows Narrator/NVDA、Linux Orca）走查朗读顺序。

## 5. 常见问题

- **自绘画布对读屏「不存在」**：画布默认无角色无名称；至少补 `aria_role` + `aria_label`，可交互再补 `focusable/keys/aria_range`。
- **自定义滑块键盘无效**：必须 `.keys(&[Key::Left, Key::Right])` 并在 `key_pressed_on` 中改值、`mark_changed`。
- **两个组件实例串状态**：私有状态用 `ui.local` 且 key 在该组件身份下唯一；列表中还要保证外层 `ui.key(id)` 稳定。
- **canvas 里做重活/改状态**：绘制闭包可能一帧多次且用于记录命令；重计算放到 `ui` 主流程，`custom_area` 的 paint 回调只绘制。
- **图标按钮调试构建报警告**：纯图标按钮仍要保留文字并加 `.tooltip(..)`，供看图标用户与辅助技术使用。
- **装饰图片**：纯装饰图不需要 `alt`；有含义的图像必须给 `alt` 文案。

## 6. 参考

- 完整代码模式（Widget/Rating/Stars/local 计数）：[references/custom-ui.md](#deep-reference)
- 官方指南：[自定义组件](https://cpui.io/zh-cn/guides/widgets/)、[无障碍](https://cpui.io/zh-cn/guides/accessibility/)、[主指南 §9 自定义绘制](https://cpui.io/zh-cn/guides/guide/#_9-自定义绘制)

---

<a id="deep-reference"></a>
## 附录：自定义组件、自绘与无障碍参考

### 1. 组件复用三层次

| 层次 | 适用 | 关键 API |
|---|---|---|
| 函数 | 无配置的界面片段 | `fn section(ui: &mut Ui, …)` |
| `Widget` 构建器 | 多可选设置、需与内置组件同等待遇 | 实现 `Widget::show(self, ui) -> Response`，`ui.add(widget)` |
| 自绘 | 内置组合无法实现的外观 | `ui.canvas(..).paint(|p| …)` / `ui.custom_area(..)` |

组合内置组件得到的 `Widget` 自动保留：键盘焦点、过渡动画、屏幕阅读器信息；`ui.add` 返回的 `Element` 支持 `.tooltip(..)`、`.disabled(..)` 与结果读取；`Element::with` 支持在 `ui.add(...)` 后扩展链式设置。

### 2. Widget 构建器示例（Chip）

```rust
use cpui::{Response, Ui, Widget};

struct Chip<'t> { text: &'t str, selected: bool }

impl<'t> Chip<'t> {
    fn new(text: &'t str) -> Chip<'t> { Chip { text, selected: false } }
    fn selected(mut self, selected: bool) -> Chip<'t> {
        self.selected = selected; self
    }
}

impl Widget for Chip<'_> {
    fn show(self, ui: &mut Ui<'_>) -> Response {
        let chip = ui.button(self.text).small();
        chip.when(!self.selected, |b| b.outline()).response()
    }
}

// 使用：
if ui.add(Chip::new(name).selected(*selected == i)).clicked() {
    *selected = i;
}
```

整组件悬停/按压样式不必自绘：在容器上用 `.hover(…)`、`.active(…)`，再用 `children_with_response` 读结果。

### 3. canvas 自绘

#### 3.1 迷你折线图（指南原文）

```rust
use cpui::{Sizing, Ui};

fn sparkline(ui: &mut Ui<'_>, values: &[f32]) {
    ui.canvas(Sizing::FILL, 48).paint(|p| {
        let (w, h) = p.size();
        let accent = p.theme().accent;
        let step = w / (values.len().max(2) - 1) as f32;
        for (i, pair) in values.windows(2).enumerate() {
            let from = (i as f32 * step, h * (1.0 - pair[0]));
            let to = ((i + 1) as f32 * step, h * (1.0 - pair[1]));
            p.line(from, to, 2.0, accent);
        }
    });
}
```

#### 3.2 可点评分组件（点击 + 离屏测试）

```rust
use cpui::{App, Context, CursorIcon, Offscreen, Rect, Response, Theme, Ui, Widget};

const DOT: f32 = 16.0;
const GAP: f32 = 6.0;

struct Rating<'v> { value: &'v mut u32 }

impl Widget for Rating<'_> {
    fn show(self, ui: &mut Ui<'_>) -> Response {
        let value = *self.value;
        let mut response = ui.canvas(5.0 * DOT + 4.0 * GAP, DOT).paint(|p| {
            let hovered = p.response().hovered();
            let (on, off) = (p.theme().accent, p.theme().border_strong);
            for i in 0..5 {
                let x = i as f32 * (DOT + GAP);
                let inset = if hovered { 0.0 } else { 1.0 };
                let dot = Rect::new(x, 0.0, DOT, DOT).inset(inset, inset);
                p.rounded(dot, DOT / 2.0, if i < value { on } else { off });
            }
        });

        if response.hovered() {
            ui.set_cursor(CursorIcon::Pointer);
        }
        if response.clicked()
            && let Some((x, _)) = ui.pointer()
        {
            let picked = ((x - response.rect().x) / (DOT + GAP)) as u32 + 1;
            *self.value = picked.min(5);
            response.mark_changed();
        }
        response
    }
}
```

要点：

- 颜色/圆角从 `p.theme()` 取，自动适配深浅色与自定义主题。
- 纯展示画布加 `.pointer_events_none`，让按下/悬停穿透给下层元素。
- 值变化后 `response.mark_changed()`。
- 拖动组件用 `ui.grab(&response)`：避免触摸拖动被判为滚动，并让手指按下立即触发。
- 缩放：`ui.pinch_on(&response)` 返回倍数与中心；来源为触屏/触控板两指捏合或 ⌘/Ctrl+滚轮；Linux 不报告触控板捏合。
- 动画：`ui.animate(key, target)` 在画布前调用，返回平滑变化值。
- 指针联动提示：`ui.tooltip(&response, 文字)`（内容可随指针位置变化）。

### 4. 键盘可操作自绘组件（Stars 模式）

```rust
use cpui::accesskit::Role;
use cpui::{Key, Rect, Response, Ui, Widget};

struct Stars<'v>(&'v mut u32);

impl Widget for Stars<'_> {
    fn show(self, ui: &mut Ui<'_>) -> Response {
        const STAR: f32 = 20.0;
        let value = *self.0;
        let mut response = ui
            .canvas(STAR * 5.0, STAR)
            .keys(&[Key::Left, Key::Right])
            .rounded(4)
            .aria_role(Role::Slider)
            .aria_range(f64::from(value), 0.0, 5.0)
            .paint(|p| {
                let (on, off) = (p.theme().accent, p.theme().border_strong);
                for i in 0..5 {
                    let star = Rect::new(i as f32 * STAR, 0.0, STAR, STAR);
                    p.icon(IconName::Star, star, if i < value { on } else { off });
                }
            });

        if ui.key_pressed_on(&response, Key::Right) { *self.0 = (value + 1).min(5); }
        if ui.key_pressed_on(&response, Key::Left)  { *self.0 = value.saturating_sub(1); }
        if *self.0 != value { response.mark_changed(); }
        response
    }
}
// 放置时可再补名称：ui.add(Stars(stars)).aria_label("评分");
```

- `.focusable()`：成为 Tab 停靠点；键盘聚焦时显示主题焦点环（`.rounded(半径)` 控制形状）；`response.focused()` 查询。
- `.keys(&[..])` 声明占用按键；`ui.key_pressed_on(&resp, key)` 读取；焦点在该组件期间，全局 `ui.key_pressed` 收不到这些键；`ui.input().shift` 可取修饰键。
- 屏幕阅读器通过方向键操作自定义滑块，因此必须实现方向键处理。
- `Style::focus_ring` / `Style::item` / `Style::dimmed` 可给任意盒子应用内置焦点环、行样式与停用样式。

### 5. 组件本地状态

```rust
struct Clicks;

impl Widget for Clicks {
    fn show(self, ui: &mut Ui<'_>) -> Response {
        let n = ui.local("n", || 0u32);
        let response = ui.button(format_args!("点了 {n} 次")).response();
        if response.clicked() {
            ui.local_mut("n", || 0u32, |n| *n += 1);
        }
        response
    }
}
// ui.add(Clicks); ui.add(Clicks); —— 两个实例各一份计数
```

- `ui.local(key, init)` 读取（不存在则初始化）；`ui.local_mut(key, init, f)` 可变更新。
- 每个组件身份一份；组件不再构建时值被 drop（执行其 `Drop`）。
- 状态归属总表见 [SKILL.md 4.4 节](#deep-reference)；列表中务必配合 `ui.key(id, ..)` 保持身份稳定。

### 6. 无障碍内建行为（无需应用处理的部分）

- 带文字组件以文字为名称：button、link、checkbox、switch、radio、tab、menu item、link。
- 状态随名称报告：选中、展开、禁用、只读；禁用组件不接受辅助技术操作。
- 典型角色映射：

| 组件 | 角色 | 名称来源 | 辅助技术动作 |
|---|---|---|---|
| `button`/`link`/`checkbox`/`switch`/`radio` | 同名角色 | 文字 | 点击、聚焦 |
| `text_input` | 文本输入 | 所在 `field` 标签或 `aria_label` | 聚焦、设置文字 |
| `slider` | 滑块 | `aria_label` | 聚焦、加减一步 |
| `number_input` | 数字输入 | `field` 标签或 `aria_label` | 聚焦、设值、步进 |
| `image` | 图像 | `alt` | — |
| 对话框/侧边面板 | 对话框 | 标题 | — |
| Toast 轻提示 | 状态 | 标题 | 出现时播报（普通礼貌级；danger 强制打断） |

- 模态对话框打开后，其后方内容不呈现给辅助技术；对话框/侧边面板关闭后焦点回到打开组件。
- 键盘：Tab/Shift+Tab 遍历；Enter/Space 激活；单选与切换组为单一 Tab 停靠点，方向键移动；Esc 关弹层；焦点环仅键盘导航时显示；Tab 到滚出视口的控件时自动滚动到可见（同帧应用请求的滚动偏移会被框架收敛到「仅保证焦点可见」范围）。
- 描述仅在辅助技术开启时构建，无读屏时零开销。
- 平台支持：macOS VoiceOver（⌘F5）、Windows Narrator（Win+Ctrl+Enter）/NVDA、Linux Orca（Super+Alt+S）；iOS/Android 实验性，读屏尚未测试。

### 7. 应用需要补充的无障碍标注

```rust
// 纯图标按钮：保留文字（名称）+ 提示（可见说明）
ui.button("Refresh").icon(IconName::Refresh).ghost().icon_only().tooltip("Refresh");

// 相邻文本标签不会自动关联，需 aria_label
ui.text("Volume");
ui.slider(volume, 0.0..=100.0).aria_label("Volume");

// field 自动命名并串联 description/error
ui.field("Name")
    .description("Shown to the others")
    .when(name_taken, |field| field.error("Already taken"))
    .children(|ui| { ui.text_input(name); });
```

- `aria_label(text)`：任何组件可命名，不绘制；`field` 内控件已由 field 命名。
- `alt(text)`：图像替代文本；纯装饰图留空。
- `aria_description(text)`：补充名称之外的信息；对辅助技术优先于 tooltip，field error 又优先于它。
- 仅图标按钮：文字仍是无障碍名称，另加 tooltip 服务可视用户；调试构建会检查。
- 所有朗读文案都是用户可见文字，必须随 i18n 一起翻译。

### 8. 焦点调试与测试

- `ui.inspect_focus(true)`：在聚焦组件上绘制 id、角色与边界。
- `ui.focus_history()`：返回每次焦点变化及其来源，仅开发用途。
- `ui.focus(&resp)` 编程移焦；`ui.focus_on_open(&resp)` 对话框每次打开设一次初始焦点；`.tab_stop(false)` 移出 Tab 序；`.focusable_when_disabled(true)` 让禁用按钮可聚焦并经 tooltip/aria_description 解释。
- 用 `cpui-test` 按 `Role` + 名称查询（即读屏朗读内容）；严格查询会让重名测试失败。测试通过后仍需真实读屏走查声明顺序是否合理（测试无法判断顺序体验）。
- 离屏直绘测试可用 `Offscreen::new(w, h, scale)?` + `Context::new(Theme::light())` + `ctx.frame(&mut target, &mut app)`，直接设置 `ctx.input.pointer/pressed/released` 模拟点击（见上方 Rating 示例与 [testing 主题参考](./testing.md)）。

### 9. 相关

- 官方页面：<https://cpui.io/zh-cn/guides/widgets/>、<https://cpui.io/zh-cn/guides/accessibility/>
- 上游示例：`crates/cpui/examples/canvas.rs`、`catalog.rs`（克隆仓库后运行）
