# 官方资料索引与核实记录（cpui 技能）

本文件解决两个问题：**内容从哪来**、**哪些还需要核实**。单一技能下所有主题参考文档（`references/*.md`）中出现的 `⚠️ 待核实` 实质性标注，都必须在本文件第 3 节登记；校验脚本 `python3 scripts/check_skill_docs.py --skill cpui` 会做双向一致性检查。

> 版本基线：**CPUI 0.4.3**（crates.io 最新稳定版，2026-12-21 发布）。资料抓取时间：**2026-12-25**。官方中文指南位于 `https://cpui.io/zh-cn/guides/`，仓库位于 `https://github.com/DEEIX-AI/cpui`。

## 1. 文档入口（0.4.3）

官方指南是多页结构，入门指南（guide）之外还有 10 个专题页；下表均为本次实际抓取并核对的页面。

| 主题 | 地址 | 用途 |
|---|---|---|
| GitHub 仓库 | https://github.com/DEEIX-AI/cpui | 源码、示例、CHANGELOG、LICENSE/NOTICE |
| 中文 README（main） | https://raw.githubusercontent.com/DEEIX-AI/cpui/main/README.zh-CN.md | 定位、特性、示例命令、平台表 |
| 入门指南 | https://cpui.io/zh-cn/guides/guide/ | 12 节主教程：环境、第一个窗口、更新模型、组件、列表、弹层、后台任务、自绘、窗口、测试 |
| 布局 | https://cpui.io/zh-cn/guides/layout/ | 尺寸规则、容器、间距对齐、滚动、定位、折行 |
| 主题 | https://cpui.io/zh-cn/guides/theming/ | 设计令牌、Theme/Style、外观、字体、密度、动效 |
| 国际化 | https://cpui.io/zh-cn/guides/i18n/ | Fluent、`t!` 宏、内置语言、自定义语言资源 |
| 自定义组件 | https://cpui.io/zh-cn/guides/widgets/ | 函数组件、`Widget` trait、本地状态、组合 |
| 测试 | https://cpui.io/zh-cn/guides/testing/ | `cpui-test`、Harness/Setup/Role、模拟输入、快照、Offscreen |
| 桌面集成 | https://cpui.io/zh-cn/guides/desktop/ | 文件对话框、剪贴板、拖放、`cpui-desktop`（单实例/全局快捷键/托盘） |
| 系统通知 | https://cpui.io/zh-cn/guides/notifications/ | `cpui-notify` 通知、按钮与回复、平台行为 |
| 打包与分发 | https://cpui.io/zh-cn/guides/distribution/ | cargo-packager、签名公证、Windows/Linux 包、iOS/Android 工程、发布清单 |
| 无障碍 | https://cpui.io/zh-cn/guides/accessibility/ | AccessKit、角色/名称/值、键盘、读屏验证 |
| 性能 | https://cpui.io/zh-cn/guides/performance/ | 性能预算、测量方法、与其他框架对比 |
| 设计 | https://cpui.io/zh-cn/guides/design/ | 目标/非目标、一帧的生命周期、六条接口原则、分层 |
| 路线图 | https://cpui.io/zh-cn/guides/roadmap/ | 平台支持现状与后续计划 |
| 版本策略 | https://cpui.io/zh-cn/guides/versioning/ | 0.x 版本规则、兼容性范围、弃用流程 |
| 组件实时目录 | https://cpui.io/zh-cn/components/ | 每个组件的效果、代码与选项 |
| 内置图标浏览 | https://cpui.io/zh-cn/icons/ | `IconName` 图标检索 |
| 上游版本日志 | https://raw.githubusercontent.com/DEEIX-AI/cpui/main/CHANGELOG.md | 每个版本 Added/Changed/Deprecated/Removed/Fixed 与 Breaking 迁移说明 |
| crates.io 元数据 | https://crates.io/api/v1/crates/cpui | 最新版本、发布时间、版本序列（匿名 API） |

本地核对手段：方法级 API 以 `cargo doc -p cpui --open` 生成的 rustdoc 为准（在线镜像 <https://docs.rs/cpui>，本次环境无法直连）；**2026-12-25 已用 v0.4.3 git tag 浅克隆源码（commit `1ae45c6`）+ crates.io 匿名 API 完成第一轮签名/发布核对，结论见 2.5 节**；示例源码可在克隆仓库后对照 `crates/cpui/examples/`。

## 2. 已核对条目（2026-12-25 逐条查过原文）

### 2.1 版本、仓库与许可

