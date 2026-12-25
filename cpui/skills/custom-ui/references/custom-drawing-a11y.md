# 自定义组件、自绘与无障碍参考

整理自 CPUI 0.4.3 官方指南「自定义组件」「无障碍」与主指南 §9（2026-12 抓取）。

> ⚠️ 待核实：自绘 API 全量清单尚未对照 rustdoc，包括 `Painter` 完整方法集（位图、多边形、裁剪、文字与图片绘制签名）、`canvas`/`custom_area` 的事件与命中接口、`App::paint`/`Frame` 生命周期及坐标/DPI 换算细节、自绘组件完整接入 AccessKit 与 IME 的方式。登记 #6，验证途径见 [doc-sources.md](../../../references/doc-sources.md) 第 3 节。以下仅收录指南原文已出现的方法与示例。

## 1. 组件复用三层次

| 层次 | 适用 | 关键 API |
|---|---|---|
| 函数 | 无配置的界面片段 | `fn section(ui: &mut Ui, …)` |
| `Widget` 构建器 | 多可选设置、需与内置组件同等待遇 | 实现 `Widget::show(self, ui) -> Response`，`ui.add(widget)` |
| 自绘 | 内置组合无法实现的外观 | `ui.canvas(..).paint(|p| …)` / `ui.custom_area(..)` |

组合内置组件得到的 `Widget` 自动保留：键盘焦点、过渡动画、屏幕阅读器信息；`ui.add` 返回的 `Element` 支持 `.tooltip(..)`、`.disabled(..)` 与结果读取；`Element::with` 支持在 `ui.add(...)` 后扩展链式设置。

## 2. Widget 构建器示例（Chip）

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

## 3. canvas 自绘

### 3.1 迷你折线图（指南原文）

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

### 3.2 可点评分组件（点击 + 离屏测试）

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

## 4. 键盘可操作自绘组件（Stars 模式）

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

## 5. 组件本地状态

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
- 状态归属总表见 [SKILL.md 4.4 节](../SKILL.md)；列表中务必配合 `ui.key(id, ..)` 保持身份稳定。

## 6. 无障碍内建行为（无需应用处理的部分）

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

## 7. 应用需要补充的无障碍标注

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

## 8. 焦点调试与测试

- `ui.inspect_focus(true)`：在聚焦组件上绘制 id、角色与边界。
- `ui.focus_history()`：返回每次焦点变化及其来源，仅开发用途。
- `ui.focus(&resp)` 编程移焦；`ui.focus_on_open(&resp)` 对话框每次打开设一次初始焦点；`.tab_stop(false)` 移出 Tab 序；`.focusable_when_disabled(true)` 让禁用按钮可聚焦并经 tooltip/aria_description 解释。
- 用 `cpui-test` 按 `Role` + 名称查询（即读屏朗读内容）；严格查询会让重名测试失败。测试通过后仍需真实读屏走查声明顺序是否合理（测试无法判断顺序体验）。
- 离屏直绘测试可用 `Offscreen::new(w, h, scale)?` + `Context::new(Theme::light())` + `ctx.frame(&mut target, &mut app)`，直接设置 `ctx.input.pointer/pressed/released` 模拟点击（见上方 Rating 示例与 [testing 子技能](../../testing/SKILL.md)）。

## 9. 相关

- 官方页面：<https://cpui.io/zh-cn/guides/widgets/>、<https://cpui.io/zh-cn/guides/accessibility/>
- 上游示例：`crates/cpui/examples/canvas.rs`、`catalog.rs`（克隆仓库后运行）
