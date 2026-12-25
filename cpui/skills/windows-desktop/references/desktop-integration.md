# 桌面集成与系统通知参考

整理自 CPUI 0.4.3 官方指南「桌面集成」「系统通知」及主指南 §10（2026-12 抓取）。精确方法签名以 rustdoc 为准（待核实 #3）。

## 1. 能力分层

| 能力 | 来源 | 关键类型/方法 |
|---|---|---|
| 多窗口、窗口装饰、文件对话框、剪贴板、OS 拖放、提醒角标 | `cpui` 核心 | `Ui` / `AppControl` / `Window` / `Options` / `FileDialog` / `DragOut` |
| 单实例、全局快捷键、托盘 | `cpui-desktop = "0.4.3"` | `SingleInstance` / `GlobalShortcuts` / `Tray` |
| 系统通知 | `cpui-notify = "0.4.3"` | `Notifications` / `Notification` / `Permission` |

> ⚠️ 待核实：`cpui-desktop`、`cpui-notify` 等独立 crate 是否都已发布到 crates.io 且与 `cpui` 严格同版本（登记 #2，见 [doc-sources.md](../../../references/doc-sources.md) 第 3 节）。若复制依赖后拉取失败，改用仓库 git/path 依赖。

## 2. 多窗口速查

```rust
let inspector = Window::named("inspector");
if ui.window() == inspector {
    ui.slider(&mut self.zoom, 0.5..=4.0);
    if ui.button("关闭").clicked() { ui.close_window(); }
    return;
}
if !ui.is_window_open(inspector)
    && ui.button("检查器…").clicked()
{
    ui.open_window(inspector, Options::new("检查器").size(280, 160));
}
```

- `Window::MAIN` 主窗口；`Window::named(key)` 命名窗口；多开用元组键 `Window::named(("doc", id))`。
- `ui.open_window(w, opts)` 帧末生效；已存在则置前并恢复最小化；`Options::focused(false)` 不抢焦。
- `ui.close_window()` 关当前窗口；主窗口可先关；最后一个窗口关闭默认退出，除非重写 `App::update` 保活。
- `Options::parent(w)`：从属窗口（置顶、随父最小化隐藏、不能独立最小化、先于父关闭）；父关闭时先询问各子窗口 `App::close_requested`。
- `ui.hide_window()` / `Options::visible(false)`：隐藏保状态；`app.show_window` / `focus_window` 恢复；`app.is_window_visible` 查询；Wayland 显示后不可再隐藏。
- 每窗口独立焦点/滚动/动画；一窗口处理输入后其他窗口重建以共享状态；主题全局生效。
- 窗口关闭后窗口、渲染器、缓冲区释放；最后一个窗口关闭时字形缓存释放；首个窗口查到的系统字体信息保留。
- iOS/Android 仅单窗口，多窗口请求被忽略。权威示例：上游 `crates/cpui/examples/windows.rs`。

## 3. 后台运行与消息泵

```rust
fn main() -> Result<(), cpui::Error> {
    cpui::run_in_background(Options::new("消息"), Messages::default())
}

impl App for Messages {
    fn update(&mut self, app: &mut AppControl<'_>) {
        let inbox = self.inbox.get_or_insert_with(|| {
            let (sender, inbox) = channel();
            let waker = app.waker();
            std::thread::spawn(move || {
                let _ = sender.send(Message::ShowHistory);
                waker.wake();
            });
            inbox
        });
        for message in inbox.try_iter() { /* open_window / quit … */ }
    }
}
```

- `update` 运行时机：启动时、`Waker` 唤醒时、窗口关闭后；无窗口也运行。
- `AppControl`：`waker()`、`open_window`、`close_window`、`request_close`、`hide_window`、`show_window`、`focus_window`、`focus_window_with_token`、`quit`。
- `ui.quit()` 与 `app.quit()` 均退出；重写 `update` 后默认保活，必须显式退出。
- macOS `app.reopened()`：Dock 图标被点击（无窗口时通常补开）；`LSUIElement` 隐藏 Dock 图标。
- iOS、Android、网页不提供 `run_in_background`。

## 4. 文件对话框 / 剪贴板 / 拖放

### 4.1 文件对话框（异步、不阻塞）