- crates.io API：`cpui` 的 `max_stable_version` 与 `newest_version` 均为 **0.4.3**，发布时间 2026-12-21；近期版本序列为 0.4.3（12-21）、0.4.2（12-20）、0.4.1（12-20）、0.4.0（12-17）、0.3.0（12-12）、0.2.1（12-10）；抓取时点累计下载约 24263。
- 仓库根 `Cargo.toml`（main 分支）：workspace 成员为 `crates/*` 与 `tools/*`；`workspace.package` 为 `version = "0.4.3"`、`edition = "2024"`、`rust-version = "1.89"`、`license = "Apache-2.0"`、`repository = "https://github.com/DEEIX-AI/cpui"`、`homepage = "https://cpui.io"`，作者 Chenyme 与 DEEIX AI。
- `crates/` 目录实际包含 6 个 crate：`cpui`、`cpui-render`、`cpui-icons`、`cpui-desktop`、`cpui-notify`、`cpui-test`。**6 个 crate 均已独立发布到 crates.io，最新稳定版同为 0.4.3（2026-12-21 同批发布）**——2026-12-25 经 crates.io API 逐个核实，详见 2.5 节 #2。
- v0.4.3 tag 下 `crates/cpui/examples/` 实际包含 **10 个示例文件**：`canvas.rs`、`catalog.rs`、`gallery.rs`、`hello.rs`、`i18n.rs`、`icons.rs`、`list.rs`、`overlay.rs`、`theme.rs`、`windows.rs`，另有 `common/` 辅助模块与 `locales/{en-US,zh-CN}/app.ftl` 资源。早先抓取素材中的“9 个示例、无 i18n”是目录列表抓取遗漏；`i18n.rs` 在 `Cargo.toml` 以 `[[example]] required-features = ["i18n"]` 登记，详见 2.5 节 #4。中文 README 的示例命令列出其中 8 个（未列 `overlay`、`i18n`），入门指南第 12 节推荐 5 个（`hello`、`list`、`canvas`、`theme`、`windows`）。
- 平台支持在中文 README 与路线图页表述一致：macOS 13、Windows 10、Linux glibc 2.28 为"已验证"；iOS 16、Android 8（API 26）为"实验性；已在模拟器中验证"。
- 许可：README 徽章与 `Cargo.toml` 均为 **Apache-2.0**；README 注明"渲染层拆分自 Winc，见 `NOTICE`"。本技能包不复制上游代码，仅引用公开 API 名称与短示例思路；技能文档按团队根 LICENSE.md 以 MIT 发布。

### 2.2 核心模型与入门指南（guide 第 1–5 节）

- 依赖声明 `cpui = "0.4.3"`，可选 features 为 `jpeg`、`webp`、`i18n`、`word-break` 四项，用途与体积说明取自指南第 1 节原文。
- 应用入口：结构体实现 `App` trait 的 `ui(&mut self, ui: &mut Ui<'_>)` 方法；`cpui::run(Options::new("计数器").size(360, 200), Counter::default()) -> Result<(), cpui::Error>`；README 另演示 `Options::default()` 写法。
- 立即模式三规则（指南第 3 节）：状态归应用所有（`&mut` 传给组件，下一帧显示新值）；只在收到输入、窗口尺寸变化、过渡动画进行中、延时提示到期时调用 `ui`，空闲不绘制，后台线程用 `Waker`，持续动画用 `ui.request_repaint()`，延时重绘用 `ui.request_repaint_after(Duration)`；一帧内 `ui` 可能运行两次，交互结果只在第一次返回，事件代码必须放在 `if` 内，`ui` 中不得做与交互无关的计数累加。
- 组件声明规则（第 4 节）：`ui.xxx(…)` 开始、链式设置、读取结果或语句结束时放入界面；builder 在放入前一直借用 `ui`，应在一条语句完成，需后用则 `.response()` 存变量；纯声明闭包写成语句块；所有接受文字处可用 `format_args!`，文字在创建组件时复制。
- `Response` 交互方法（第 4 节表）：`clicked()`、`double_clicked()`、`clicks()`、`secondary_clicked()`、`middle_clicked()`、`hovered()`、`pressed()`、`changed()`、`submitted()`、`lost_focus()`、`released()`、`response()`，以及 `rect()`（上一帧布局后的位置）；触屏上右键对应长按。
- 富文本：`ui.rich_text(|t| { t.text(..).bold(..).italic(..).code(..).link(key) / t.tag(..) })`，`.selectable()` 支持跨片段选中复制纯文本，`clicked_key()` / `middle_clicked_key()` / `key_with_response()` 取回链接或标签的应用指定键；无链接段落也要写键类型，如 `ui.rich_text::<()>(…)`。
- 值绑定组件（第 5 节）：`checkbox(&mut bool, …)`、`radio(&mut V, 值, …)`、`radio_group(&mut V)`、`switch`、`toggle`、`toggle_group(&mut Option<V>)`、`segmented(&mut V)`、`text_input(&mut String)`（`placeholder`/`multiline`/`autofocus`/`max_rows`/`h_fill`/`no_wrap`/`mono`）、`number_input(&mut N, 范围)`（`no_steppers`）、`slider`、`range_slider(&mut N, &mut N, 范围)`（N 为任意整数类型、`f32`/`f64`，`min_h(40)` 加高命中区）、`select(&mut V, &[(值, 文字)])`、`combobox`、`multi_combobox(&mut Vec<V>, …)`、`creatable(&mut Option<String>)`、`tabs`（`closable`）、`calendar`/`date_picker`/`calendar_range`/`date_range_picker`、`time_input(&mut Option<Time>)`（`min`/`max`/`step`/`no_steppers`）、`sidebar_item`/`sidebar_label`、`table(&columns, 行数)`、`pagination`（`siblings(n)`/`simple()`）、`steps(current).children(…)`（`item` 支持 `description`/`icon`/`failed`/`vertical()`）、`breadcrumb()`（`item`/`current`）、`description_list()`（`item`/`.text(..)`/`.children(..)`/`vertical()`/`list.key(id, ..)`）、`reorderable(&mut [T], key)`（`row`/`gap`/`w_fill`，Alt+方向键移动）、`progress`（未知工作量传 `None`）、`badge`/`alert`（`closable`/`closed`）、`spinner`/`kbd`/`empty`/`toast`、`field`（`description`/`error`/`required`）/`form`、`popover`/`hover_card`/`dropdown_menu`/`context_menu`/`menu_item`/`submenu`、`dialog`/`drawer`/`alert_dialog`、`floating_panel(&mut (x,y))`（`resizable`/`closable`）、`menu_bar`/`menu`/`menu_separator`/`menu_label`、`card`/`collapsible`/`accordion`/`separator`/`vertical_separator`、`image`/`icon`、`canvas`/`custom_area`、容器 `row`/`column`/`flow`/`grid`/`scroll`/`container`/`overlay`/`list`。
- 通用状态：`disabled(true)` 可停用整个容器；单项停用方法包括 `disabled_options`、`disabled_tabs`、`disabled_dates`、`disabled_week`；无可见标签的开关用 `aria_label`。（**2026-12-25 源码更正**：指南抓取文本中的 `disabled_week` 单数方法在 v0.4.3 不存在，日历实际方法为 `disabled_weekdays(&[u8])`，见 2.5 节 #3。）

