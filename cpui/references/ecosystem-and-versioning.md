# CPUI 生态、版本基线与资料地图

> 所属技能：[cpui](../SKILL.md)（单一技能结构；本文为主题参考文档）。本文件沉淀跨主题参考复用的"版本/生态/平台/资料入口"事实；核心编程模型见 [core-concepts.md](./core-concepts.md)，来源与待核实登记见 [doc-sources.md](./doc-sources.md)。所有事实截至 **CPUI 0.4.3 / 2026-12-25** 抓取的官方资料。

## 1. 一句话定位

CPUI 是 DEEIX-AI 出品的**原生 Rust 桌面应用框架**：纯 CPU 渲染（无 GPU 上下文）、立即模式、链式 builder、自带主题与 40+ 组件、窗口/输入法/剪贴板/文件对话框/无障碍走操作系统原生接口。面向轻量桌面工具（设置面板、列表/表格工具、小型编辑器与查看器），不是 Web 框架、不是 GPU/游戏 UI 框架，也不内置状态管理。

## 2. 版本与工具链基线

| 项 | 基线值 | 来源 / 说明 |
|---|---|---|
| CPUI 稳定版 | **0.4.3**（2026-12-21 发布） | crates.io API；6 个 crate 同版本、同一发布批次 |
| Cargo 依赖写法 | `cpui = "0.4.3"` 或 `cpui = "0.4"` | 0.x 下 `"0.4"` 只接收 0.4.x |
| Rust 最低版本（MSRV） | **1.89** | 指南第 1 节与仓库 `Cargo.toml` 的 `rust-version` 一致 |
| Rust edition | **2024** | 仓库根 `Cargo.toml`（应用自身 crate 可用稳定版默认 edition，不必强行 2024） |
| 上游仓库 | <https://github.com/DEEIX-AI/cpui> | `main` 分支；发布版本可对照 `v0.4.3` tag |
| 官方文档 | <https://cpui.io/zh-cn/> | 指南、组件目录、图标库、CHANGELOG 指引 |
| 上游许可 | Apache-2.0（含 NOTICE，渲染层源自 Winc） | 仓库 `LICENSE`、根 `Cargo.toml`、中文 README |
| 技能包许可 | MIT（完整条款见仓库根 [LICENSE.md](../../LICENSE.md)） | 仅适用于本技能仓库整理的文档与原创内容 |

**升级注意**：0.x 遵循 Cargo 约定——修订号（0.4.2→0.4.3）承诺兼容，次版本（0.3→0.4）可能有 Breaking。升级次版本前必须读上游 `CHANGELOG.md` 中以 **Breaking** 开头的条目（附新旧写法），并按其迁移说明改代码；版本策略细节见本文第 7 节。

## 3. Crate 生态

| Crate | 职责 | 在应用中的依赖方式（指南写法） | 备注 |
|---|---|---|---|
| `cpui` | 框架本体：帧模型、布局、组件、输入、主题、窗口、无障碍 | `cpui = "0.4.3"` | 绝大多数应用只直接依赖它 |
| `cpui-render` | CPU 渲染层：字形光栅化与画面合成；平台呈现（IOSurface/ANativeWindow/DXGI/wl_shm/softbuffer） | 通常不直接依赖，由 `cpui` 引入 | 版本策略承诺范围**不**包含"只有直接依赖它才能访问的条目" |
| `cpui-icons` | 内置图标的几何/SVG 数据，零依赖，可用于任意渲染器 | 指南与 README 称其作为独立 crate 发布 | `cpui` 的按钮等组件可用 `IconName`，无需直接依赖 |
| `cpui-test` | 无头测试台：模拟输入、查询组件、断言、快照 | `[dev-dependencies] cpui-test = "0.4.3"` | 详见 [testing 主题参考](./testing.md) |
| `cpui-desktop` | 单实例、全局快捷键、托盘图标等桌面壳能力 | `cpui-desktop = "0.4.3"` | 详见 [windows-desktop 主题参考](./windows-desktop.md) |
| `cpui-notify` | 跨平台系统通知（含动作按钮/回复） | `cpui-notify = "0.4.3"` | 详见 [windows-desktop 主题参考](./windows-desktop.md) |

