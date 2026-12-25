---
name: cpui
description: >-
  CPUI 0.4.3 原生 Rust 桌面 GUI 框架的单一技能入口与主题参考索引（DEEIX-AI/cpui，纯 CPU 渲染、立即模式、链式 builder API）。references/ 下按 10 个主题组织完整工作流与代码模板：应用骨架与帧模型、组件表单、布局、主题与国际化、数据集合与拖放、弹层动作与快捷键、窗口与桌面集成、自绘与无障碍、cpui-test 测试、打包分发与性能升级。当用户提到 CPUI、DEEIX cpui、Rust 桌面/GUI/原生界面、纯 CPU 渲染 GUI、立即模式 Rust UI、cpui crate、`ui.button()`/`App for`/`cpui::run` 写法时使用。
version: 1.0.0
author: YuYan
license: MIT (完整条款见仓库根 LICENSE.md)
---

# CPUI 0.4.3 开发技能

本技能采用**单一技能结构**：没有 `skills/` 子技能目录。本文件负责意图识别、执行流程与参考索引；可复制的工作流、代码模板、参数表与平台细节按主题沉淀在 [references/](./references/) 下的 13 篇文档中（3 篇共享参考 + 10 篇主题参考）。处理任务时先在第 4 节判定主题，再加载对应主题文档，不要凭记忆编造未核对的方法签名。

## 1. CPUI 是什么

CPUI 是 DEEIX-AI 开源的**原生 Rust 桌面应用框架**（仓库 <https://github.com/DEEIX-AI/cpui>，文档 <https://cpui.io/zh-cn/>）。核心特征：

- **纯 CPU 渲染，不依赖 GPU**：不创建 GPU 上下文；渲染层 `cpui-render` 在 CPU 上光栅化字形并合成画面，Apple 经 IOSurface、Android 经 ANativeWindow、Windows 经 DXGI flip-model 交换链、Wayland 直接提交 `wl_shm` 缓冲，其余平台用 softbuffer 呈现。
- **立即模式（immediate mode）**：应用实现 `App::ui(&mut self, &mut Ui)`，每一帧重新描述完整界面；没有需要创建、保存、销毁的组件对象，交互结果在调用处直接以返回值给出（`if ui.button("保存").clicked() { … }`）。
- **链式 builder API**：每个组件由 `ui.xxx(…)` 开始，后接 `.primary().p(24).gap(12)` 等同名链式方法配置，读取结果或语句结束时放入界面。
- **轻量**：官方数据（2026-12 时点）空闲 800×600 窗口约占 28 MB 内存；`hello` 示例可执行文件约 3 MB（按官方 release 配置可小于 2 MB）；完整绘制一帧 800×600 约 0.1 ms，滚动十万行虚拟列表每帧约 0.2 ms。
- **40+ 内置组件**：表单控件、表格/树/虚拟列表、日期与颜色选择器、对话框/抽屉/菜单/Toast、菜单栏、画布等，并内置深浅色主题与无障碍（AccessKit）。

**定位（官方设计文档明确的目标与非目标）**：面向轻量桌面工具——设置面板、以列表和表格为主的工具、小型编辑器和查看器。非目标包括：GPU 渲染后端（视频/3D 计划以子图层嵌入）、内置状态管理（状态由应用自行持有）、追求组件数量、把浏览器作为正式支持平台（可编译为 WebAssembly 供官网实时示例，但浏览器不是正式目标）。

**上游许可**：CPUI 本身采用 **Apache-2.0**（渲染层拆分自 Winc，见上游 `NOTICE`）；本技能包文档按团队仓库约定以 MIT 发布，两者不冲突——技能是对公开文档的整理与原创示例，不包含上游源码。

## 2. 适用范围

**适用**