### 2.3 列表、弹层、后台、自绘、窗口、测试（guide 第 6–11 节）

- 第 6 节：组件默认以"父组件 + 种类 + 同类兄弟序号"推导身份，条件显示的文字不影响后续组件身份；**会增删/重排的条目必须用 `ui.key(id, |ui| …)` 指定稳定键**（指南网页另写的 `list.key(id, …)` 在 v0.4.3 不存在；虚拟列表稳定行键是 `List::row_key(..)`，且列表通过 `ui.list(count)` 构造而非 `ui.list(|list| …)` 闭包，见 2.5 节 #3）。`ui.list()` 提供虚拟化，只构建可见项与少量缓冲，示例为十万行；`table` 先给列定义再在 `show` 闭包逐行声明，支持排序与多选（精确签名见 2.5 节 #3）。筛选模式：输入框 + 过滤后的 `Vec` 索引/数据。
- 第 7 节：弹出层开关由框架记录，声明内容的闭包可自由使用 `self`；弹出框/右键菜单从所属组件打开，对话框用应用指定的键打开（v0.4.3 精确签名为 `Ui::open_dialog(&mut self, key: impl Hash)`、`close_dialog(key)`、`is_dialog_open(&self, key) -> bool`、`dialog_dismissed(&self, key) -> bool`，见 2.5 节 #3）；`ui.is_dialog_open(key)`、`ui.dialog_dismissed(key)` 区分用户按 Esc/点遮罩/取消与应用主动关闭；`ui.reveal(key, open)` 控制子树淡出（淡出期不可交互、跳过焦点与辅助技术，完全隐藏后不再构建，支持 `.restore_focus(&trigger)`）；Tooltip 可用 `.tooltip("…")` 或 `ui.tooltip_with(&resp, "…").side(Side::Top).align(Align::Center).delay(Duration)`，支持 `.children(…)` 自定义内容，文字仍供读屏。
- 第 8 节：后台任务推荐 `std::thread` + `std::sync::mpsc`（或其他通道），工作线程不接触 `Ui`；通过 `Waker` 唤醒事件循环并在 `update`/`ui` 中 `try_recv` 排空消息后更新状态。
- 第 9 节：`canvas` 用 `Painter` 绘制路径/矩形/圆/线段/文字/图片等，适合图表与自定义图形；`custom_area` 提供任意自定义布局与命中；普通组件组合优先于自绘；自绘内容需自行考虑无障碍（见 accessibility 页与 2.5 节 #6 的源码方法清单）。
- 第 10 节：`ui.key_pressed(Key::Escape)`、`ui.shortcut_pressed(Shortcut::command('s'))` 检测按键；已被焦点组件或打开弹层处理的键不再上报；`ui.take_key(Key::Enter)` 可截留按键（补全菜单场景）；`actions!` 宏声明动作（id、标题、快捷键、启用条件），`Keymap` 绑定键位（`Keymap::new()` + `.bind::<A: Action>("键位", action)`，见 2.5 节 #3），菜单/按钮/快捷键共用同一动作与启用状态；多窗口通过 `AppControl::open_window(Window, Options)` 创建（`windows` 示例为权威用法），iOS/Android 忽略多窗口请求；不开窗口运行用 `cpui::run_in_background(Options, impl App) -> Result<(), Error>`（v0.4.3 签名已核实，见 2.5 节 #3）。
- 第 11 节：测试用独立 `cpui-test` crate（指南写 `cpui-test = "0.4.3"`，dev-dependency），提供测试台、`Setup`/`Role` 查询、模拟指针与键盘、推进时间、断言文本与无障碍树、截图/快照；另有 `Offscreen` 宿主可在无窗口环境直接驱动帧并取像素（详见 [testing.md](./testing.md)）。

