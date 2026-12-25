# 应用骨架、帧模型与后台任务（CPUI 0.4.3）

> 所属技能：[cpui](../SKILL.md)（单一技能结构；本文为主题参考文档）。本主题参考负责"应用如何启动、状态如何驱动帧、后台工作如何回到 UI"。具体组件见 [widgets-forms](./widgets-forms.md)，窗口/多窗口/托盘能力见 [windows-desktop](./windows-desktop.md)，测试见 [testing](./testing.md)。

## 1. 目标

产出可 `cargo run` 的 CPUI 应用骨架，并让开发者正确理解立即模式的执行模型：**状态在应用、描述每帧重建、事件以返回值处理、空闲不绘制、后台线程经通道与 Waker 回投**。

## 2. 适用与不适用

**适用**

- 新建项目：`Cargo.toml` 依赖、Rust 版本确认、`main` 与 `cpui::run` 骨架。
- 定义 `App` 结构体与 `ui` 方法，组织应用状态字段。
- 解释/修复刷新问题：改了状态界面不更新、闭包代码一帧执行两次、计数器重复累加、动画不动、时钟不跳。
- 接入后台任务：`std::thread` + `mpsc` + `ui.waker()` / `AppControl::waker()`。
- 托盘/菜单栏式无窗口应用：`cpui::run_in_background`、`App::update`、`AppControl` 窗口与退出控制。

**不适用**

- 单个组件参数与表单校验 → [widgets-forms](./widgets-forms.md)。
- 布局错位、尺寸与滚动 → [layout](./layout.md)。
- 多窗口 API、文件对话框、剪贴板、通知、托盘 crate → [windows-desktop](./windows-desktop.md)（本主题参考只讲 `AppControl` 的帧循环角色）。
- 打包发布 → [delivery](./delivery.md)。

## 3. 动手前确认

1. CPUI 版本（基线 `0.4.3`）与 Rust 工具链（`rustc --version` ≥ 1.89）。
2. 目标平台（macOS/Windows/Linux 已验证；iOS/Android 实验性；无 Web 正式支持）。
3. 是否需要可选 feature：`jpeg`/`webp`（图片）、`i18n`（多语言）、`word-break`（东南亚文字断行）。
4. 应用形态：单窗口（`run`）还是后台常驻 + 可开关窗口（`run_in_background`）。
5. 是否有耗时工作（IO/网络/计算）——有则规划通道与线程，禁止在 `ui` 中阻塞。

## 4. 工作流

### 步骤 1：建 crate 并声明依赖

```bash
cargo new my-cpui-app && cd my-cpui-app
rustc --version   # 需要 >= 1.89
```

```toml
# Cargo.toml
[package]
name = "my-cpui-app"
version = "0.1.0"
edition = "2021"

[dependencies]
cpui = "0.4.3"
# 需要图片/多语言时：
# cpui = { version = "0.4.3", features = ["jpeg", "webp", "i18n"] }
```

应用 crate 可用稳定的 edition（不必与上游 workspace 一样用 2024）；MSRV 是 Rust 1.89。Linux 开发机还需系统开发库（X11/Wayland/fontconfig 等，按 [delivery](./delivery.md) 与官方分发页安装）。

### 步骤 2：写最小可运行应用

```rust
use cpui::{App, Options, Ui};

#[derive(Default)]
struct Counter {
    count: u32,
}

impl App for Counter {
    fn ui(&mut self, ui: &mut Ui<'_>) {
        ui.column().p(24).gap(12).children(|ui| {
            ui.heading(format_args!("已点击 {} 次", self.count));
            if ui.button("加一").primary().clicked() {
                self.count += 1; // 唯一的一次性副作用位置：事件 if 块
            }
        });
    }
}

fn main() -> Result<(), cpui::Error> {
    cpui::run(
        Options::new("我的第一个 CPUI 应用").size(360, 200),
        Counter::default(),
    )
}
```

运行：`cargo run`。窗口标题、初始尺寸、最小尺寸、图标、深浅色、字体都在 `Options` 上链式设置；也可用 `Options::default()`。

### 步骤 3：按三条更新规则审查代码