- 从零搭建 CPUI 应用：`cargo` 依赖、`cpui::run(Options, App)` 骨架、窗口与基本组件。
- 编写界面与交互：组件声明、`Response` 结果读取、`&mut` 值绑定、表单校验、富文本。
- 布局与外观：容器、尺寸/间距/对齐、滚动、主题令牌、深浅色、字体与动效、国际化。
- 数据密集界面：虚拟列表、排序/多选表格、树、筛选、可重排列表与拖放。
- 弹出层、菜单、快捷键、多窗口、后台任务、系统通知、托盘/全局快捷键等桌面集成。
- 自定义组件与 `canvas` 自绘、组件动画；用 `cpui-test` / `Offscreen` 做无头测试。
- 打包分发：cargo-packager（dmg/exe/msi/deb/AppImage/Pacman）、macOS 签名公证、iOS/Android 工程、性能与版本升级。

**不适用（请转交其他技能或明确边界）**

- 通用 Rust 语言问题（借用检查、async 运行时选型）——本技能只给 CPUI 语境下的必要约束。
- 浏览器/WASM 应用开发：WASM 仅用于官网演示，不是官方支持目标。
- GPU 渲染、3D/视频嵌入的生产方案：尚在路线图，无稳定 API。
- 本仓库其他技能（FastMCP、tech-evaluator、mindspore）领域的任务。

## 3. 版本与环境基线

- 版本基线：**CPUI 0.4.3**（crates.io 最新稳定版，2026-12-21 发布；6 个 crate 同版本同批发布）。技能内容按 2026-12-25 抓取的 cpui.io 中文指南核对，方法级签名另以仓库 `v0.4.3` git tag 源码与 crates.io API 复核（见 [doc-sources.md](./references/doc-sources.md) 2.5 节）。
- 工具链：**Rust ≥ 1.89**，工作区 edition 为 **2024**；Cargo 依赖写 `cpui = "0.4.3"`（等价 `"0.4"` 范围）。0.x 约定下**次版本升级可能含 Breaking**，升级前必读上游 `CHANGELOG.md` 中以 Breaking 开头的条目。
- 平台支持（官方路线图表）：macOS 13+、Windows 10+、Linux（glibc 2.28+）为**已验证**桌面平台；iOS 16+、Android 8（API 26）为**实验性**，仅在模拟器验证；iOS/Android 只支持单窗口。
- 可选 feature：`jpeg`（`Bitmap::from_jpeg`）、`webp`（`Bitmap::from_webp`）、`i18n`（Fluent `t!` 译文，约 +0.1 MB）、`word-break`（泰/老/高棉/缅甸文按词断行，约 +1.1 MB）。
- 生态 crate：`cpui`（框架）、`cpui-render`（CPU 渲染层，通常不直接依赖）、`cpui-icons`（零依赖图标数据包，可用于任意渲染器）、`cpui-test`（无头测试）、`cpui-desktop`（单实例、全局快捷键、托盘图标）、`cpui-notify`（系统通知）。6 个 crate 均已独立发布且最新版同为 0.4.3（2026-12-25 经 crates.io API 核实，见 [doc-sources.md](./references/doc-sources.md) 2.5 节 #2），生态细节见 [ecosystem-and-versioning.md](./references/ecosystem-and-versioning.md)。
- 方法级签名与完整参数以 `cargo doc -p cpui --open`（或 docs.rs）为最终准；第一轮已对照 `v0.4.3` tag 源码完成主要签名复核（含对指南网页两处错误写法的纠正，见 [doc-sources.md](./references/doc-sources.md) 2.5 节），剩余待办为真实 Linux 桌面实测与 cargo 编译验证（本环境无 Rust 工具链），登记在该文件第 3 节。

## 4. 执行流程与主题索引

### 4.1 标准流程

