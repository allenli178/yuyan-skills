---
name: cpui-overlays-actions
description: >-
  在 CPUI 中实现弹出层与命令体系：popover 气泡、hover_card 悬停卡、dropdown_menu 下拉菜单、context_menu 右键菜单、dialog/alert_dialog 模态对话框、reveal 展开区、Tooltip、Toast，以及 actions! 动作宏、Keymap 快捷键、menu_bar 菜单栏。当用户询问“弹窗/对话框/右键菜单/下拉/气泡/提示气泡/Toast/通知条/快捷键/键位/菜单栏/菜单项/Command/撤销动作”等需求时使用。
version: 1.0.0
author: YuYan
license: MIT (完整条款见仓库根 LICENSE.md)
---

# 弹出层、提示与动作键位（overlays-actions）

> 所属总技能：[cpui](../../SKILL.md)

## 1. 目标

用框架托管的弹层与动作机制实现「临时浮层交互」和「命令—快捷键—菜单」一体化，避免自造开合状态与重复的快捷键绑定。

## 2. 适用 / 不适用

- 适用：确认对话框、表单弹窗、右键/下拉/悬浮菜单、气泡说明、Tooltip、Toast 反馈、快捷键与菜单栏。
- 不适用：
  - 独立操作系统窗口（第二个原生窗口、文件对话框）→ [windows-desktop](../windows-desktop/SKILL.md)；
  - 控件本身的用法 → [widgets-forms](../widgets-forms/SKILL.md)。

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

- 细节与完整示例：[references/overlays-and-actions.md](references/overlays-and-actions.md)
- 官方指南：[弹出层](https://cpui.io/zh-cn/guides/guide/#_7-弹出层)、[动作和键位](https://cpui.io/zh-cn/guides/guide/#动作和键位)