### 2.4 专题页要点

- 布局页：长度单位为逻辑像素；默认 `row` 主轴水平、`column` 垂直；常用链式方法含 `w/h/min_w/min_h/max_w/max_h`、`p/px/py/pt/pr/pb/pl`、`gap/gap_x/gap_y`、`align_x/align_y`（`Align::Start/Center/End/Stretch`）、`justify`、`wrap`、`grow`、`shrink`、`scroll`；文字默认按宽度折行，`no_wrap` 截断/溢出行为以该页为准；`scroll` 容器只在一个方向滚动；`overlay`/`floating_panel` 用于叠放与自由定位。
- 主题页：`Theme` 为具名颜色与尺寸令牌集合，内置浅色/深色外观与五种灰阶；`Theme::light()`/`Theme::dark()`/`Theme::system()` 与 `ui.set_appearance(Appearance::Light/Dark/System)`；`Style` 为组件级样式覆盖，链式方法与容器/控件同名；支持强调色、字号基准、圆角、密度、字体族（比例/等宽）与动效开关；`Theme`/`Style`/`Options` 构造须以 `..Theme::light()`、`..Style::default()`、`..Options::default()` 结尾或用链式方法（版本策略页明确）。
- 国际化页：启用 `i18n` feature 后用 `t!` 宏取 Fluent 译文；内置语言为英语（默认）、简体中文、繁体中文、日语、韩语（`Locale` 取值以 rustdoc 为准）；可加载应用自带 `.ftl` 资源覆盖/新增语言；语言切换后整树下一帧重译；双向排版（bidi）与文字整形已支持，但 RTL 界面镜像尚在路线图。
- 自定义组件页：三种复用方式——返回部分界面的普通函数（`fn section(ui: &mut Ui, …)`）、带本地状态的函数组件模式、实现 `Widget` trait 的独立类型（`fn ui(self, ui: &mut Ui)` 一类入口，精确 trait 定义以 rustdoc 为准）；组件本地的展开/悬停等界面状态由框架或组件自身持有，应用数据仍归应用。
- 测试页：`cpui-test` 提供 `Harness`/`TestApp` 一类测试台（具体类型名以该页与 rustdoc 为准，技能 testing 参考按页面原文整理），支持按 `Role`/文本查找组件、`click`/`type_text`/按键、推进动画时间、断言可见文本与无障碍节点；截图对比与 `Offscreen` 用于 CI 无头渲染；官方仓库 CI 含 Linux 无头测试路径。
- 桌面集成页：文件打开/保存对话框（`FileDialog::open_file()`/`save_file()` 等构造器 + 扩展名过滤器 `FileFilter`）、剪贴板读写、系统拖放（接收 OS 文件拖入与应用内拖放载荷）；`cpui-desktop` crate 提供单实例、全局快捷键、托盘图标（指南写 `cpui-desktop = "0.4.3"`）；Linux 桌面行为依赖桌面环境与门户实现。
- 通知页：`cpui-notify = "0.4.3"`，发送系统通知，支持标题/正文/图标、动作按钮、文本回复与点击回调；权限与不支持平台的降级行为按该页说明（移动端/无通知守护进程的 Linux 环境需处理不可用）。
- 分发页：CPUI 不负责打包；桌面用 `cargo-packager`（`cargo install cargo-packager --locked`），产物为 macOS `.app`/`.dmg`、Windows `.exe`(NSIS)/`.msi`(WiX)、Linux `.deb`/AppImage/Pacman；配置在 `[package.metadata.packager]` 或 `Packager.toml`，`before-packaging-command` 需自行构建；macOS 签名 + `xcrun notarytool` 公证（`APPLE_KEYCHAIN_PROFILE`），`spctl --assess` 验证；Windows 用 `#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]` 去控制台；Linux 发布包应在 glibc 2.28 同等或更老基线（Debian 10/AlmaLinux 8 或容器）构建；iOS 走 Xcode + 静态库（`aarch64-apple-ios`/`-sim` target），Android 走 cargo-ndk + Gradle（`aarch64-linux-android`，`cpui.abis`，`CpuiActivity` 与 `android/java/` 源码随 crate 提供）；发布前用 `cargo-about` 生成第三方许可；应用内自动更新可用 cargo-packager 的 updater 库。
- 性能页：官方给出帧预算、测量手段（含 `CPUI_TRACE` 环境变量输出与 `cpui-bench` 基准程序，测量环境为特定 macOS 机型与开发版提交），并强调数字随硬件/版本变化，引用时须带测量条件；稳定帧不分配内存、空闲不绘制、差异区域重绘、大面积重绘多线程分摊。
- 版本策略页：0.x 遵循 Cargo 约定——修订号兼容、次版本可能不兼容；承诺范围为 `cpui` 根模块导出的应用层（`App`/`Ui`/组件/`Style`/`Theme`）、宿主层（`Context`/`Input`/`FrameOutput`/`Offscreen`）与再导出的渲染层类型；`Key`/`IconName`/`Stroke` 等枚举 `#[non_exhaustive]`，`Response`/`Input`/`FileDialog`/`Font`/`Motion` 等结构体不可全字段构造（用 `default()`/构造器）；`Theme`/`Style`/`Options` 不标 non_exhaustive 但必须以 `..` 结尾；弃用条目至少保留到下一个次版本才删除；CHANGELOG 分 Added/Changed/Deprecated/Removed/Fixed，Breaking 条目附新旧写法。
- 设计页：一帧生命周期——`ui` 描述 → 组件位置取上一帧布局 → 界面描述完后计算本帧布局 → 输入/动作/布局变化时同帧反复重建直到稳定 → 差异绘制；六条接口原则（元素只有一种写法、样式只有一套词汇、应用数据由应用持有而界面状态由框架管理、事件以返回值表示、默认值覆盖常见情况、语法不占内存）；分层为 `cpui`（框架）+ `cpui-render`（渲染层），窗口/事件来自 winit，无障碍来自 AccessKit。

