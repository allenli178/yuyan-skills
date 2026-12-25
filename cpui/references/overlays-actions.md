# 弹出层、提示与动作键位（overlays-actions）

> 所属技能：[cpui](../SKILL.md)（单一技能结构；本文为主题参考文档）

## 1. 目标

用框架托管的弹层与动作机制实现「临时浮层交互」和「命令—快捷键—菜单」一体化，避免自造开合状态与重复的快捷键绑定。

## 2. 适用 / 不适用

- 适用：确认对话框、表单弹窗、右键/下拉/悬浮菜单、气泡说明、Tooltip、Toast 反馈、快捷键与菜单栏。
- 不适用：
  - 独立操作系统窗口（第二个原生窗口、文件对话框）→ [windows-desktop](./windows-desktop.md)；
  - 控件本身的用法 → [widgets-forms](./widgets-forms.md)。

## 3. 动手前先确认

1. 浮层是**组件锚定**（popover/menu/hover_card/Tooltip）还是**应用级模态**（dialog）？
2. 命令是否需要同时出现在按钮、菜单、快捷键三处——若是，走 `actions!` 单一来源。
3. 提示是瞬时反馈（Toast 自动消失）还是持续任务（`.persistent()` + key 手动关闭）？

## 4. 工作流

### 4.1 选择浮层类型

| 需求 | 组件 | 打开方式 | 典型关闭 |
| --- | --- | --- | --- |
| 轻量气泡/容器 | `popover(&trigger)` | 点击触发组件 | 外部按下 / Esc / 选中项 / `close_popover()` |
| 悬停说明卡片 | `hover_card(&trigger)` | 指针停留或键盘聚焦 | 移出 / Esc / 外部按下 |
| 下拉菜单 | `dropdown_menu(&trigger)` | 按下触发组件（支持按住滑选） | 选中 / 再按 / 外部 / Esc |
| 右键菜单 | `context_menu(&target)` | 目标上次键（右键） | 选中 / 外部 / Esc |
| 自定义模态对话框 | `dialog(key)` | `ui.open_dialog(key)` | `close_dialog` / Esc / 点遮罩 |
| 确认对话框 | `alert_dialog(key, 标题)` 链式配置 | `open_dialog(key)` | 任一按钮 / Esc |

位置统一用 `.side(Side::Top)` 与 `.align(Align::Center)` 等设置。

### 4.2 对话框键与结果判定

- 开合状态由**框架按 key 记录**，声明闭包可自由使用 `self`，不要自己存 `bool`。
- `ui.is_dialog_open(key)`：是否打开；
- `ui.dialog_dismissed(key)`：本帧是否被用户以 Esc / 遮罩 / 取消关闭（区别于应用主动 `close_dialog`）；
- `alert_dialog(...).description(...).confirm("清空").danger().confirmed()` 取确认结果。
- 模态打开时，按键只触发在对话框内部查询的动作（全局动作不会穿透）。

### 4.3 菜单与子菜单

- 子菜单：`ui.submenu("Export").children(|ui| …)`；悬停/点击/→/回车/空格打开，←/Esc 关闭，选中项会关闭其所在各级菜单。
- 菜单栏：`ui.menu_bar()` → `ui.menu("文件")` → `menu_label` / `menu_item` / `menu_separator`；菜单项 `.action(Command::X)` 自动显示快捷键并随动作禁用。

### 4.4 reveal 展开区（非浮层场景）

`ui.reveal(key, open).restore_focus(&trigger).children(|ui, shown| …)` 让子树淡出/展开：淡出期间仍绘制但不接收输入、跳过 Tab 与辅助技术、清除内部焦点；完全隐藏后不再构建；中途重开从当前进度继续；跟随 `Popup` 动效设置。

### 4.5 Tooltip

- 最简：任意组件 `.tooltip("…")`；悬停或键盘聚焦触发，Esc 关闭；默认在组件下方、停留 100ms 出现。
- 进阶：`ui.tooltip_with(&response, "…").side(Side::Top).align(Align::Center).delay(Duration::from_millis(600))`，可接 `.children(...)` 自定义内容（文字仍供辅助技术朗读）。
- 标签关联控件：`tooltip_with(&label, text).focus_trigger(&control)`，控件获焦时提示显示在标签旁。

### 4.6 Toast

- 事件发生时调用一次 `ui.toast("已删除")`，框架保持显示数秒；可 `.action("撤销", Command::Undo)` 挂动作按钮。
- 持续型：`.persistent().key(…)`，结束时 `ui.close_toast(key)`。
- 位置：默认右下角（最新在前、堆叠悬停展开）；`ui.set_toast_position(ToastPosition::TopCenter)` 改六个位置之一；`ui.set_toast_insets(edges)` 避开自绘边栏；自动避让安全区与集成标题栏。

### 4.7 动作、键位与命令处理

1. 声明：`cpui::actions! { enum Command { Save = "save", /* … */ } }`；名字用于键位文本，`Command::all()` 列全部动作。
2. 绑定键位（启动时）：