> 已核实（2026-12-25，crates.io API）：上表 6 个 crate（`cpui`、`cpui-render`、`cpui-icons`、`cpui-test`、`cpui-desktop`、`cpui-notify`）**均独立发布到 crates.io，最新稳定版全部为 0.4.3**，发布时间集中在 2026-12-21 03:38 UTC（`cpui-icons`/`cpui-render`/`cpui` 在先，`cpui-desktop`/`cpui-notify`/`cpui-test` 随后）。指南里的 `cpui-test = "0.4.3"`、`cpui-desktop = "0.4.3"`、`cpui-notify = "0.4.3"` 均可直接作为 crates.io 依赖复制，无需 git/path 回退。证据与核实方法见 [doc-sources.md](./doc-sources.md) 第 2.5 节。

## 4. 可选 Cargo features（`cpui`）

| Feature | 提供能力 | 体积提示（官方） | 典型场景 |
|---|---|---|---|
| `jpeg` | `Bitmap::from_jpeg` 解码 JPEG | 较小 | 加载用户图片/照片 |
| `webp` | `Bitmap::from_webp` 解码 WebP | 较小 | 加载现代格式图片 |
| `i18n` | `t!` 宏与 Fluent 译文支持 | 约 +0.1 MB | 多语言应用，见 [theme-i18n 主题参考](./theme-i18n.md) |
| `word-break` | 泰文、老挝文、高棉文、缅甸文按词断行 | 约 +1.1 MB | 面向东南亚语言的文本布局 |

```toml
[dependencies]
cpui = { version = "0.4.3", features = ["jpeg", "i18n"] }
```

## 5. 平台支持矩阵

| 平台 | 最低版本 | 官方状态 | 关键限制（指南/路线图） |
|---|---|---|---|
| macOS | 13 | 已验证 | 窗口经 IOSurface 呈现；支持菜单栏、公证分发；无窗口图标（显示应用图标） |
| Windows | 10 | 已验证 | DXGI flip-model 交换链；发布建议加 `windows_subsystem = "windows"` 去控制台 |
| Linux | glibc 2.28 | 已验证 | X11/XCB 与 Wayland；开发/打包需 `libx11-6`、`libx11-xcb1`、`libxcb1`、`libxkbcommon0`、`libxkbcommon-x11-0`、`libwayland-client0`、`fontconfig` 等；发布包应在 glibc ≤2.28 的基线系统（Debian 10 / AlmaLinux 8 或容器）构建 |
| iOS | 16 | 实验性（仅模拟器验证） | 只支持单窗口；用 Xcode 工程打包（静态库 + 少量 C 引导） |
| Android | 8（API 26） | 实验性（仅模拟器验证） | 只支持单窗口；cargo-ndk + Gradle，`CpuiActivity` 与 `android/java/` 随 `cpui` crate 提供 |
| WebAssembly/浏览器 | —— | **非正式支持目标** | 可编译为 WASM 供官网实时示例，见下方说明 |

> 已核实（2026-12-25，v0.4.3 tag 源码 + `.github/workflows/ci.yml` + `scripts/web.sh`）：浏览器**仍是非正式支持目标**。CI 的 `targets` 任务注释写明 "Targets that are checked, not run: iOS, Android and the browser"，其中 WASM 只对 `cpui-site-live`（`crate-type = ["cdylib"]`，官网实时示例宿主）执行 `cargo clippy --target wasm32-unknown-unknown`，不跑测试。但仓库提供官方浏览器构建脚本 `scripts/web.sh`：`scripts/web.sh hello` 会执行 `cargo build --release --target wasm32-unknown-unknown -p cpui --example hello`，再用与 `Cargo.lock` 同版本的 `wasm-bindgen` 生成 `target/web/<example>/`（index.html + JS glue + .wasm），可选 `wasm-opt`；注意浏览器无系统字体，示例必须用 `FontSpec::Bytes` 内嵌字体（`hello.rs` 中有 `#[cfg(target_arch = "wasm32")]` 范例）。结论：**官方支持把示例/官网组件演示构建为 WASM，但独立应用的 wasm-pack 式发布、浏览器兼容性与测试不在支持承诺内**；对用户仍不要承诺"CPUI 可正式发布 Web 版"。见 [doc-sources.md](./doc-sources.md) 第 2.5 节 #1。

## 6. 官方资料 → 主题参考地图