### 2.5 v0.4.3 tag 源码与 crates.io 复核（2026-12-25，对应原第 3 节 #1–#7）

方法：浅克隆上游 tag `v0.4.3`（`https://github.com/DEEIX-AI/cpui`，tag 指向 commit `1ae45c625a4f63c00e7c4814a406711393dda7bc`）到临时目录，对 `crates/cpui/src/**`、各 crate `Cargo.toml`、`tools/`、`scripts/web.sh`、`.github/workflows/ci.yml` 逐文件 grep/阅读；发布状态走 crates.io 匿名 API（`https://crates.io/api/v1/crates/<name>`）。本轮环境无 Rust 工具链，未做 cargo 编译（缺口见本节末）。下列编号与正文各参考文档中的“doc-sources 2.5 #n”互指。

- **#1 WebAssembly/浏览器口径——已确认（维持“非正式支持目标”表述，但存在官方示例构建路径）**：`.github/workflows/ci.yml` 的 `targets` job 注释明确 “Targets that are checked, not run: iOS, Android and the browser”；CI 中 WASM 唯一编译检查是 `cargo clippy -p cpui-site-live --target wasm32-unknown-unknown`（`tools/site-live`，`crate-type = ["cdylib"]`，仅该站点 crate 在 wasm32 下依赖 `cpui` + `wasm-bindgen` + `js-sys`，供官网 live demo）。`scripts/web.sh <example>|site` 提供官方示例构建路径：`cargo build --release --target wasm32-unknown-unknown -p cpui --example <name>`，再用版本与 `Cargo.lock` 匹配的 `wasm-bindgen` 处理，可选 `wasm-opt`。浏览器无系统字体，必须用 `FontSpec::Bytes` 内嵌字体（`hello.rs` 内有 `#[cfg(target_arch = "wasm32")]` 范例，字体文件在 `assets/fonts/Inter-*.ttf`）。结论：**示例与官网 live demo 有受控 WASM 构建路径；把 CPUI 应用当常规 wasm-pack Web 应用发布不在 CI/文档承诺内**。已回填 [ecosystem-and-versioning.md](./ecosystem-and-versioning.md) 第 5 节与 [theme-i18n.md](./theme-i18n.md) Web 段。
- **#2 六个 crate 的独立发布——已确认**：`cpui`、`cpui-render`、`cpui-icons`、`cpui-test`、`cpui-desktop`、`cpui-notify` 在 crates.io 的 `max_stable_version` 均为 **0.4.3**，且同为 2026-12-21T03:38:40Z 前后同批发布（核心 crate 03:38:40Z，desktop/notify/test 为 03:38:47–48Z）。指南里的 `cpui-desktop = "0.4.3"`、`cpui-notify = "0.4.3"`、`cpui-test = "0.4.3"` 均可直接从 crates.io 拉取。已回填 [ecosystem-and-versioning.md](./ecosystem-and-versioning.md) 与 [windows-desktop.md](./windows-desktop.md)。
- **#3 方法级签名——已对照源码确认，并修正指南网页的两处实质错误**：
  - **纠错 A（虚拟列表身份/构造）**：v0.4.3 **不存在** `Ui::list(|list| …)` 闭包构造，也**不存在** `list.key(..)` 方法。实际签名：`Ui::list(&mut self, count: usize) -> List`（`ui/list.rs`）；稳定行键为 `List::row_key::<K: Hash>(self, key: impl Fn(usize) -> K) -> KeyedList`；`List::show` / `KeyedList::show` 均返回 `Response`；滚动位置用 `Ui::top_row(&self, list: &Response) -> (usize, f32)` 与 `Ui::set_top_row(&mut self, list: &Response, row: usize, offset: impl Length)`；链式配置含 `.row_height(impl Length)`、`.estimated_row_height(..)`、`.fill()`、`.stick_to_end()`。普通子树稳定身份用 `Ui::key<R>(&mut self, key: impl Hash, f: impl FnOnce(&mut Ui<'_>) -> R) -> R`（内部 id 为 `("key", key)`）。
  - **纠错 B（日历禁用工作日）**：只有 `Calendar::disabled_weekdays(self, weekdays: &[u8])`（`ui/calendar.rs` 多处），**没有** `disabled_week` 单数方法；指南抓取文本中的 `disabled_week` 已在 [widgets-forms.md](./widgets-forms.md) 改正。
  - 对话框（`ui/popup.rs`）：`Ui::open_dialog(&mut self, key: impl Hash)`、`close_dialog(key)`、`dialog_dismissed(&self, key) -> bool`、`is_dialog_open(&self, key) -> bool`。
  - 表格（`ui/table.rs`）：`TableColumn::new("..").sortable()`；`Table::selected(&mut Option<usize>)`（单选）、`Table::selection(&mut BTreeSet<usize>)`（多选，⌘/Ctrl 点选、Shift 区间、⌘A 全选）、`Table::sort(&mut Option<Sort>)`；终态 `show(self, impl FnMut(&mut TableRow, usize)) -> TableResponse`；`Sort::ascending(usize)` / `Sort::descending(usize)` 为 const 构造，**行排序由应用自己做**（如 `sort.order(a.cmp(b))`）；`TableResponse` 暴露 `response()`、`activated() -> Option<usize>`、`hovered() -> Option<usize>`、`changed()`、`sort_changed() -> bool`。
  - 树（`ui/tree.rs`）：`Ui::tree<'u, T: PartialEq + Hash>(&'u mut self, selected: &'u mut Option<T>) -> Tree`，链式 `.selection(&mut BTreeSet<T>)`、`.expanded(&mut BTreeSet<T>)`、`.children(impl FnOnce(&mut TreeUi<T>))`；叶子由 `TreeUi::item(value: T, label: impl Display) -> TreeItem` 创建，`TreeItem` 有 `.icon(Into<IconSource>)`、`.default_open(bool)`、`.show() -> Response`、`.children(..) -> Response`。
  - 拖放（`ui/drag.rs`）：`Ui::drag_source<T: 'static>(&mut self, response: &Response, payload: impl FnOnce() -> T) -> bool`；`Ui::drop_target<T>(&mut self, response: &Response) -> DropTarget<T>`，`DropTarget::drop(&mut self) -> Option<T>`（另有 `.hovered()`、`.payload()`、`.pointer_relative()`）；`Ui::take_dropped_outside<T>() -> Option<T>`；`drag_preview(..)` 负责拖动跟随渲染。
  - 文件对话框（`ui/file_dialog.rs`）：构造器 `FileDialog::open_file()` / `open_files()` / `open_folder()` / `save_file()`，链式 `.title(Into<String>)`、`.directory(Into<PathBuf>)`、`.file_name(Into<String>)`、`.filter(name: Into<String>, extensions: &[&str])`；`Ui::show_file_dialog(key: impl Hash, dialog: FileDialog)`、`Ui::file_dialog_result(key) -> Option<&[PathBuf]>`、`Ui::file_dialog_outcome(key) -> Option<FileDialogOutcome<'_>>`；`FileDialogOutcome` 为 `#[non_exhaustive]` 枚举，变体 `Chosen(&[PathBuf])` / `Cancelled` / `Unavailable`。
  - 后台/唤醒/窗口（`app.rs`、`ui.rs`）：`cpui::Waker`（内部 `Arc<dyn Fn() + Send + Sync>`），`Waker::new(impl Fn() + Send + Sync + 'static)`、`.wake()`；`AppControl::waker(&self) -> Waker`、`Ui::waker(&self) -> Waker`；`cpui::run_in_background(options: Options, app: impl App) -> Result<(), Error>`；`App::close_requested(&mut self, window: Window) -> bool` 为 trait 默认方法；`App::update(&mut self, app: &mut AppControl<'_>)`；`AppControl::open_window(&mut self, window: Window, options: Options)`、`AppControl::windows(&self) -> &[Window]`。
  - 动作与键位（`action.rs`）：`macro_rules! actions` 声明动作；`Keymap::new()`、`Keymap::bind<A: Action>(self, key: &str, action: A) -> Keymap`、`.keys(action)`、`.with_overrides(text: &str) -> (Keymap, Vec<KeymapProblem>)`、`.to_text()`、`.action(action) -> bool`、`.trigger(action)`、`.set_action_enabled(..)`、`.key_for(..)`。
  - 以上已回填 [widgets-forms.md](./widgets-forms.md)、[data-collections.md](./data-collections.md)、[core-concepts.md](./core-concepts.md)、[windows-desktop.md](./windows-desktop.md)；升级版本时仍建议用 `cargo doc -p cpui --open` 复核。