```rust
let keymap = Keymap::new()
    .bind("mod-s", Command::Save)
    .bind("f5", Command::Rescan)
    .bind("mod-r", Command::Rescan);
cpui::run(Options::new("编辑器").keymap(keymap), app)?;
```

3. 处理（UI 中每帧查询一次）：`if ui.action(Command::Save) { /* … */ }`——动作每触发一次返回一次 true，命令只在一处处理。
4. 触发与提示：`ui.trigger(a)`（命令面板等）、`ui.key_for(a)` 取第一个快捷键用于展示、`ui.set_action_enabled(a, false)` 停用（按钮/菜单项同步停用）。
5. 按键语法：修饰键以 `-` 连接；`mod` 在 Apple 平台=Command、其他=Ctrl；`cmd` 仅 Apple 平台可用，同一张键位表可同时含各平台键；另有 `ctrl/alt/shift`；完整键名见 `Shortcut::parse`；`shortcut.to_text()` 可给系统级快捷键注册使用。
6. 用户改键：`defaults.with_overrides::<Command>(&text)` 解析 `rescan = f5, mod-r` 形式（每行一个，`#` 注释）并报告无效行；`keymap.to_text::<Command>()` 序列化；`ui.set_keymap(keymap)` 立即生效；配置文件存放位置由应用决定。
7. 焦点组件已处理的键不触发动作（输入框内 ⌘A、按钮聚焦时回车等）。

## 5. 常见问题

- **不要用自己的 bool 当对话框开关**：用 `open_dialog/close_dialog` + key，Esc/遮罩/模态语义与辅助技术才能一致。
- **撤销类 Toast**：把数据移入 `trash`，Toast 挂 `Command::Undo`，在 `ui.action(...)` 中恢复。
- **菜单/按钮/快捷键行为不一致**：三者都绑定同一个 `Command`，不要各自写一份判断。
- **浮层被容器裁剪**：弹层绘制在独立浮层，天然不被裁剪；但弹层内滚动视口要通过 `children_with_viewport(|ui, viewport| …)` 取裁剪矩形（首次测量前/淡出时 `viewport` 为 `None`）。

## 6. 参考