1. **确认基线与平台**：核对 CPUI 版本（默认 0.4.3）、Rust ≥ 1.89、目标桌面/移动平台与所需 feature；涉及 WASM、iOS、Android 时主动说明支持状态。
2. **判定主题并加载参考**：按下表确定主主题；跨主题任务按“主主题先行、关联主题补充”加载对应 `references/<topic>.md`。
3. **建立正确心智模型**：涉及帧刷新、状态归属、后台线程时先读 [core-concepts.md](./references/core-concepts.md)，避免把立即模式写成保留模式或在 `ui` 中阻塞。
4. **按主题工作流实现**：优先使用内置组件与组合；复制参考文档中的代码骨架后，按实际需求替换状态、标识、错误处理与平台配置。
5. **验证**：至少给出 `cargo run` 人工验证路径；交互密集或需回归的功能补 `cpui-test`；发布任务执行主题文档中的打包/签名/清单检查。
6. **处理不确定 API**：若参考文档中标注待核实，先查 rustdoc/上游示例；无法当场核实的内容保留显式标注，并确认 [doc-sources.md](./references/doc-sources.md) 第 3 节有登记，禁止臆造方法名。
7. **交付说明**：列出改动/新增文件、运行或测试命令、平台限制与待核实项。

### 4.2 主题索引

| 用户意图 / 关键词 | 加载的主题参考 | 主要内容与典型交付物 |
|---|---|---|
| 新建 CPUI 项目、`App`/`fn ui`/`cpui::run`、窗口选项、界面为什么不刷新、帧执行两次、后台线程更新 UI、`Waker` | [app-fundamentals.md](./references/app-fundamentals.md) | 可编译最小应用、帧模型与重绘方案、`Options`/`AppControl`、后台通道与消息泵 |
| 按钮/输入框/复选框/滑块/下拉/日期等组件怎么写、`clicked()`/`changed()` 等结果、表单校验、富文本链接标签 | [widgets-forms.md](./references/widgets-forms.md) | 40+ 组件分类速查、`Response`、`&mut` 绑定、校验与富文本片段 |
| 布局错乱、居中/填满/间距、`column`/`row`/`grid`/`flow`/`scroll`、溢出与滚动、尺寸语义 | [layout.md](./references/layout.md) | 容器/尺寸/间距/对齐速查、常见页面骨架与溢出修正 |
| 配色/深色模式/主题令牌/字体/圆角密度/动画风格、中文等多语言、`t!`/Fluent/RTL | [theme-i18n.md](./references/theme-i18n.md) | `Theme`/`Style` 配置、外观/字体/动效、Fluent 资源与语言切换 |
| 列表 key、虚拟列表、十万行、表格排序多选、树、筛选搜索、拖拽排序、文件拖放 | [data-collections.md](./references/data-collections.md) | 数据模型、稳定身份、虚拟 `list`/`table`/`tree`、筛选排序与拖放 |
| 对话框/弹窗/抽屉/右键菜单/下拉/Toast/气泡提示、菜单栏、快捷键、`actions!`/`Keymap` | [overlays-actions.md](./references/overlays-actions.md) | 浮层选型与代码、菜单/Toast/Tooltip、动作命令与键位映射 |
| 多窗口、托盘、全局快捷键、单实例、系统通知、文件打开/保存对话框、剪贴板、无窗口后台运行、iOS/Android 限制 | [windows-desktop.md](./references/windows-desktop.md) | 多窗口/后台驻留、OS 集成、`cpui-desktop`/`cpui-notify` 与平台降级 |
| 自定义组件、实现 `Widget` trait、`canvas`/`Painter` 绘制、`custom_area`、`App::paint`、自绘动画、无障碍/输入法 | [custom-ui.md](./references/custom-ui.md) | 函数/`Widget` 复用、自绘图表、本地状态、动画与 AccessKit 标注 |
| 单元/集成测试 CPUI 界面、模拟点击输入、断言文本/无障碍树、截图对比、`Offscreen` 离屏渲染、CI 无头测试 | [testing.md](./references/testing.md) | `cpui-test` Harness/Setup/Role、输入与虚拟时钟、快照、低层 Context 驱动 |
| 打包 dmg/exe/msi/deb/AppImage、签名公证、Android APK/AAB、iOS 工程、性能预算、升级 0.x 版本 | [delivery.md](./references/delivery.md) | cargo-packager 配置、签名/打包命令、移动工程、性能诊断与发布清单 |

### 4.3 快速判定规则

