# 弹出层、提示与动作键位速查

本文件汇总 [CPUI 官方指南 §7 弹出层](https://cpui.io/zh-cn/guides/guide/#_7-弹出层) 与「动作和键位」章节的可复制模式（资料基线 0.4.3，2026-12 抓取）。

## 1. 弹层总表

| 弹出层 | 打开方式 | 关闭方式 |
| --- | --- | --- |
| `popover(&trigger)`，`.side(Side::Top).align(Align::Center)` | 点击触发组件 | 外部按下、Esc、选中菜单项、`close_popover()` |
| `hover_card(&trigger)`，位置同上 | 指针停留 / 键盘焦点进入 | 指针离开触发组件和卡片、Esc、外部按下 |
| `dropdown_menu(&trigger)` | 按下触发组件；按住后在条目上松开即选中 | 选中一项、再按触发组件、外部按下、Esc |
| `context_menu(&target)` | 在目标上按次键（右键） | 选中一项、外部按下、Esc |
| `dialog(key)` | `open_dialog(key)` | `close_dialog(key)`、Esc、点击遮罩 |
| `alert_dialog(key, 标题)` | `open_dialog(key)` | 按下任一按钮、Esc |

开合由框架按 key 记录，声明闭包可自由捕获 `&mut self`。

## 2. 确认对话框完整示例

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

## 3. 菜单结构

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

## 4. reveal 自管展开区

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

## 5. Tooltip 模式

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

## 6. Toast 模式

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

## 7. actions! 与 Keymap 完整模式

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

## 8. 用户可改键

- 解析：`defaults.with_overrides::<Command>(&text)`，文本每行一个动作，如 `rescan = f5, mod-r`，`#` 注释；返回无法使用的行供提示。
- 序列化：`keymap.to_text::<Command>()` 写同格式文本；存放路径由应用决定。
- 热生效：`ui.set_keymap(keymap)` 下一帧生效。

## 9. 弹层与视口裁剪

对话框、弹出框、悬停卡片、浮动面板可用 `children_with_viewport(|ui, viewport| …)` 读取内置滚动区裁剪矩形，直接与窗口逻辑坐标中的 `Response::rect()` 比较。内容可滚过裁剪范围内边距。对话框标题随正文滚动；浮动面板标题栏在视口之外。首次测量前、弹层自身或父层淡出时 `viewport` 为 `None`。

## 10. 相关

- 多窗口中的弹层归属与窗口关闭拦截：[windows-desktop 参考](../../windows-desktop/references/desktop-integration.md)
- 官方文档：<https://cpui.io/zh-cn/guides/guide/>