- 细节与完整示例：[references/overlays-actions.md](#deep-reference)
- 官方指南：[弹出层](https://cpui.io/zh-cn/guides/guide/#_7-弹出层)、[动作和键位](https://cpui.io/zh-cn/guides/guide/#动作和键位)

---

<a id="deep-reference"></a>
## 附录：弹出层、提示与动作键位速查

### 1. 弹层总表

| 弹出层 | 打开方式 | 关闭方式 |
| --- | --- | --- |
| `popover(&trigger)`，`.side(Side::Top).align(Align::Center)` | 点击触发组件 | 外部按下、Esc、选中菜单项、`close_popover()` |
| `hover_card(&trigger)`，位置同上 | 指针停留 / 键盘焦点进入 | 指针离开触发组件和卡片、Esc、外部按下 |
| `dropdown_menu(&trigger)` | 按下触发组件；按住后在条目上松开即选中 | 选中一项、再按触发组件、外部按下、Esc |
| `context_menu(&target)` | 在目标上按次键（右键） | 选中一项、外部按下、Esc |
| `dialog(key)` | `open_dialog(key)` | `close_dialog(key)`、Esc、点击遮罩 |
| `alert_dialog(key, 标题)` | `open_dialog(key)` | 按下任一按钮、Esc |

开合由框架按 key 记录，声明闭包可自由捕获 `&mut self`。

### 2. 确认对话框完整示例

```rust
use cpui::Ui;

fn clear(ui: &mut Ui<'_>, items: &mut Vec<String>) {
    if ui.button("清空").danger().clicked() {
        ui.open_dialog("clear");
    }

    let confirmed = ui
        .alert_dialog("clear", "清空列表？")
        .description("清空后无法恢复。")
        .confirm("清空")
        .danger()
        .confirmed();

    if confirmed {
        items.clear();
    }
}
```

判定接口：

- `ui.is_dialog_open(key) -> bool`；
- `ui.dialog_dismissed(key) -> bool`：本帧用户是否经 Esc / 遮罩 / 取消关闭；
- 应用自己调用 `close_dialog` 不计为 dismissed。

### 3. 菜单结构

```rust
ui.menu_bar().children(|ui| {
    ui.menu("文件").children(|ui| {
        ui.menu_label("文档");
        ui.menu_item("保存").action(Command::Save);
        ui.menu_separator();
        ui.menu_item("退出").action(Command::Quit);
    });
});
```

- 子菜单：`ui.submenu("Export").children(|ui| …)`。
- 子菜单打开手势：悬停、点击、→、回车、空格；关闭：←、Esc。
- 指针斜向移入子菜单时保持打开；在某行停留片刻才切换悬停行。
- 选中一项会关闭其所在的每一级菜单。

### 4. reveal 自管展开区

```rust
let tools = ui.button("工具").response();
if tools.clicked() { *open = !*open; }

ui.reveal("tools", *open)
    .restore_focus(&tools)
    .children(|ui, shown| {
        ui.row().opacity(shown).children(|ui| {
            ui.button("固定");
        });
    });
```

行为：淡出期间仍绘制但不可交互；不接收指针；Tab 与辅助技术跳过；内部焦点被清除；完全隐藏后不构建；中途重开从当前进度继续；遵循 `Popup` 动效，关闭动效时立即隐藏；`.restore_focus(&trigger)` 在焦点位于其中时把焦点还给触发组件。

### 5. Tooltip 模式

```rust
// 1) 最简：任意组件链式设置
ui.button("?").tooltip("帮助内容");

// 2) 自定义方位/延迟/内容
ui.tooltip_with(&response, "…")
    .side(Side::Top)
    .align(Align::Center)
    .delay(Duration::from_millis(600));
// 之后可 .children(|ui| …) 声明自定义内容；文字仍供辅助技术朗读。

// 3) 标签与控件关联：控件获焦时提示显示在标签旁
ui.tooltip_with(&label, text).focus_trigger(&control);
```

默认：组件下方、停留 100ms 出现、Esc 关闭。除非控件已有显式说明，辅助技术会把该提示读作控件说明。

### 6. Toast 模式

```rust
cpui::actions! { enum Command { Undo = "undo" } }

ui.toast("已删除").action("撤销", Command::Undo);

// 持续型：
ui.toast("正在上传…").persistent().key("upload");
ui.close_toast("upload");
```

- 显示在窗口右下角：最新一条在最前，其后露出前两条；悬停堆叠展开全部。
- `ui.set_toast_position(ToastPosition::TopCenter)`：六个位置可选。
- `ui.set_toast_insets(edges)`：避让自绘边栏（无边框窗口自绘标题栏等）；默认自动避开安全区与集成标题栏。

### 7. actions! 与 Keymap 完整模式

```rust
use cpui::{App, Keymap, Options, Ui};

cpui::actions! {
    /// 编辑器的命令；名字用于键位文本。
    enum Command {
        Save = "save",
        Rescan = "rescan",
    }
}

struct Editor { busy: bool }

impl App for Editor {
    fn ui(&mut self, ui: &mut Ui<'_>) {
        ui.set_action_enabled(Command::Rescan, !self.busy);

        if ui.action(Command::Save)    { /* 保存 */ }
        if ui.action(Command::Rescan) { self.busy = true; }

        ui.row().gap(8).children(|ui| {
            ui.button("保存").primary().action(Command::Save);
            ui.button("重新扫描").outline().action(Command::Rescan);
        });
    }
}

fn main() -> Result<(), cpui::Error> {
    let keymap = Keymap::new()
        .bind("mod-s", Command::Save)
        .bind("f5", Command::Rescan)
        .bind("mod-r", Command::Rescan);
    cpui::run(Options::new("编辑器").keymap(keymap), Editor { busy: false })
}
```

要点：

1. `.action(…)` 绑定的按钮/菜单项会触发动作并显示快捷键；动作停用时控件同步停用。
2. 动作每触发一次 `ui.action(…)` 返回一次 true，命令只在一处处理。
3. `ui.trigger(a)` 用于命令面板等程序化触发；`ui.key_for(a)` 取首个快捷键用于展示；`Command::all()` 列全部动作。
4. 按键语法：修饰键 + 按键，`-` 连接；`mod`（macOS/iOS=Command，其他=Ctrl）、`cmd`（仅 Apple 平台，可与跨平台键写在同一张表）、`ctrl/alt/shift` 全平台同义；键名见 `Shortcut::parse`；`shortcut.to_text()` 供系统级快捷键/菜单库使用。
5. 焦点组件已消费的键不触发动作（输入框内 ⌘A 与字符键、按钮聚焦时回车等）；模态对话框内按键只命中对话框内查询的动作。

### 8. 用户可改键

- 解析：`defaults.with_overrides::<Command>(&text)`，文本每行一个动作，如 `rescan = f5, mod-r`，`#` 注释；返回无法使用的行供提示。
- 序列化：`keymap.to_text::<Command>()` 写同格式文本；存放路径由应用决定。
- 热生效：`ui.set_keymap(keymap)` 下一帧生效。

### 9. 弹层与视口裁剪

对话框、弹出框、悬停卡片、浮动面板可用 `children_with_viewport(|ui, viewport| …)` 读取内置滚动区裁剪矩形，直接与窗口逻辑坐标中的 `Response::rect()` 比较。内容可滚过裁剪范围内边距。对话框标题随正文滚动；浮动面板标题栏在视口之外。首次测量前、弹层自身或父层淡出时 `viewport` 为 `None`。

### 10. 相关

- 多窗口中的弹层归属与窗口关闭拦截：[windows-desktop 参考](./windows-desktop.md)
- 官方文档：<https://cpui.io/zh-cn/guides/guide/>