1. 还没有可运行窗口、问执行模型/状态/刷新 → 先读 [app-fundamentals.md](./references/app-fundamentals.md)，其他主题都建立在它之上。
2. 单个组件或表单交互怎么写 → [widgets-forms.md](./references/widgets-forms.md)；组件在空间上怎么摆 → [layout.md](./references/layout.md)；长列表/表格/树/拖拽 → [data-collections.md](./references/data-collections.md)。
3. 浮在界面之上的层（对话框、菜单、Toast、Tooltip）与快捷键动作 → [overlays-actions.md](./references/overlays-actions.md)。
4. 涉及操作系统能力（多窗口、通知、托盘、文件对话框、剪贴板）→ [windows-desktop.md](./references/windows-desktop.md)；打包发布、签名公证、移动端工程与性能 → [delivery.md](./references/delivery.md)。
5. 内置组件满足不了、要自己画或封装组件 → [custom-ui.md](./references/custom-ui.md)；要自动化验证 → [testing.md](./references/testing.md)。
6. 从零交付一个应用：先用 app-fundamentals 跑通窗口，再按界面需要叠加 widgets-forms/layout，数据密集加 data-collections，最后用 testing 与 delivery 收口。

## 5. 共享参考

| 参考 | 用途 |
|---|---|
| [references/core-concepts.md](./references/core-concepts.md) | 立即模式帧模型、`App`/`Ui`/`Response` 关系、状态所有权、组件身份与 key、链式 API 与六条接口原则、常见心智误区 |
| [references/ecosystem-and-versioning.md](./references/ecosystem-and-versioning.md) | 版本基线、crate 生态与 feature、平台矩阵、上游许可与资料地图、0.x 版本策略要点 |
| [references/doc-sources.md](./references/doc-sources.md) | 官方资料入口、已核对条目、待核实清单（所有主题参考的待核实标注均在此登记） |

## 6. 跨主题通用约定

1. **先确认版本与平台**：确认 `cpui` 版本（基线 0.4.3）、Rust 工具链（≥1.89）、目标桌面平台；涉及移动端/WASM 时主动说明实验性或非支持状态。
2. **遵守立即模式三条更新规则**：状态归应用所有（组件以 `&mut` 写入）；只在输入/布局变化/动画/延时到期时重绘，空闲不绘制；一帧内 `ui` 可能运行两次，交互结果只在第一次返回——事件处理代码放 `if` 内，不要在 `ui` 闭包中做与交互无关的计数/累加。
3. **事件用返回值，不用回调**：`clicked()`/`changed()`/`submitted()`/`lost_focus()` 等在组件语句上读取；需要稍后使用多项结果或位置时存 `let resp = ui.…response();`。
4. **链式声明一条语句完成**：组件在放入界面前一直借用 `ui`，不要把未完成的 builder 存到跨语句变量；只声明组件的闭包必须写成语句块（`|ui| { ui.text("…"); }`），不能返回借用自身参数的组件。
5. **列表/增删数据必须给 key**：条目会增删或重排时，普通容器用 `ui.key(id, |ui| …)`、描述列表用其闭包参数上的 `DescriptionListUi::key(id, |list| …)`，虚拟列表（`ui.list(count)`）用 `.row_key(|row| …)`（虚拟 `List` 本身没有 `list.key` 方法），让焦点、展开与组件身份跟随数据而非位置。
6. **代码必须可编译可运行**：给完整片段时包含 `use cpui::{…}` 与 `main`，标注所需 feature（如 `i18n`）与平台；伪代码显式标注。
7. **事实可回溯**：API、默认值、性能数字、平台版本均以 doc-sources 登记的官方页面为准；无法从资料确认的写法，在主题参考中按 doc-sources 第 3 节规定的实质性待核实标注格式（警示符号 + 冒号 + 具体条目）标注并登记到该节，禁止臆造参数或方法名。
8. **最小改动**：回答改造类问题时优先调整状态归属与组件组合，不重写应用结构；涉及 0.x 升级时先查上游 CHANGELOG 的 Breaking 条目。