- **#4 i18n 示例——已确认存在**：`crates/cpui/examples/i18n.rs` 存在，文件头给出 `cargo run -p cpui --example i18n --features i18n`；`Cargo.toml` 中有 `[[example]] name = "i18n"` 且 `required-features = ["i18n"]`；示例使用 `cpui::i18n::Translations` 与 `cpui::t!`，资源在 `examples/locales/{en-US,zh-CN}/app.ftl`，另有 `crates/cpui/tests/i18n.rs`。早先“示例目录只有 9 个 .rs”的说法是抓取遗漏（tag 下实为 10 个，见 2.1）。已回填 [theme-i18n.md](./theme-i18n.md)。
- **#6 自绘 API 清单——已确认**：`Ui::canvas(width: impl Into<Sizing>, height: impl Into<Sizing>) -> Canvas`（`ui/canvas.rs`），终态方法 `Canvas::paint(self, draw: impl FnOnce(&mut Painter<'_>)) -> Response`；`Canvas` 链含 `.opaque()`、`.revision(..)`、`.focusable()`、`.keys(&[Key])`、`.ime()`、`.aria_role(accesskit::Role)`、`.aria_label(..)`、`.aria_description(..)`、`.aria_value(..)`、`.aria_range(value, min, max)`、`.rounded(..)`、`.pointer_events_none()`、`.track_pointer()`。`Painter`（`ui/painter.rs`）恰好 **17 个公开方法**：`size()`、`response()`、`theme()`、`rect(Rect, Color)`、`rounded(Rect, impl Into<Corners>, Color)`、`fill_gradient(..)`、`line(from, to, width, Color)`、`circle(center, radius, width, Color)`、`fill_path(&Path, FillRule, Color)`、`fill_path_gradient(..)`、`stroke_path(&Path, StrokeStyle, Color)`、`icon(IconName, Rect, Color)`、`text(Font, at, impl Display, Color)`、`measure(Font, &str) -> f32`、`ime()`、`ime_caret(Rect)`、`opaque()`——**Painter 没有位图方法**；位图/裁剪/直绘走 `Ui::custom_area(tag: u32, width: impl Into<Sizing>, height: impl Into<Sizing>) -> Element<'_, 'a, CustomArea>` 配合 `App::paint(&mut self, tag: u32, frame: &mut Frame<'_>, rect: Rect)`（官方 doctest 签名，`Frame` 来自 `cpui-render`）。坐标为逻辑像素，物理像素比例用 `Ui::scale_factor()`。已回填 [custom-ui.md](./custom-ui.md)。
- **#7 `cpui-bench` 与 `CPUI_TRACE`——已确认**：基准程序位于 **`tools/cpui-bench/`**（`Cargo.toml` 包名与二进制名均为 `cpui-bench`，入口 `src/main.rs`），运行 `cargo run --release -p cpui-bench`；支持 `--window <name>`（参数解析在 `main.rs` 约 L536–541；内部以 `command.args(["--window", name]).env("CPUI_TRACE", "1")` 启动被测窗口，并用 `ps -o time= -p <pid>` 采样 CPU 时间）、`--at`、`--size`。`CPUI_TRACE` 开关在 `app/runner.rs` 为 `std::env::var_os("CPUI_TRACE").is_some()`——**设置为任意值（含空串）即开启**，常用 `CPUI_TRACE=1`；`Shared::mark`（`view.rs` 约 L142–147）输出 `cpui: {step} at {ms:.1} ms`，runner 另输出 `window opened/closed` 与 `event Focused/Occluded/Touch` 等（`RedrawRequested` 不打印）。官方性能页数字来自开发提交 `fb462866`（晚于 0.2.1）与 M4 Pro 机型，**不可外推为 0.4.3 在一般硬件上的基准**。已回填 [delivery.md](./delivery.md) 9.3 节。
- **本轮未完成的验证**：沙箱内没有 `rustc`/`cargo`（`which cargo rustc` 均无，`~/.cargo`、`~/.rustup` 不存在），未执行第二层要求的 cargo 最小示例编译；v0.4.3 要求 edition 2024 与 `rust-version = "1.89"`，需在具备 Rust ≥ 1.89 稳定工具链及 Linux 桌面系统库（xkbcommon、wayland、fontconfig 等 `-sys` 依赖）的环境补做。源码级签名核对不能替代编译器验证。