```rust
let dialog = FileDialog::open_files().filter("图片", &["png", "jpg"]);
ui.show_file_dialog("open", dialog);
// 之后某一帧：
if let Some(paths) = ui.file_dialog_result("open") { /* … */ }
```

- `show_file_dialog(key, dialog)` 在本帧结束后打开；取消时无结果；`file_dialog_outcome(key)` 区分取消与不可显示。
- 保存对话框、单选/多选与过滤器的完整构造器以 rustdoc 为准（待核实 #3）。

### 4.2 剪贴板

| 方法 | 用途 |
|---|---|
| `ui.copy_text(text)` | 写文本 |
| `ui.clipboard_text()` | 读文本（仅在用户明确要求时读） |
| `ui.clipboard_image()` | 读 PNG 图片与尺寸 |
| `ui.copy_image(image)` | 写图片（`ClipboardImage::from_png/from_bitmap`） |
| `response.pasted()` | 输入框发生粘贴（剪贴板只有图片时也为真） |

### 4.3 拖放

- 接收 OS 拖入：`dropped_files()`、`files_hovering()`；Win/macOS 另有 `dropped_text()`、`text_hovering()`，Linux 仅文件。落点用 `response.hovered()`；`text_input` 自动在落点插入文本。
- 拖出到 OS：`ui.drag_out(&response, || DragOut::text(..))`、`DragOut::files`、`DragOut::files_later(count, prepare)`；结束帧得 `DragEnd::Dropped/Cancelled`。表格中用 `row.response()` 作为拖源，单元格不会抢走按下。
- Windows 权限隔离：管理员进程收不到普通权限进程拖来的内容。

## 5. 窗口与系统能力清单

- 基础：`set_title`、`set_fullscreen`、`quit`、`window_size`、`window_position`、`set_window_position`、`set_window_size`、`monitors`、`window_monitor`（逻辑像素；Wayland 无位置且不可自定位，可用区即整屏）。
- 约束与层级：`Options::min_size/max_size`、`always_on_top`/`set_always_on_top`（Wayland/Web/移动端不支持）、`parent`。
- 标题栏：`integrated_title_bar`（仅 macOS 延伸内容 + `title_bar_insets` + `.drag_window()`）、`decorations(false)` 与每帧 `set_decorations`（Web/移动端无效；Win 透明窗口恒无边框）。
- 自绘按钮：`minimize_window`、`set_window_maximized`、`request_close`、`window_maximized`、`window_focused`、`show_window_menu(x,y)`、`.maximize_button()`（Win11 贴靠布局）、按住时 `drag_window()`。
- 特殊窗口：`transparent(true)`（X11 需合成管理器；需自绘背景）、`click_through(true)`/`set_click_through`、`focused(false)`、`skip_taskbar(true)`。
- 注意力：`request_attention(Attention::Critical)`/`cancel_attention()`、`set_badge(n)`/`clear_badge()`（Linux 无角标；Web/移动端均不支持；无变化调用零开销）。
- 原生句柄：`cpui::raw_window_handle::{HasWindowHandle, HasDisplayHandle}`（再导出 `raw-window-handle`）。
- 按键查询：`key_pressed(Key::Escape)`、`shortcut_pressed(Shortcut::command('s'))`、`take_key(Key::Enter)`（截留）、`back_pressed/forward_pressed`；组件/弹层已消费的键不再上报。
- 输入框编程接口：`text_selection(&input)`、`replace_text(&input, range, text)`、`select_text(&input, range)`（每次替换为独立撤销步骤）、`focus(&response)`、`clear_focus()`（占用期间每帧调用；IME 无法组字）、`.tab_stop(false)`。

## 6. cpui-desktop

### 6.1 单实例

```rust
let instance = match SingleInstance::acquire("com.example.notes") {
    Ok(Acquired::Held(instance)) => instance,
    Ok(Acquired::Forwarded) => return Ok(()),
    Err(error) => panic!("cannot tell whether another instance runs: {error}"),
};
```

