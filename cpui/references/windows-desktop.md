# 窗口系统与桌面集成（windows-desktop）

> 所属技能：[cpui](../SKILL.md)（单一技能结构；本文为主题参考文档）

## 1. 目标

处理 CPUI 应用与操作系统窗口/桌面外壳之间的全部交互：应用内多窗口、无窗口驻留、系统对话框与剪贴板拖放、以及 `cpui-desktop` / `cpui-notify` 两个可选 crate。

## 2. 适用 / 不适用

- 适用：多窗口与父子窗口、托盘/后台应用、单实例转发参数、全局快捷键、原生文件对话框、剪贴板、OS 拖放、无边框/透明/置顶、任务栏角标与提醒、系统通知。
- 不适用：
  - 窗口内的弹层（对话框/菜单/Toast）→ [overlays-actions](./overlays-actions.md)；
  - 打包安装包与签名公证 → [delivery](./delivery.md)。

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

- 构造器（v0.4.3 `file_dialog.rs` 已核对）：`FileDialog::open_file()`（单选）、`open_files()`（多选）、`open_folder()`（选目录）、`save_file()`（保存）；链式 `.title(impl Into<String>)`、`.directory(impl Into<PathBuf>)`、`.file_name(impl Into<String>)`、`.filter(name: impl Into<String>, extensions: &[&str])`。
- 结果：`ui.file_dialog_result(key) -> Option<&[PathBuf]>`；`ui.file_dialog_outcome(key) -> Option<FileDialogOutcome<'_>>`，其中 `FileDialogOutcome` 为 `#[non_exhaustive]` 枚举：`Chosen(&[PathBuf])` / `Cancelled` / `Unavailable`（系统无法显示或调用失败），匹配时保留 `_ =>` 分支。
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

依赖：`cpui-desktop = "0.4.3"`（六个 crate 均已独立发布 0.4.3，见 [doc-sources.md](./doc-sources.md) 2.5 节 #2）。

- **SingleInstance**：`main` 最先 `SingleInstance::acquire("com.example.app")`；`Ok(Acquired::Held(instance))` 成为实例，`Ok(Acquired::Forwarded)` 表示参数已转交已有实例、本进程直接返回；`Err(Error::Unavailable | Error::Unreachable)` 由应用决定是否继续运行（会失去单实例保证，应提示或记日志）。实例须全程保存；重启应用先 `drop(instance)` 再 spawn 新进程，否则新进程会 Forwarded 后退出。
- 转发内容：后续启动的 `args()`（不含程序名）、`cwd()`、`activation_token()`；在 `App::update` 中先 `instance.wake_with(app.waker())`，再 `instance.activations()` 排空；相对路径要 `cwd().join(arg)`；非 UTF-8 参数原样保留；只转发文件可用 `acquire_with(name, files)`。
- 前台聚焦：`app.focus_window_with_token(Window::MAIN, activation.activation_token())`；Windows 借此获得前台许可，Wayland 借此通过 `xdg_activation_v1` 抬窗（无令牌时仅请求注意）。
- **GlobalShortcuts**：`GlobalShortcuts::new("com.example.Launcher")?` 一次创建并保存；`register(Shortcut::parse("mod-shift-space").unwrap(), "描述")`，占用时 `Error::Taken`；`events()` 仅在按下时返回 `Event::Pressed(shortcut)`（无重复、无松开事件）；`unregister`/丢弃释放。不支持平台返回 `Error::Unavailable`（Android/iOS/网页、无显示服务、Wayland portal 不支持、macOS 非主线程）。Wayland 下可能收到 `Event::Rejected(shortcut)`，且用户可能改键，展示快捷键应引导到系统设置；desktop 文件须与 app_id 同名并安装到 `~/.local/share/applications` 或 `/usr/share/applications`。
- **Tray**：在事件循环启动后的 `App::update` 中 `Tray::new("com.example.Notes", &icon())`（macOS 必须主线程）；图标为至少 32×32 的 `Bitmap`（16–32 缩放；macOS 纯黑+透明为模板图像）；`set_tooltip`、`set_menu(&TrayMenu::new().item(TrayItem::new("id","文字").checked(bool).disabled(bool)).separator())`；`wake_with` + `events()` 处理 `TrayEvent::Clicked` 与 `TrayEvent::Menu(id)`；丢弃即移除。各平台点击语义不同（macOS/GNOME 左键可能直接开菜单而不产生 Clicked），因此**菜单中必须同时放「打开窗口」项**。无托盘位置时返回 `Error::Unavailable`，后台优先的程序应回退为显示窗口。