## 3. 待核实清单

原 7 条中 #1、#2、#3、#4、#6、#7 已于 2026-12-25 凭 v0.4.3 tag 源码与 crates.io API 关闭，结论见 **2.5 节**；仅剩原 #5（真实 Linux 桌面环境实测）保留在下表，按校验规则重新编号为 1。

| # | 条目 | 出现位置 | 影响面 | 处理方式 / 验证途径 |
|---|---|---|---|---|
| 1 | （原 #5）Linux 下 `cpui-desktop`（全局快捷键/托盘/单实例）与 `cpui-notify` 在不同桌面环境（GNOME/KDE/Wayland/X11）的可用性边界、缺失门户/通知守护进程时的具体降级行为；v0.4.3 CI 已用 `scripts/portal-test.sh --all-features` 在 `dbus-run-session` 中配合 `scripts/mock_portal.py`、`scripts/mock_status_notifier.py` 覆盖门户/托盘协议路径（运行 `cargo test -p cpui --lib platform::linux -- --include-ignored` 与 `cpui-desktop` 的 `portal`/`tray` 忽略测试），但真实发行版/桌面与无守护进程场景仍未实测 | `references/windows-desktop.md` | 中：影响 Linux 发行版适配与安装包依赖声明 | 在 Ubuntu GNOME/Wayland、KDE Plasma 与纯 X11 窗口管理器实跑上游 desktop/notify 示例，观察缺失门户/通知守护进程时的降级；对照分发页 deb 依赖（libx11、xcb、xkbcommon、wayland-client、fontconfig 等）补充运行时依赖；实测后关闭本条并把环境、版本与结论写入 2.5 节 |

