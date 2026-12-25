---
name: cpui-windows-desktop
description: >-
  CPUI 多窗口与操作系统桌面集成：open_window/close_window/hide_window、父窗口、后台无窗口运行 run_in_background、App::update 与 Waker 消息泵、文件对话框 FileDialog、剪贴板、OS 文件/文本拖放、窗口装饰/透明/置顶/全屏、提醒与角标，以及 cpui-desktop 的 SingleInstance 单实例、GlobalShortcuts 全局快捷键、Tray 托盘图标，和 cpui-notify 系统通知的选型与排查。当用户询问“多窗口/子窗口/托盘/后台驻留/单实例/全局快捷键/文件选择框/剪贴板/拖文件进窗口/无边框/透明窗口/系统通知/桌面集成/Wayland 行为”时使用。
version: 1.0.0
author: YuYan
license: MIT (完整条款见仓库根 LICENSE.md)
---

# 窗口系统与桌面集成（windows-desktop）

> 所属总技能：[cpui](../../SKILL.md)

## 1. 目标

处理 CPUI 应用与操作系统窗口/桌面外壳之间的全部交互：应用内多窗口、无窗口驻留、系统对话框与剪贴板拖放、以及 `cpui-desktop` / `cpui-notify` 两个可选 crate。

## 2. 适用 / 不适用

- 适用：多窗口与父子窗口、托盘/后台应用、单实例转发参数、全局快捷键、原生文件对话框、剪贴板、OS 拖放、无边框/透明/置顶、任务栏角标与提醒、系统通知。
- 不适用：
  - 窗口内的弹层（对话框/菜单/Toast）→ [overlays-actions](../overlays-actions/SKILL.md)；
  - 打包安装包与签名公证 → [delivery](../delivery/SKILL.md)。

## 3. 动手前先确认

1. 能力属于哪一层：核心 `cpui`（窗口/对话框/剪贴板/拖放）还是可选 crate（单实例/全局快捷键/托盘/通知）？
2. 目标平台：iOS/Android 只支持单窗口且无 `run_in_background`、无 cpui-desktop 能力；Linux 需区分 X11 与 Wayland、GNOME 与其他面板。
3. 窗口关系：独立窗口用 `Window::named(key)`，从属窗口用 `Options::parent(...)`；需要先回答再继续的模态流程优先用窗口内对话框而不是父窗口。

## 4. 工作流

### 4.1 多窗口

- 共用同一个 `App`：每个窗口绘制时调用一次 `ui`，`ui.window()` 返回当前窗口；各窗口有独立焦点、滚动与动画；一个窗口处理输入后其他窗口随之重建。
- 打开：`ui.open_window(window, options)`（帧结束后打开；已打开则置前，最小化则恢复；`Options::focused(false)` 只恢复不抢焦）。
- 命名：`Window::named("inspector")`；同类多开用 `Window::named(("doc", id))`；主窗口为 `Window::MAIN`。
- 关闭/隐藏：`ui.close_window()`、`ui.hide_window()`（保留滚动与编辑状态，隐藏期不绘制；Wayland 显示后不能再隐藏）。
- 从属窗口：`Options::parent(window)`——始终在父窗口上方、随父最小化/隐藏、不能单独最小化、先于父关闭；父关闭时会先对子窗口逐个询问 `App::close_requested`。
- 关闭拦截：在 `App::close_requested(window) -> bool` 返回 false 阻止关闭（如先询问保存）；macOS 经 ⌘Q/程序坞退出会逐窗口询问，全部同意才退出。
- 移动端：iOS/Android 忽略多窗口请求。完整范例为上游 `examples/windows.rs`。

### 4.2 后台驻留与 App::update 消息泵

- 无窗口启动用 `cpui::run_in_background(options, app)`（桌面端；iOS/Android/网页不提供）。
- `App::update(&mut self, app: &mut AppControl)` 在启动时、被 `Waker` 唤醒时、有窗口关闭后运行；无窗口时也运行。默认最后一个窗口关闭即退出，重写 `update` 后需显式 `app.quit()` / `ui.quit()`。
- 标准模式：后台线程持 `Sender` 与 `app.waker()`，发消息后 `waker.wake()`；`update` 中 `try_iter()` 排空并操作 `AppControl`。
- `AppControl` 窗口方法：`open_window` / `close_window` / `request_close`（先走 close_requested）/ `hide_window` / `show_window` / `focus_window` / `focus_window_with_token` / `quit` / `waker`。
- macOS：点 Dock 图标时 `app.reopened()` 为真，通常此时补开窗口；`Info.plist` 设 `LSUIElement` 隐藏 Dock 图标。

