# 应用生命周期、重绘调度与并发模式

> 属于 [cpui-app-fundamentals](../SKILL.md)。本文件把入门指南第 1–3、8、10 节中与"应用骨架/帧/线程/后台运行"相关的内容展开。组件与布局不在此重复。

## 1. 依赖与最小工程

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

## 2. `Options`：窗口与应用选项

`cpui::run(options, app)` 与 `cpui::run_in_background(options, app)` 的第一个参数都是 `Options`。指南与 README 中出现的设置：

| 设置 | 写法（示例） | 说明 |
|---|---|---|
| 标题 | `Options::new("计数器")` | `Options::new` 接收标题；也可用 `Options::default()` 后链式设置 |
| 初始尺寸 | `.size(360, 200)` | 逻辑像素宽高 |
| 最小尺寸 | `.min_size(w, h)`（方法名以 rustdoc 为准） | 限制窗口缩放下限 |
| 图标 | `.icon(bitmap)` | 窗口图标（Windows/Linux 标题栏）；`Bitmap::from_png` 解码失败应回退默认选项，不能阻止启动 |
| 外观 | 初始深浅色相关选项；运行时用 `ui.set_appearance(Appearance::Light/Dark/System)` | 见 [theme-i18n](../../theme-i18n/SKILL.md) |
| 字体 | 字体相关链式选项 | 字体族/字号/特性的完整 API 见主题指南与 rustdoc |

发布 Windows 桌面程序时，在 `main.rs` 顶部加 `#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]`，让 release 版不弹控制台（debug 保留控制台以便 `eprintln!`）。详见 [delivery](../../delivery/SKILL.md)。

## 3. `App` trait 与控制对象

指南明确出现的 trait 方法与宿主类型：

| 成员 | 签名形态（来自指南） | 职责 |
|---|---|---|
| `ui` | `fn ui(&mut self, ui: &mut Ui<'_>)` | **唯一必须实现**的方法；每帧重建完整界面 |
| `update` | `fn update(&mut self, app: &mut AppControl<'_>)` | 应用启动时、被 `Waker` 唤醒时、窗口关闭后运行；后台模式的消息泵与窗口调度入口 |
| `close_requested` | 关闭流程中被调用（参数/返回以 rustdoc 为准） | `app.request_close(window)` 会先询问它，可拦截关闭 |

`AppControl<'_>` 上指南明确出现的方法：`waker() -> Waker`、`open_window(Window, Options)`、`close_window(Window)`、`request_close(Window)`、`hide_window(Window)`、`show_window(Window)`、`focus_window(Window)`、`quit()`、`reopened() -> bool`。`Window::MAIN` 表示主窗口，`Window::named("history")` 创建命名窗口键。

`Ui<'_>` 上与帧调度/宿主相关的方法：`waker()`（取得唤醒器，供本次 `ui` 中发起的线程使用）、`request_repaint()`、`request_repaint_after(Duration)`、`quit()`、`scale_factor()`、`font_system()`，以及组件工厂方法（见各子技能）。

> 上表中未给出完整签名的方法（参数类型、返回值、`App` 是否还有其他生命周期方法）以 `cargo doc -p cpui` 为准；技能登记的待核实清单见 [doc-sources.md](../../../references/doc-sources.md) 第 3 节 #3。

## 4. 后台任务标准模式：通道 + `Waker`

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

## 5. 重绘调度决策表

| 场景 | 机制 | 备注 |
|---|---|---|
| 用户输入/点击/窗口尺寸变化 | 框架自动调度帧 | 无需手动请求 |
| 后台线程收到消息 | `Waker::wake()` | 在 `ui`/`update` 中取消息并改状态 |
| 持续动画（每帧都变） | `ui.request_repaint()` | 动画/过渡进行时框架通常已自动连续绘制；自定义 canvas 动画按需要显式请求 |
| 定时刷新（秒表/时钟） | `ui.request_repaint_after(Duration)` | 到点后再画一帧；避免固定 16ms 轮询 |
| 延时 Tooltip/过渡 | 框架内部计时 | 应用一般无需处理 |
| 离屏/测试渲染 | `Offscreen` / `cpui-test` 自己的时钟 | 见 [testing](../../testing/SKILL.md) |

性能原则：空闲窗口不绘制、不占 CPU；稳定帧不做堆分配。不要用 `loop { ui.request_repaint() }` 式无条件全速重绘，会破坏 CPUI 的低占用优势。

## 6. 无窗口后台应用（托盘/菜单栏/守护式 UI）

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
- 托盘图标、全局快捷键、单实例由 `cpui-desktop` 提供，系统通知由 `cpui-notify` 提供，见 [windows-desktop](../../windows-desktop/SKILL.md)。

## 7. 帧双跑下的代码放置规则

| 代码类型 | 推荐位置 | 原因 |
|---|---|---|
| 修改 `self` 状态以响应点击/提交 | `if ui.button(..).clicked()` / `if input.changed()` 块内 | 交互结果只在帧的第一次构建返回，事件块只执行一次 |
| 发请求、写文件、打印日志、埋点 | 事件块、`App::update`、后台线程 | 避免帧双跑导致重复副作用 |
| 纯界面描述（组件、样式、读取状态） | `ui` 主体 | 幂等，可安全执行两次 |
| 接收通道消息 | `ui` 开头或 `update` 中 `try_recv`/`try_iter` 排空 | 消息在两次构建间不会重复取出（已从 Receiver 移除） |
| 动画推进 | 由框架时钟/`request_repaint_after` 驱动 | 不要在描述代码里做递增计数式"假动画" |

## 8. 延伸阅读

- [核心概念：帧模型与身份](../../../references/core-concepts.md)
- [窗口与桌面集成子技能](../../windows-desktop/SKILL.md)
- [测试子技能（模拟帧与时间）](../../testing/SKILL.md)
- 官方指南：<https://cpui.io/zh-cn/guides/guide/>（§3 更新模型、§8 后台任务、§10 窗口）
- 上游示例：`hello.rs`、`windows.rs`