## 7. 典型组合场景

**场景 A：从零写一个桌面小工具（如计数器/设置面板）**

1. 读 [app-fundamentals.md](./references/app-fundamentals.md)：`Cargo.toml` + `App` + `cpui::run` 骨架，状态字段与 `&mut` 绑定。
2. 读 [widgets-forms.md](./references/widgets-forms.md)：按钮、输入框、复选框、`field`/表单校验。
3. 读 [layout.md](./references/layout.md)：`column().p(24).gap(12)`、`card`、`scroll` 组织界面。
4. 按需读 [theme-i18n.md](./references/theme-i18n.md)：跟随系统深浅色、中文文案与字体。
5. 用 [testing.md](./references/testing.md) 补 Harness 测试，按 [delivery.md](./references/delivery.md) 出安装包。

**场景 B：数据密集型工具（日志查看器/文件列表/表格后台）**

1. 读 [data-collections.md](./references/data-collections.md)：虚拟 `list`/`table`、key 身份、排序多选、筛选输入。
2. 用 [app-fundamentals.md](./references/app-fundamentals.md) 的后台线程 + `mpsc`/`Waker` 模式投递数据，避免阻塞 UI。
3. 用 [widgets-forms.md](./references/widgets-forms.md) 组织搜索框、分页、进度/空状态。
4. 按需用 [custom-ui.md](./references/custom-ui.md) 的 `canvas` 绘制趋势图。
5. 按 [testing.md](./references/testing.md) 模拟万级数据与滚动交互。

**场景 C：带桌面集成的产品化应用（托盘/通知/多窗口/安装包）**

1. 读 [windows-desktop.md](./references/windows-desktop.md)：多窗口、`cpui-desktop` 单实例与托盘、`cpui-notify` 通知、文件对话框。
2. 读 [overlays-actions.md](./references/overlays-actions.md)：菜单栏、快捷键、对话框与右键菜单。
3. 按 [delivery.md](./references/delivery.md) 配置 release profile、Windows 子系统属性、图标、packager、签名公证与发布清单。

## 8. 回答与交付规范

输出按以下结构组织，避免只贴代码不给验证方式：

1. **结论先行**：1~3 句说明推荐做法、适用版本与关键风险（如实验性平台、Breaking 变更）。
2. **前置条件**：`cpui` 版本/feature、Rust 版本、目标平台与所需系统库（Linux 开发期需要 X11/Wayland/fontconfig 等开发包，按官方指南与发行版安装）。
3. **代码/命令**：可直接复制，含必要的 `use`、`main`、`Cargo.toml` 片段与 feature 说明。
4. **验证方式**：`cargo run`/`cargo test`/`cargo clippy` 等具体命令，或说明如何人工确认交互与渲染。
5. **待核实项**：列出主题参考中带警示符号的待核实条目、影响面与核实途径（查 `cargo doc`、跑示例或实测平台）。

## 9. 自检清单

- [ ] 意图已路由到正确的主题参考，且实际打开了对应 `references/<topic>.md` 核对细节。
- [ ] 版本前提明确（CPUI 0.4.3、Rust ≥ 1.89、目标平台与 feature）。
- [ ] 代码符合立即模式：状态在应用结构体、事件在返回值的 `if` 中处理、无跨帧缓存组件对象。
- [ ] 列表/动态条目使用了稳定 key；借用与闭包写法可通过编译（builder 一条语句完成）。
- [ ] 已给出验证方式（`cargo run`/`cargo test`/截图或人工步骤）。
- [ ] 不确定内容已按 doc-sources 规范标注并登记到 [doc-sources.md](./references/doc-sources.md) 第 3 节。
- [ ] 确认最终目录仍为单一技能结构：只有一个 `cpui/SKILL.md`，不存在 `cpui/skills/` 目录与失效的子技能链接。
- [ ] 未改动仓库既有技能目录（`fastmcp-mcp-builder`、`tech-evaluator`、`mindspore`）。