### 4.3 系统对话框、剪贴板与 OS 拖放

- 文件对话框不阻塞 UI：

```rust
if ui.button("打开…").clicked() {
    let dialog = FileDialog::open_files().filter("图片", &["png", "jpg"]);
    ui.show_file_dialog("open", dialog);
}
if let Some(paths) = ui.file_dialog_result("open") {
    files.extend_from_slice(paths);
}
```

- `ui.file_dialog_outcome(key)` 可区分「用户取消」与「系统无法显示对话框」；保存对话框等构造器与 `FileFilter` 完整签名以 rustdoc 为准（见待核实 #3）。
- 剪贴板：`ui.copy_text(s)` / `ui.clipboard_text()`（仅在用户点粘贴时读，勿每帧读）；`ui.clipboard_image()`（PNG 及尺寸）/ `ui.copy_image(...)`；`response.pasted()` 可感知仅含图片的粘贴。
- OS 拖入：`ui.dropped_files()`（本帧拖入的文件）、`ui.files_hovering()`（拖过窗口提示）；Windows/macOS 另有 `dropped_text()` / `text_hovering()`，Linux 仅文件；用控件 `response.hovered()` 判断落点，`text_input` 会在放下位置插入文本。
- 拖出到其他程序：`ui.drag_out(&response, || DragOut::text(..))` / `DragOut::files` / `DragOut::files_later(n, prepare)`（延迟生成文件）；结束后下一帧返回 `DragEnd::Dropped/Cancelled`。Windows 管理员进程收不到普通权限进程的拖放。

### 4.4 窗口外观与系统能力（核心 cpui）

- 标题/全屏/退出：`ui.set_title`、`ui.set_fullscreen(bool)`、`ui.quit()`。
- 尺寸约束：`Options::min_size/max_size`；运行时 `ui.window_size()`、`window_position()`、`set_window_position`、`set_window_size`；`Options::centered()/maximized(true)` 与 `ui.window_maximized()` 配合恢复上次状态；Wayland 不提供窗口位置。
- 置顶：`Options::always_on_top(true)` + `ui.set_always_on_top`（Wayland/网页/移动端不支持）。
- 标题栏：`Options::integrated_title_bar(true)`（macOS 内容延伸，用 `ui.title_bar_insets()` 避让，自绘顶栏加 `.drag_window()`）；`Options::decorations(false)` 全平台自绘边框，可每帧 `ui.set_decorations(bool)` 切换（网页/移动端无效，Windows 透明窗口始终无边框）。
- 自绘窗口按钮：`ui.minimize_window()`、`ui.set_window_maximized(...)`、`ui.request_close()`、`ui.window_maximized()`、`ui.window_focused()`、`ui.show_window_menu(x,y)`、最大化按钮加 `.maximize_button()`（Win11 贴靠布局）；纯拖拽主体可用按住时 `ui.drag_window()`（未移动松开仍算点击）。
- 透明/穿透/任务栏：`Options::transparent(true)`（未绘制处透明，需自绘背景如 `.bg_surface()`；Win 上无边框；X11 需合成管理器）、`click_through(true)` + `set_click_through`、`skip_taskbar(true)`（Windows）、`focused(false)`。
- 屏幕：`ui.monitors()`、`ui.window_monitor()`（范围、可用区、缩放比，逻辑像素；Wayland 可用区即整屏）。
- 提醒与角标：`ui.request_attention(Attention::Critical)` + `cancel_attention()`（macOS Dock 跳、Win 任务栏闪）；`ui.set_badge(n)` / `clear_badge()`（macOS Dock、Win 任务栏；Linux 不支持角标，网页/移动端三项均不支持）；无变化的调用无开销，可每帧条件调用。
- 原生句柄：`cpui::raw_window_handle` 再导出 `raw-window-handle` 的窗口/显示句柄，可给系统对话框指定父窗口。

### 4.5 cpui-desktop：单实例 / 全局快捷键 / 托盘

依赖：`cpui-desktop = "0.4.3"`（独立发布状态见待核实 #2）。