## 4. 内容更新约定

- 升级版本基线时：先更新本文件标题、第 1 节入口与第 2.1 节元数据（版本号、发布时间、Rust 版本、平台表），再逐个主题参考文档对照新版 CHANGELOG 的 Breaking 条目修订。
- 新增/修改事实性内容时，同步更新第 2 节（已核对，注明来源页面与日期）或第 3 节（待核实）；待核实条目解决后从第 3 节删除，并把结论（含 rustdoc 链接或实测环境）写入第 2 节（2026-12-25 第一轮源码复核集中记录在 2.5 节）。
- 方法级签名核对优先用与 crates.io 发布版对应的 git tag（如 `v0.4.3`）浅克隆源码，配合 crates.io 匿名 API 验证发布状态；引用时固定到 tag/commit 与文件路径，避免把 main 分支新提交当成发布版事实。源码静态核对不能替代 `cargo build`/实机运行，后者需在条目里注明未完成原因与所需工具链/环境。
- 引用官方资料一律给出 `https://cpui.io/zh-cn/...` 或 GitHub 永久链接（必要时固定到 tag，如 `https://github.com/DEEIX-AI/cpui/tree/v0.4.3/...`）；抓取日期写在本节或条目末尾。
- 技能仓库不复制上游 Apache-2.0 源码与商标素材；代码片段保持简短并以教学为目的，完整示例引导用户运行上游 `crates/cpui/examples/`。
- 无法从资料确认的 API、参数、默认值与平台行为，必须在正文写 `⚠️ 待核实：…` 并在第 3 节登记编号；禁止为了"看起来完整"而编造方法名。
- 每次改动后在仓库根运行 `python3 scripts/check_skill_docs.py --skill cpui`，确认 frontmatter、代码围栏、表格列数、相对链接与待核实双向一致性全部通过。