| 官方页面 | 主要支撑的主题参考 |
|---|---|
| 入门指南 §1–3（准备/第一个窗口/界面怎样更新） | [app-fundamentals](./app-fundamentals.md) |
| 入门指南 §4–5（声明组件/值和组件） | [widgets-forms](./widgets-forms.md) |
| 布局指南 `guides/layout/` | [layout](./layout.md) |
| 主题指南 `guides/theming/` + 国际化 `guides/i18n/` | [theme-i18n](./theme-i18n.md) |
| 入门指南 §6（列表和标识） | [data-collections](./data-collections.md) |
| 入门指南 §7（弹出层）+ §10 动作和键位 + 通知/菜单 | [overlays-actions](./overlays-actions.md) |
| 入门指南 §8（后台任务）+ §10 窗口/多窗口/无窗口 + 桌面集成/通知页 | [windows-desktop](./windows-desktop.md) |
| 入门指南 §9（自定义绘制）+ 自定义组件页 + 无障碍页 | [custom-ui](./custom-ui.md) |
| 测试指南 `guides/testing/` + 入门指南 §11 | [testing](./testing.md) |
| 打包分发页 + 性能页 + 版本策略页 + 路线图 + CHANGELOG | [delivery](./delivery.md) |
| 设计页（目标/帧模型/原则/分层） | [core-concepts.md](./core-concepts.md) |

上游示例（克隆 v0.4.3 仓库后 `cargo run --release -p cpui --example <name>`）：`hello`（基础控件）、`gallery`（全部组件自适应）、`catalog`（每组件一行的目录）、`list`（虚拟列表）、`canvas`（画布动画）、`icons`（可搜索图标）、`theme`（外观/强调色/字号/圆角/密度）、`windows`（多窗口共用一个应用）、`overlay`（弹层）、`i18n`（Fluent 中英切换，需 `--features i18n`，即 `cargo run -p cpui --example i18n --features i18n`）；示例共享代码在 `examples/common/`，i18n 资源在 `examples/locales/`。

## 7. 版本策略要点（升级与写代码时的兼容边界）

- **版本号**：`0.次版本.修订版本`。修订号升级（0.3.1→0.3.2）承诺代码无需修改即可编译且行为不变；次版本升级（0.3.2→0.4.0）可能不兼容，先读 CHANGELOG 的 Breaking 条目。
- **兼容承诺范围**：`cpui` 根模块导出的应用层（`App`、`Ui`、各组件、`Style`、`Theme`）、宿主层（`Context`、`Input`、`FrameOutput`、`Offscreen`）、经 `cpui` 导出的渲染层类型（`Color`、`Rect`、`Frame` 等）；以及最低系统版本承诺（见平台矩阵）。
- **不在承诺范围**：文档隐藏条目（`cpui::doctest`、`Offscreen::with_threads`、`Offscreen::with_buffers`）、只有直接依赖 `cpui-render` 才能访问的条目、`tools/` 下开发工具、`CPUI_TRACE` 日志内容与各类型 `Debug` 输出。
- **会继续增长的类型**：
  - `Key`、`CursorIcon`、`FontError`、`FontKind`、`FontSpec`、`GenericFamily`、`Stroke`、`FileDialogKind`、`IconName`、`IconSource`、`Easing`、`GradientShape`、`BorderStyle` 标注 `#[non_exhaustive]`，`match` 必须写 `_ =>` 分支。
  - `Response`、`TableResponse`、`FrameOutput`、`FrameTiming`、`Input`、`FileDialog`、`FileFilter`、`Font`、`FontSet`、`FontStack`、`FontFeature(s)`、`FontWeights`、`Metrics`、`Motion`、`Spring`、`TitleBarInsets` 等结构体不可全字段构造，需用 `Input::default()`、`FileDialog::open_file()`、`Font::new`、`Motion::new`、`Spring::critically_damped` 等构造器。
  - `Theme`、`Style`、`Options` **不**标注 non_exhaustive（保留 `Theme { accent, ..Theme::light() }` 写法），但构造时必须以 `..Theme::light()`、`..Style::default()`、`..Options::default()` 结尾或使用链式方法；全字段穷举构造在新增字段后编译失败不算 Breaking。
- **弃用节奏**：先加新接口并给旧接口加 `#[deprecated(since = "x.y.z", note = "改用 …")]`；旧接口最早在下一个次版本删除（如 0.3.0/0.3.2 弃用的接口最早 0.4.0 删除）。无法并存的签名变更不经弃用，随次版本发布并在 CHANGELOG 写迁移方法。
- **CHANGELOG 结构**：每版本一节，分 Added / Changed / Deprecated / Removed / Fixed；以 Breaking 开头的条目给出旧写法与新写法各一行。

## 8. 参考

- 版本策略原文：<https://cpui.io/zh-cn/guides/versioning/>
- 路线图原文：<https://cpui.io/zh-cn/guides/roadmap/>
- 上游 CHANGELOG：<https://github.com/DEEIX-AI/cpui/blob/main/CHANGELOG.md>
- 组件实时目录：<https://cpui.io/zh-cn/components/>