- 必须在任何窗口打开前调用；名称用反写域名且全应用一致，按用户区分；`SingleInstance` 须全程持有，丢弃即释放名字。
- 平台机制：macOS/Linux/BSD 用文件锁 + `$XDG_RUNTIME_DIR`（或 `/tmp/cpui-<uid>`，权限 700）下 Unix 套接字；Windows 用拒绝其他用户写入的命名管道（名字含用户名、拒远程机器）；移动/Web 上 `acquire` 总是 Held。
- 转发：`instance.activations()` 返回 `Activation { args(), cwd(), activation_token() }`；`wake_with(app.waker())` 注册唤醒器（重复调用只保留第一个）；首个 wake 之前到达的 activation 也会返回。
- 路径处理：参数原样（非 UTF-8 不丢），相对路径拼 `cwd()`；只需文件用 `acquire_with(name, files)`。
- 错误：`Error::Unavailable`（无处放置占用）、`Error::Unreachable`（占用者无应答，如卡死；Windows 提权/非提权隔离）。继续运行会失去单实例保证。
- 重启顺序：先 `drop(instance.take())` → `spawn(current_exe + args_os)` → `app.quit()`。
- Windows 提权实例不接收普通权限启动；反向可以。其他本机用户可抢占同名管道，单实例不防多用户。
- macOS：Finder/Dock 重开只激活已有进程，不经参数；「打开方式」与拖到 Dock 的文件是系统事件而非启动参数。

### 6.2 全局快捷键

```rust
let shortcuts = GlobalShortcuts::new("com.example.Launcher")?;
let summon = Shortcut::parse("mod-shift-space").unwrap();
shortcuts.register(summon, "Bring the launcher forward")?;
// update():
shortcuts.wake_with(app.waker());
for event in shortcuts.events() {
    if let Event::Pressed(_) = event { app.focus_window(Window::MAIN); }
}
```

- 支持键：字母数字与 ``-=[]\;',./` ``、Backspace/Delete/Insert/方向键/Home/End/Enter/Tab/Space/Escape/PageUp/PageDown/F1–F12；其余 `Error::Unsupported`；被占用时 `Error::Taken`。
- 事件仅 `Event::Pressed(shortcut)`：无自动重复、无松开（Windows 限制）；`unregister` 与 drop 释放。
- 平台：macOS Carbon 热键（须主线程）；Windows `RegisterHotKey`（需交互式桌面会话，服务进程不可用）；X11 抓取按键（忽略 Caps/Num/Scroll Lock）；Wayland 走桌面 portal（需 portal 支持，wlroots portal 不支持；可能 `Event::Rejected`，用户可在系统设置改键）。
- Wayland 的 app_id 必须等于 desktop 文件名（去 `.desktop`），并安装到 `~/.local/share/applications` 或 `/usr/share/applications`，否则新 portal 拒绝。
- 系统保留键可能注册成功但永不送达（如 Linux Ctrl+Alt+F1–F12）。

### 6.3 托盘

```rust
Tray::new("com.example.Notes", &icon())?;
tray.set_tooltip("Notes");
tray.set_menu(&TrayMenu::new()
    .item(TrayItem::new("open", "Open Notes"))
    .separator()
    .item(TrayItem::new("quit", "Quit")));
tray.wake_with(app.waker());
// events(): TrayEvent::Clicked | TrayEvent::Menu(id)
```

- 生命周期：在 `App::update`（事件循环启动后、主线程）创建；图标 `Bitmap` 至少 32×32，可用 `from_rgba`/`from_png`；`set_icon` 更换；drop 移除。
- 菜单项支持 `.checked(bool)`、`.disabled(true)`；选中不会自行改变勾选，需重建菜单。
- 点击语义：macOS 左键开菜单（无 `Clicked`，无菜单时才 Clicked）、右键开菜单；Windows 左键 `Clicked`、右键菜单；Plasma 等左键 `Clicked`；GNOME 左键开菜单、双击才 `Clicked`。**菜单内必须保留打开窗口项**，macOS/GNOME 上它可能是唯一入口。
- 不可用：Windows 非交互会话、无 StatusNotifierItem 面板的 Linux（GNOME 需 AppIndicator 扩展）、macOS 非主线程、Android/iOS/Web 均返回 `Error::Unavailable`；回退方案是直接显示窗口。
- macOS 注意：托盘可能被刘海遮挡或被用户在系统设置关闭，且无查询接口；Windows 新图标可能进溢出区，Explorer 重启后会重新添加。