| 规则 | 检查点 | 违反后的典型症状 |
|---|---|---|
| 状态归应用 | 输入值是否为 `self` 字段并以 `&mut` 传入；有没有试图持有组件对象 | 文字不随数据变、借用冲突、无法跨帧保留 |
| 只在需要时绘制 | 动画是否调用 `request_repaint`；延时刷新是否用 `request_repaint_after`；后台线程是否 `Waker::wake` | 动画/时钟卡住、后台完成后界面不刷新 |
| 一帧可能跑两次 | 一次性副作用是否只放在 `clicked()` 等事件 `if` 块；`ui` 描述代码是否幂等 | 一次点击计数 +2、请求发两次、日志重复 |

### 步骤 4：接入后台任务（通道 + Waker）

耗时工作放 `std::thread`，结果走 `mpsc`；线程结束时调用从 `ui.waker()` 取得的 `Waker::wake()` 唤醒事件循环；在 `ui` 中用 `try_recv` **排空**消息并写入状态。完整模板与注意事项见 [app-fundamentals.md](#deep-reference) 第 4 节。要点：

- `Waker` 可 `clone` 并 `move` 进线程；不要把 `Ui` 或组件引用跨线程传递。
- 通道接收端存为应用字段（如 `pending: Option<Receiver<Msg>>`），消息处理保持非阻塞（`try_recv`/`try_iter`）。
- 按钮可用 `.loading(bool)` 表达进行中状态，进行中可 `.disabled(true)` 防止重复发起。

### 步骤 5（可选）：后台常驻形态

托盘/菜单栏/监听套接字类应用用 `cpui::run_in_background(Options, App)` 启动（不打开窗口），实现 `App::update(&mut self, app: &mut AppControl<'_>)`：

- 启动时、被 `Waker` 唤醒时、窗口关闭后运行；在其中排空通道消息。
- `app.open_window(Window::named("history"), options)` 打开/前置窗口，`Window::MAIN` 表示主窗口；另有 `close_window`、`request_close`（先触发 `App::close_requested`）、`hide_window`/`show_window`、`focus_window`、`quit`、`reopened`。
- 默认行为：没有窗口打开时 `update` 后退出；**一旦改写 `update`，应用会持续运行**，必须在合适分支调用 `app.quit()` 或 `ui.quit()`。
- `run_in_background` 在 iOS、Android、网页上不提供。

### 步骤 6：验证

1. `cargo run`：窗口显示、按钮点击计数正确（连点不重复加分）。
2. 观察空闲 CPU：无动画/无输入时窗口不重绘（可用系统监视器或 `CPUI_TRACE` 辅助，见 [delivery](./delivery.md)）。
3. 后台任务示例：点击按钮后约 1 秒出现结果，期间 UI 可拖动、不卡死。
4. 复杂交互建议补 `cpui-test` 自动化测试，见 [testing](./testing.md)。

## 5. 常见问题速查

| 问题 | 原因与处理 |
|---|---|
| 修改了字段但界面没变 | CPUI 空闲不绘制：确认状态修改发生在事件处理中（框架会自动请求帧）；若来自后台线程，必须 `Waker::wake()`；动画用 `request_repaint()` |
| 一次点击计数增加两次 / 请求发两遍 | 把副作用移出 `ui` 主体——帧内 `ui` 可能执行两次，只有 `clicked()` 等结果在第一次返回；副作用放进事件 `if` 块或 `App::update` |
| 闭包借用 `ui` 编译错误 | builder 在放入前一直借用 `ui`；组件声明一条语句完成；需要后续读取用 `.response()` 存 `Response`；闭包写成语句块 |
| 后台线程里不能更新标签文字 | 线程不接触 `Ui`；发消息给应用，在 `ui`/`update` 中接收并改 `self` 字段 |
| 最后一个窗口关闭后应用不退 | 实现了 `App::update` 后默认不自动退出；在关闭逻辑/消息中调用 `app.quit()`，或恢复"不重写 update"的默认生命周期 |
| 时钟/秒表不动 | 用 `ui.request_repaint_after(Duration::from_secs(1))` 安排下一帧，或用动画/时间驱动；不要用线程 sleep 阻塞 UI |
| Linux 编译报缺 xcb/wayland 头文件 | 安装 X11/xcb/xkbcommon/Wayland/fontconfig 开发包；具体包名见官方分发页与 [delivery](./delivery.md) |

## 6. 参考

- 深度参考：[app-fundamentals.md](#deep-reference)（`Options`/`App` 方法、重绘调度、后台任务与后台模式完整模板）
- 共享概念：[core-concepts.md](./core-concepts.md)
- 官方入门指南 §1–3、§8、§10：<https://cpui.io/zh-cn/guides/guide/>
- 可运行示例：上游 `crates/cpui/examples/hello.rs`、`windows.rs`（`cargo run --release -p cpui --example hello`）
- 精确方法签名以 `cargo doc -p cpui --open` 为准；2026-12-25 已完成的 v0.4.3 tag 源码签名复核见 [doc-sources.md](./doc-sources.md) 2.5 节，仅剩真实桌面实测项见该文件第 3 节。

---

<a id="deep-reference"></a>
## 附录：应用生命周期、重绘调度与并发模式

### 1. 依赖与最小工程

```toml
[package]
name = "my-cpui-app"
version = "0.1.0"
edition = "2021"

[dependencies]
cpui = "0.4.3"

# 可选：
# cpui = { version = "0.4.3", features = ["jpeg", "webp", "i18n", "word-break"] }
```

- Rust ≥ 1.89；CPUI 上游 workspace 使用 edition 2024，但应用 crate 不要求 2024。
- 纯 CPU 渲染：不需要安装 GPU 驱动或图形 SDK；Linux 构建依赖 X11/XCB、xkbcommon、Wayland（客户端库）、fontconfig 等系统库的开发文件，按发行版安装（如 Debian/Ubuntu 上的 `libx11-dev libx11-xcb-dev libxcb1-dev libxkbcommon-dev libwayland-dev libfontconfig1-dev`，完整运行时依赖以官方分发页 deb 清单为准）。
- 参考上游 `hello` 示例验证工具链：克隆 <https://github.com/DEEIX-AI/cpui> 后 `cargo run --release -p cpui --example hello`。

### 2. `Options`：窗口与应用选项

`cpui::run(options, app)` 与 `cpui::run_in_background(options, app)` 的第一个参数都是 `Options`。指南与 README 中出现的设置：

| 设置 | 写法（示例） | 说明 |
|---|---|---|
| 标题 | `Options::new("计数器")` | `Options::new` 接收标题；也可用 `Options::default()` 后链式设置 |
| 初始尺寸 | `.size(360, 200)` | 逻辑像素宽高 |
| 最小尺寸 | `.min_size(w, h)`（方法名以 rustdoc 为准） | 限制窗口缩放下限 |
| 图标 | `.icon(bitmap)` | 窗口图标（Windows/Linux 标题栏）；`Bitmap::from_png` 解码失败应回退默认选项，不能阻止启动 |
| 外观 | 初始深浅色相关选项；运行时用 `ui.set_appearance(Appearance::Light/Dark/System)` | 见 [theme-i18n](./theme-i18n.md) |
| 字体 | 字体相关链式选项 | 字体族/字号/特性的完整 API 见主题指南与 rustdoc |

发布 Windows 桌面程序时，在 `main.rs` 顶部加 `#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]`，让 release 版不弹控制台（debug 保留控制台以便 `eprintln!`）。详见 [delivery](./delivery.md)。

### 3. `App` trait 与控制对象

指南明确出现的 trait 方法与宿主类型：

| 成员 | 签名形态（来自指南） | 职责 |
|---|---|---|
| `ui` | `fn ui(&mut self, ui: &mut Ui<'_>)` | **唯一必须实现**的方法；每帧重建完整界面 |
| `update` | `fn update(&mut self, app: &mut AppControl<'_>)` | 应用启动时、被 `Waker` 唤醒时、窗口关闭后运行；后台模式的消息泵与窗口调度入口 |
| `close_requested` | 关闭流程中被调用（参数/返回以 rustdoc 为准） | `app.request_close(window)` 会先询问它，可拦截关闭 |

`AppControl<'_>` 上指南明确出现的方法：`waker() -> Waker`、`open_window(Window, Options)`、`close_window(Window)`、`request_close(Window)`、`hide_window(Window)`、`show_window(Window)`、`focus_window(Window)`、`quit()`、`reopened() -> bool`。`Window::MAIN` 表示主窗口，`Window::named("history")` 创建命名窗口键。

`Ui<'_>` 上与帧调度/宿主相关的方法：`waker()`（取得唤醒器，供本次 `ui` 中发起的线程使用）、`request_repaint()`、`request_repaint_after(Duration)`、`quit()`、`scale_factor()`、`font_system()`，以及组件工厂方法（见各主题参考）。

> 上表中未给出完整签名的方法（参数类型、返回值、`App` 是否还有其他生命周期方法）以 `cargo doc -p cpui` 为准；`Waker`、`run_in_background`、`App::close_requested`、`AppControl::open_window` 等已核对签名见 [doc-sources.md](./doc-sources.md) 2.5 节 #3。

### 4. 后台任务标准模式：通道 + `Waker`

官方入门指南第 8 节模板（保留原始 API 名称）：

```rust
use std::sync::mpsc::{Receiver, channel};
use std::time::Duration;
use cpui::{App, Ui};

#[derive(Default)]
struct Loader {
    pending: Option<Receiver<String>>,
    text: Option<String>,
}

impl App for Loader {
    fn ui(&mut self, ui: &mut Ui<'_>) {
        // 非阻塞排空：线程完成后 Waker 唤醒，ui 再跑时在此取结果
        if let Some(text) = self.pending.as_ref().and_then(|r| r.try_recv().ok()) {
            self.text = Some(text);
            self.pending = None;
        }

        let loading = self.pending.is_some();

        // 一次性副作用放在 clicked() 块内（帧可能双跑，但点击结果只返回一次）
        if ui.button("加载").loading(loading).clicked() {
            let (sender, receiver) = channel();
            let waker = ui.waker();
            std::thread::spawn(move || {
                std::thread::sleep(Duration::from_secs(1)); // 模拟 IO
                let _ = sender.send(String::from("加载完成"));
                waker.wake(); // 唤醒事件循环 → 再跑一帧 ui
            });
            self.pending = Some(receiver);
        }

        match &self.text {
            Some(text) => ui.text(text),
            None => ui.text(if loading { "正在加载…" } else { "尚未加载" }),
        };
    }
}
```

工程要点：

1. **线程不碰 UI**：`Ui`、组件 builder、`AppControl` 都不是跨线程 UI 句柄；线程只持有 `Sender` 与 `Waker`。
2. **`Waker` 是唤醒句柄**：`ui.waker()` / `app.waker()` 获取，可 clone 进多个线程；完成后 `waker.wake()` 请求一帧。
3. **接收端存应用字段**：用 `Option<Receiver<_>>`、`Vec<Receiver<_>>` 或统一的 inbox 枚举；每帧 `try_recv`/`try_iter` 排空，避免消息积压。
4. **背压与取消**：标准库 `mpsc` 无界；高吞吐场景可换 `crossbeam-channel` 等并自行设计丢弃/合并；任务取消用取消标志或丢弃 `Receiver`（发送失败即知接收端离开）。
5. **异步生态**：可在独立线程跑 tokio 等 runtime，把结果转发到 `mpsc` 后同样 `wake()`；不要在 CPUI 帧调用栈里 block_on。
6. **加载态 UI**：按钮 `.loading(true)` 显示忙碌；配合 `.disabled(loading)` 防重入；列表/页面级加载用 `spinner`、`progress(None)` 或 `empty` 组件。

### 5. 重绘调度决策表

| 场景 | 机制 | 备注 |
|---|---|---|
| 用户输入/点击/窗口尺寸变化 | 框架自动调度帧 | 无需手动请求 |
| 后台线程收到消息 | `Waker::wake()` | 在 `ui`/`update` 中取消息并改状态 |
| 持续动画（每帧都变） | `ui.request_repaint()` | 动画/过渡进行时框架通常已自动连续绘制；自定义 canvas 动画按需要显式请求 |
| 定时刷新（秒表/时钟） | `ui.request_repaint_after(Duration)` | 到点后再画一帧；避免固定 16ms 轮询 |
| 延时 Tooltip/过渡 | 框架内部计时 | 应用一般无需处理 |
| 离屏/测试渲染 | `Offscreen` / `cpui-test` 自己的时钟 | 见 [testing](./testing.md) |

性能原则：空闲窗口不绘制、不占 CPU；稳定帧不做堆分配。不要用 `loop { ui.request_repaint() }` 式无条件全速重绘，会破坏 CPUI 的低占用优势。

### 6. 无窗口后台应用（托盘/菜单栏/守护式 UI）

官方指南第 10 节模板：

```rust
use std::sync::mpsc::{Receiver, channel};
use cpui::{App, AppControl, Options, Ui, Window};

enum Message {
    ShowHistory,
    Quit,
}

#[derive(Default)]
struct Messages {
    inbox: Option<Receiver<Message>>,
}

impl App for Messages {
    fn ui(&mut self, ui: &mut Ui<'_>) {
        ui.text("最近的消息");
    }

    fn update(&mut self, app: &mut AppControl<'_>) {
        let inbox = self.inbox.get_or_insert_with(|| {
            let (sender, inbox) = channel();
            let waker = app.waker();
            // 把 sender/waker 交给托盘点击处理或监听线程
            std::thread::spawn(move || {
                let _ = sender.send(Message::ShowHistory);
                waker.wake();
            });
            inbox
        });

        for message in inbox.try_iter() {
            match message {
                Message::ShowHistory => {
                    let options = Options::new("历史").size(360, 480);
                    app.open_window(Window::named("history"), options);
                }
                Message::Quit => app.quit(),
            }
        }
    }
}

fn main() -> Result<(), cpui::Error> {
    cpui::run_in_background(Options::new("消息"), Messages::default())
}
```

生命周期语义（指南原文要点）：

- `update` 在**应用启动时**、**被 `Waker` 唤醒时**和**有窗口关闭后**运行；没有窗口打开时也会运行。
- 默认（不重写 `update`）在没有窗口打开时退出，因此最后一个窗口关闭后应用结束；**重写 `update` 后应用会一直运行，直到 `app.quit()` 或 `ui.quit()`**。
- `app.open_window(window, options)`：打开新窗口，或把已打开窗口移到最前；也可重新打开 `Window::MAIN`。
- `app.request_close(window)`：先询问 `App::close_requested` 再关闭；`close_window` 直接关闭。
- 窗口关闭后，其窗口、渲染器与缓冲区随之释放；最后一个窗口关闭时字形缓存也释放；首个窗口查到的系统字体信息会保留给后续窗口。
- macOS：点击程序坞图标时 `app.reopened()` 为真，通常在无窗口时开一个窗口；`Info.plist` 设 `LSUIElement` 可隐藏程序坞图标（托盘应用）。
- iOS、Android 和网页**不提供** `run_in_background`。
- 托盘图标、全局快捷键、单实例由 `cpui-desktop` 提供，系统通知由 `cpui-notify` 提供，见 [windows-desktop](./windows-desktop.md)。

### 7. 帧双跑下的代码放置规则

| 代码类型 | 推荐位置 | 原因 |
|---|---|---|
| 修改 `self` 状态以响应点击/提交 | `if ui.button(..).clicked()` / `if input.changed()` 块内 | 交互结果只在帧的第一次构建返回，事件块只执行一次 |
| 发请求、写文件、打印日志、埋点 | 事件块、`App::update`、后台线程 | 避免帧双跑导致重复副作用 |
| 纯界面描述（组件、样式、读取状态） | `ui` 主体 | 幂等，可安全执行两次 |
| 接收通道消息 | `ui` 开头或 `update` 中 `try_recv`/`try_iter` 排空 | 消息在两次构建间不会重复取出（已从 Receiver 移除） |
| 动画推进 | 由框架时钟/`request_repaint_after` 驱动 | 不要在描述代码里做递增计数式"假动画" |

### 8. 延伸阅读

- [核心概念：帧模型与身份](./core-concepts.md)
- [窗口与桌面集成主题参考](./windows-desktop.md)
- [测试主题参考（模拟帧与时间）](./testing.md)
- 官方指南：<https://cpui.io/zh-cn/guides/guide/>（§3 更新模型、§8 后台任务、§10 窗口）
- 上游示例：`hello.rs`、`windows.rs`