- **SingleInstance**：`main` 最先 `SingleInstance::acquire("com.example.app")`；`Ok(Acquired::Held(instance))` 成为实例，`Ok(Acquired::Forwarded)` 表示参数已转交已有实例、本进程直接返回；`Err(Error::Unavailable | Error::Unreachable)` 由应用决定是否继续运行（会失去单实例保证，应提示或记日志）。实例须全程保存；重启应用先 `drop(instance)` 再 spawn 新进程，否则新进程会 Forwarded 后退出。
- 转发内容：后续启动的 `args()`（不含程序名）、`cwd()`、`activation_token()`；在 `App::update` 中先 `instance.wake_with(app.waker())`，再 `instance.activations()` 排空；相对路径要 `cwd().join(arg)`；非 UTF-8 参数原样保留；只转发文件可用 `acquire_with(name, files)`。
- 前台聚焦：`app.focus_window_with_token(Window::MAIN, activation.activation_token())`；Windows 借此获得前台许可，Wayland 借此通过 `xdg_activation_v1` 抬窗（无令牌时仅请求注意）。
- **GlobalShortcuts**：`GlobalShortcuts::new("com.example.Launcher")?` 一次创建并保存；`register(Shortcut::parse("mod-shift-space").unwrap(), "描述")`，占用时 `Error::Taken`；`events()` 仅在按下时返回 `Event::Pressed(shortcut)`（无重复、无松开事件）；`unregister`/丢弃释放。不支持平台返回 `Error::Unavailable`（Android/iOS/网页、无显示服务、Wayland portal 不支持、macOS 非主线程）。Wayland 下可能收到 `Event::Rejected(shortcut)`，且用户可能改键，展示快捷键应引导到系统设置；desktop 文件须与 app_id 同名并安装到 `~/.local/share/applications` 或 `/usr/share/applications`。
- **Tray**：在事件循环启动后的 `App::update` 中 `Tray::new("com.example.Notes", &icon())`（macOS 必须主线程）；图标为至少 32×32 的 `Bitmap`（16–32 缩放；macOS 纯黑+透明为模板图像）；`set_tooltip`、`set_menu(&TrayMenu::new().item(TrayItem::new("id","文字").checked(bool).disabled(bool)).separator())`；`wake_with` + `events()` 处理 `TrayEvent::Clicked` 与 `TrayEvent::Menu(id)`；丢弃即移除。各平台点击语义不同（macOS/GNOME 左键可能直接开菜单而不产生 Clicked），因此**菜单中必须同时放「打开窗口」项**。无托盘位置时返回 `Error::Unavailable`，后台优先的程序应回退为显示窗口。

### 4.6 cpui-notify：系统通知

依赖 `cpui-notify = "0.4.3"`，支持标题/正文/图标、动作按钮、文本回复与点击回调；不支持或无通知守护进程的环境需要显式降级。具体 API 与各平台行为见 [references/desktop-integration.md](references/desktop-integration.md) 与[系统通知指南](https://cpui.io/zh-cn/guides/notifications/)。

## 5. 常见问题

- **最后一个窗口关掉程序就退出**：这是默认行为；需要驻留就重写 `App::update` 并自己控制 `quit`，或直接用 `run_in_background`。
- **Wayland 窗口不能定位/不能隐藏/focus 只闪烁**：协议限制，使用 activation token 与用户操作，不要依赖固定坐标。
- **单实例在 Windows 提权场景报 Unreachable**：提权实例不接收普通权限启动的参数（UAC 边界），需用户统一权限；同一机器其他用户也可能抢占同名管道，单实例只防自己启动两次。
- **全局快捷键注册成功但收不到**：系统保留键（如 Linux Ctrl+Alt+F1…F12）会被系统先处理；Wayland 以 `Rejected` 事件为准。
- **托盘图标找不到**：Windows 可能进溢出区、GNOME 需 AppIndicator 扩展、macOS 刘海可能隐藏且无法查询；务必在菜单/Dock 保留入口。
- **文件对话框结果晚一帧**：`show_file_dialog` 帧末才打开，结果在之后某帧由 `file_dialog_result` 返回，属正常异步流程。

## 6. 参考

- 平台细节、代码片段与降级矩阵：[references/desktop-integration.md](references/desktop-integration.md)
- 官方指南：[窗口（主指南 §10）](https://cpui.io/zh-cn/guides/guide/#_10-窗口)、[桌面集成](https://cpui.io/zh-cn/guides/desktop/)、[系统通知](https://cpui.io/zh-cn/guides/notifications/)