## 7. cpui-notify

### 7.1 基本用法

```rust
let notifications: Option<Result<Notifications, Error>> = None;
// ui 中惰性创建（waker 来自 ui.waker()）：
let n = self.notifications.get_or_insert_with(|| Notifications::new("Console", ui.waker()));
// 发送：
notifications.send("task-42", Notification::new("需要批准").body("要执行迁移吗？"))?;
// 点击（每帧排空）：
for key in notifications.clicked() { ui.focus_window(); open_task = Some(key); }
```

- 同 key 再发即替换；`remove(key)` 移除；`clear()` 清本应用全部（Linux 只能清本实例发送的）；退出前 `clear()` 可收回通知，否则系统保留。
- key 为字符串且随通知持久化，Windows 上超过 64 字符会被替换为哈希值。
- `Notification::silent(true)` 静音；`Notification::show_in_front(true)` 允许应用在前台时仍弹横幅（默认前台不显示；macOS/iOS 不保留进通知中心）。
- `Notifications` 可 `Arc` 跨线程共享，后台线程可直接发送。

### 7.2 权限与错误

- `permission() -> Permission::{Granted, Denied, Undetermined}`；`request_permission()` 异步询问，答复后 waker 唤醒重绘。
- macOS/iOS 只问一次；未请求时首次 `send` 会先询问；询问刚出现时状态可能显示 Denied，直到用户同意。Windows 不询问，用户在系统设置关闭即 Denied。Linux 无授权概念，恒 Granted。
- 拒绝时 `send -> Error::Denied`；其他错误：`Error::NotBundled`（macOS 非 app 包）、`Error::Unavailable`（无会话总线/通知服务或总线断开）、`Error::Unsupported`（Android/Web）、`Error::System`（系统侧拒绝，如未被 Launch Services 识别的临时 app 包）。

### 7.3 平台要点

- **macOS 13+**：`UNUserNotificationCenter`，需带 Bundle ID 的 `.app`；`cargo run` 裸进程返回 `NotBundled`。开发自测可手工组最小 app 包并 `codesign --force --sign -`（ad-hoc），不要放在 `/tmp`；cargo-packager 的 `identifier` 即 Bundle ID。
- **iOS 16+**：始终 app 包运行，仅需授权。
- **Windows 10+**：Toast 通知 + AppUserModelID；在 `cpui::run` 前设置进程 AUMID 则使用之，否则由 exe 名生成；`Notifications::new` 在 `HKCU\Software\Classes\AppUserModelId\<id>` 注册显示名，无需开始菜单快捷方式；卸载后注册表项残留，可由安装程序清理。应用退出后点击通知无法启动应用（无 COM 激活器）。
- **Linux/BSD**：`org.freedesktop.Notifications` 走会话总线（zbus，CPUI 因无障碍默认已带）；需通知守护进程（纯窗口管理器要自备）；发送异步、后台线程执行；NUL 字符被移除，超 64 KiB 截断；只接受服务当前所有者的点击。应用退出后点击无效果。
- **Android/Web**：`Error::Unsupported`。

### 7.4 Linux 桌面环境适配（待实测）

> ⚠️ 待核实：不同发行版与桌面（Ubuntu GNOME/Wayland、KDE Plasma、纯 X11 窗口管理器等）下，`cpui-desktop` 的 portal 全局快捷键、StatusNotifierItem 托盘、`cpui-notify` 通知守护进程的实际可用性与缺失时的具体降级表现，官方指南仅给原则性说明。交付 Linux 包前应在目标桌面环境实跑上游 `desktop`/`notify` 示例，并对照分发页 deb 运行时依赖（libx11、xcb、xkbcommon、wayland-client、fontconfig 等）确认。登记 #5，验证途径见 [doc-sources.md](../../../references/doc-sources.md) 第 3 节。

## 8. 相关

- 打包（macOS 公证、Windows 安装包、Linux 基线）：[delivery 参考](../../delivery/references/packaging-and-quality.md)
- 弹层与窗口内对话框：[overlays-and-actions.md](../../overlays-actions/references/overlays-and-actions.md)
- 官方页面：<https://cpui.io/zh-cn/guides/desktop/>、<https://cpui.io/zh-cn/guides/notifications/>