### 4.6 cpui-notify：系统通知

依赖 `cpui-notify = "0.4.3"`，支持标题/正文/图标、动作按钮、文本回复与点击回调；不支持或无通知守护进程的环境需要显式降级。具体 API 与各平台行为见 [references/windows-desktop.md](#deep-reference) 与[系统通知指南](https://cpui.io/zh-cn/guides/notifications/)。

## 5. 常见问题

- **最后一个窗口关掉程序就退出**：这是默认行为；需要驻留就重写 `App::update` 并自己控制 `quit`，或直接用 `run_in_background`。
- **Wayland 窗口不能定位/不能隐藏/focus 只闪烁**：协议限制，使用 activation token 与用户操作，不要依赖固定坐标。
- **单实例在 Windows 提权场景报 Unreachable**：提权实例不接收普通权限启动的参数（UAC 边界），需用户统一权限；同一机器其他用户也可能抢占同名管道，单实例只防自己启动两次。
- **全局快捷键注册成功但收不到**：系统保留键（如 Linux Ctrl+Alt+F1…F12）会被系统先处理；Wayland 以 `Rejected` 事件为准。
- **托盘图标找不到**：Windows 可能进溢出区、GNOME 需 AppIndicator 扩展、macOS 刘海可能隐藏且无法查询；务必在菜单/Dock 保留入口。
- **文件对话框结果晚一帧**：`show_file_dialog` 帧末才打开，结果在之后某帧由 `file_dialog_result` 返回，属正常异步流程。

## 6. 参考

- 平台细节、代码片段与降级矩阵：[references/windows-desktop.md](#deep-reference)
- 官方指南：[窗口（主指南 §10）](https://cpui.io/zh-cn/guides/guide/#_10-窗口)、[桌面集成](https://cpui.io/zh-cn/guides/desktop/)、[系统通知](https://cpui.io/zh-cn/guides/notifications/)

---

<a id="deep-reference"></a>
## 附录：桌面集成与系统通知参考

### 1. 能力分层

| 能力 | 来源 | 关键类型/方法 |
|---|---|---|
| 多窗口、窗口装饰、文件对话框、剪贴板、OS 拖放、提醒角标 | `cpui` 核心 | `Ui` / `AppControl` / `Window` / `Options` / `FileDialog` / `DragOut` |
| 单实例、全局快捷键、托盘 | `cpui-desktop = "0.4.3"` | `SingleInstance` / `GlobalShortcuts` / `Tray` |
| 系统通知 | `cpui-notify = "0.4.3"` | `Notifications` / `Notification` / `Permission` |

> 已核实（2026-12-25，crates.io API）：`cpui-desktop`、`cpui-notify` 与 `cpui-test`、`cpui-icons`、`cpui-render` 均独立发布且最新版同为 **0.4.3**（2026-12-21 同批发布），上表依赖写法可直接从 crates.io 拉取，见 [doc-sources.md](./doc-sources.md) 第 2.5 节 #2。

### 2. 多窗口速查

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

### 3. 后台运行与消息泵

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

### 4. 文件对话框 / 剪贴板 / 拖放

#### 4.1 文件对话框（异步、不阻塞）

```rust
let dialog = FileDialog::open_files().filter("图片", &["png", "jpg"]);
ui.show_file_dialog("open", dialog);
// 之后某一帧：
if let Some(paths) = ui.file_dialog_result("open") { /* … */ }
```

- `show_file_dialog(key: impl Hash, dialog: FileDialog)` 在本帧结束后打开；取消时 `file_dialog_result` 为 `None`；`file_dialog_outcome(key)` 返回 `Chosen(&[PathBuf])`/`Cancelled`/`Unavailable`（`#[non_exhaustive]`）。
- 构造器与过滤器已对照 v0.4.3 源码：`open_file/open_files/open_folder/save_file` + `.title/.directory/.file_name/.filter(name, &["ext"])`，见本文 4.1 与 [doc-sources.md](./doc-sources.md) 2.5 #3。

#### 4.2 剪贴板

| 方法 | 用途 |
|---|---|
| `ui.copy_text(text)` | 写文本 |
| `ui.clipboard_text()` | 读文本（仅在用户明确要求时读） |
| `ui.clipboard_image()` | 读 PNG 图片与尺寸 |
| `ui.copy_image(image)` | 写图片（`ClipboardImage::from_png/from_bitmap`） |
| `response.pasted()` | 输入框发生粘贴（剪贴板只有图片时也为真） |

#### 4.3 拖放

- 接收 OS 拖入：`dropped_files()`、`files_hovering()`；Win/macOS 另有 `dropped_text()`、`text_hovering()`，Linux 仅文件。落点用 `response.hovered()`；`text_input` 自动在落点插入文本。
- 拖出到 OS：`ui.drag_out(&response, || DragOut::text(..))`、`DragOut::files`、`DragOut::files_later(count, prepare)`；结束帧得 `DragEnd::Dropped/Cancelled`。表格中用 `row.response()` 作为拖源，单元格不会抢走按下。
- Windows 权限隔离：管理员进程收不到普通权限进程拖来的内容。

### 5. 窗口与系统能力清单

- 基础：`set_title`、`set_fullscreen`、`quit`、`window_size`、`window_position`、`set_window_position`、`set_window_size`、`monitors`、`window_monitor`（逻辑像素；Wayland 无位置且不可自定位，可用区即整屏）。
- 约束与层级：`Options::min_size/max_size`、`always_on_top`/`set_always_on_top`（Wayland/Web/移动端不支持）、`parent`。
- 标题栏：`integrated_title_bar`（仅 macOS 延伸内容 + `title_bar_insets` + `.drag_window()`）、`decorations(false)` 与每帧 `set_decorations`（Web/移动端无效；Win 透明窗口恒无边框）。
- 自绘按钮：`minimize_window`、`set_window_maximized`、`request_close`、`window_maximized`、`window_focused`、`show_window_menu(x,y)`、`.maximize_button()`（Win11 贴靠布局）、按住时 `drag_window()`。
- 特殊窗口：`transparent(true)`（X11 需合成管理器；需自绘背景）、`click_through(true)`/`set_click_through`、`focused(false)`、`skip_taskbar(true)`。
- 注意力：`request_attention(Attention::Critical)`/`cancel_attention()`、`set_badge(n)`/`clear_badge()`（Linux 无角标；Web/移动端均不支持；无变化调用零开销）。
- 原生句柄：`cpui::raw_window_handle::{HasWindowHandle, HasDisplayHandle}`（再导出 `raw-window-handle`）。
- 按键查询：`key_pressed(Key::Escape)`、`shortcut_pressed(Shortcut::command('s'))`、`take_key(Key::Enter)`（截留）、`back_pressed/forward_pressed`；组件/弹层已消费的键不再上报。
- 输入框编程接口：`text_selection(&input)`、`replace_text(&input, range, text)`、`select_text(&input, range)`（每次替换为独立撤销步骤）、`focus(&response)`、`clear_focus()`（占用期间每帧调用；IME 无法组字）、`.tab_stop(false)`。

### 6. cpui-desktop

#### 6.1 单实例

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

#### 6.2 全局快捷键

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

#### 6.3 托盘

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

### 7. cpui-notify

#### 7.1 基本用法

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

#### 7.2 权限与错误

- `permission() -> Permission::{Granted, Denied, Undetermined}`；`request_permission()` 异步询问，答复后 waker 唤醒重绘。
- macOS/iOS 只问一次；未请求时首次 `send` 会先询问；询问刚出现时状态可能显示 Denied，直到用户同意。Windows 不询问，用户在系统设置关闭即 Denied。Linux 无授权概念，恒 Granted。
- 拒绝时 `send -> Error::Denied`；其他错误：`Error::NotBundled`（macOS 非 app 包）、`Error::Unavailable`（无会话总线/通知服务或总线断开）、`Error::Unsupported`（Android/Web）、`Error::System`（系统侧拒绝，如未被 Launch Services 识别的临时 app 包）。

#### 7.3 平台要点

- **macOS 13+**：`UNUserNotificationCenter`，需带 Bundle ID 的 `.app`；`cargo run` 裸进程返回 `NotBundled`。开发自测可手工组最小 app 包并 `codesign --force --sign -`（ad-hoc），不要放在 `/tmp`；cargo-packager 的 `identifier` 即 Bundle ID。
- **iOS 16+**：始终 app 包运行，仅需授权。
- **Windows 10+**：Toast 通知 + AppUserModelID；在 `cpui::run` 前设置进程 AUMID 则使用之，否则由 exe 名生成；`Notifications::new` 在 `HKCU\Software\Classes\AppUserModelId\<id>` 注册显示名，无需开始菜单快捷方式；卸载后注册表项残留，可由安装程序清理。应用退出后点击通知无法启动应用（无 COM 激活器）。
- **Linux/BSD**：`org.freedesktop.Notifications` 走会话总线（zbus，CPUI 因无障碍默认已带）；需通知守护进程（纯窗口管理器要自备）；发送异步、后台线程执行；NUL 字符被移除，超 64 KiB 截断；只接受服务当前所有者的点击。应用退出后点击无效果。
- **Android/Web**：`Error::Unsupported`。

#### 7.4 Linux 桌面环境适配（待实测）

> ⚠️ 待核实：doc-sources 第 3 节第 1 条（原 #5，仅剩真实桌面实测，A 类资料核对已完成）——v0.4.3 的 CI 已在 Ubuntu 跑 `cargo test --workspace --all-features`，并通过 `scripts/portal-test.sh --all-features` 在 `dbus-run-session` 中用 `scripts/mock_portal.py`（模拟桌面门户：外观/字体设置、文件对话框、全局快捷键）与 `scripts/mock_status_notifier.py`（模拟 StatusNotifier 面板）执行 `cargo test -p cpui --lib platform::linux -- --include-ignored` 及 `cpui-desktop` 的 `portal`/`tray` 忽略测试——即门户/托盘协议路径有模拟环境自动化覆盖；但**真实发行版与桌面（GNOME/Wayland、KDE Plasma、纯 X11 窗口管理器）上的可用性、缺失门户或通知守护进程时的具体降级表现仍未实测**。交付 Linux 包前应在目标桌面实跑上游桌面/通知示例，并对照分发页 deb 运行时依赖（libx11、xcb、xkbcommon、wayland-client、fontconfig 等）确认。已完成的 CI/源码核对与验证途径见 [doc-sources.md](./doc-sources.md) 2.5 节 #5 与第 3 节。

### 8. 相关

- 打包（macOS 公证、Windows 安装包、Linux 基线）：[delivery 参考](./delivery.md)
- 弹层与窗口内对话框：[overlays-actions.md](./overlays-actions.md)
- 官方页面：<https://cpui.io/zh-cn/guides/desktop/>、<https://cpui.io/zh-cn/guides/notifications/>
