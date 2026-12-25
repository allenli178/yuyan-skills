---
name: cpui-app-fundamentals
description: CPUI 0.4.3 应用骨架与帧模型子技能。覆盖 Cargo 依赖与 feature、第一个 cpui::run 窗口、App trait 与 ui 方法、Options 窗口选项、立即模式三条更新规则、帧双跑与幂等约束、重绘调度（request_repaint/request_repaint_after/Waker）、后台线程 + mpsc 通道 + Waker 的任务模式、App::update 与无窗口后台运行（run_in_background）。当用户要新建 CPUI 项目、询问界面为什么不刷新/为什么执行两次、状态如何管理、后台任务如何回投 UI、或需要托盘式无窗口应用时使用。
version: 1.0.0
author: YuYan
license: MIT (完整条款见仓库根 LICENSE.md)
---

# 应用骨架、帧模型与后台任务（CPUI 0.4.3）

> 所属总技能：[cpui](../../SKILL.md)。本子技能负责"应用如何启动、状态如何驱动帧、后台工作如何回到 UI"。具体组件见 [widgets-forms](../widgets-forms/SKILL.md)，窗口/多窗口/托盘能力见 [windows-desktop](../windows-desktop/SKILL.md)，测试见 [testing](../testing/SKILL.md)。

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

- 单个组件参数与表单校验 → [widgets-forms](../widgets-forms/SKILL.md)。
- 布局错位、尺寸与滚动 → [layout](../layout/SKILL.md)。
- 多窗口 API、文件对话框、剪贴板、通知、托盘 crate → [windows-desktop](../windows-desktop/SKILL.md)（本子技能只讲 `AppControl` 的帧循环角色）。
- 打包发布 → [delivery](../delivery/SKILL.md)。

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

应用 crate 可用稳定的 edition（不必与上游 workspace 一样用 2024）；MSRV 是 Rust 1.89。Linux 开发机还需系统开发库（X11/Wayland/fontconfig 等，按 [delivery](../delivery/SKILL.md) 与官方分发页安装）。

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

耗时工作放 `std::thread`，结果走 `mpsc`；线程结束时调用从 `ui.waker()` 取得的 `Waker::wake()` 唤醒事件循环；在 `ui` 中用 `try_recv` **排空**消息并写入状态。完整模板与注意事项见 [app-lifecycle.md](./references/app-lifecycle.md) 第 4 节。要点：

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
2. 观察空闲 CPU：无动画/无输入时窗口不重绘（可用系统监视器或 `CPUI_TRACE` 辅助，见 [delivery](../delivery/SKILL.md)）。
3. 后台任务示例：点击按钮后约 1 秒出现结果，期间 UI 可拖动、不卡死。
4. 复杂交互建议补 `cpui-test` 自动化测试，见 [testing](../testing/SKILL.md)。

## 5. 常见问题速查

| 问题 | 原因与处理 |
|---|---|
| 修改了字段但界面没变 | CPUI 空闲不绘制：确认状态修改发生在事件处理中（框架会自动请求帧）；若来自后台线程，必须 `Waker::wake()`；动画用 `request_repaint()` |
| 一次点击计数增加两次 / 请求发两遍 | 把副作用移出 `ui` 主体——帧内 `ui` 可能执行两次，只有 `clicked()` 等结果在第一次返回；副作用放进事件 `if` 块或 `App::update` |
| 闭包借用 `ui` 编译错误 | builder 在放入前一直借用 `ui`；组件声明一条语句完成；需要后续读取用 `.response()` 存 `Response`；闭包写成语句块 |
| 后台线程里不能更新标签文字 | 线程不接触 `Ui`；发消息给应用，在 `ui`/`update` 中接收并改 `self` 字段 |
| 最后一个窗口关闭后应用不退 | 实现了 `App::update` 后默认不自动退出；在关闭逻辑/消息中调用 `app.quit()`，或恢复"不重写 update"的默认生命周期 |
| 时钟/秒表不动 | 用 `ui.request_repaint_after(Duration::from_secs(1))` 安排下一帧，或用动画/时间驱动；不要用线程 sleep 阻塞 UI |
| Linux 编译报缺 xcb/wayland 头文件 | 安装 X11/xcb/xkbcommon/Wayland/fontconfig 开发包；具体包名见官方分发页与 [delivery](../delivery/SKILL.md) |

## 6. 参考

- 深度参考：[app-lifecycle.md](./references/app-lifecycle.md)（`Options`/`App` 方法、重绘调度、后台任务与后台模式完整模板）
- 共享概念：[../../references/core-concepts.md](../../references/core-concepts.md)
- 官方入门指南 §1–3、§8、§10：<https://cpui.io/zh-cn/guides/guide/>
- 可运行示例：上游 `crates/cpui/examples/hello.rs`、`windows.rs`（`cargo run --release -p cpui --example hello`）
- 精确方法签名以 `cargo doc -p cpui --open` 为准；本技能未逐一核对的 API 见 [doc-sources.md](../../references/doc-sources.md) 第 3 节。
