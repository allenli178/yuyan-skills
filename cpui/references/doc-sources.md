# 官方资料索引与核实记录（cpui 技能）

本文件解决两个问题：**内容从哪来**、**哪些还需要核实**。所有子技能与参考文档中出现的 `⚠️ 待核实` 实质性标注，都必须在本文件第 3 节登记；校验脚本 `python3 scripts/check_skill_docs.py --skill cpui` 会做双向一致性检查。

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

本地核对手段：方法级 API 以 `cargo doc -p cpui --open` 生成的 rustdoc 为准（在线镜像 <https://docs.rs/cpui>，本次未逐页抓取）；示例源码可在克隆仓库后对照 `crates/cpui/examples/`。

## 2. 已核对条目（2026-12-25 逐条查过原文）

### 2.1 版本、仓库与许可

- crates.io API：`cpui` 的 `max_stable_version` 与 `newest_version` 均为 **0.4.3**，发布时间 2026-12-21；近期版本序列为 0.4.3（12-21）、0.4.2（12-20）、0.4.1（12-20）、0.4.0（12-17）、0.3.0（12-12）、0.2.1（12-10）；抓取时点累计下载约 24263。
- 仓库根 `Cargo.toml`（main 分支）：workspace 成员为 `crates/*` 与 `tools/*`；`workspace.package` 为 `version = "0.4.3"`、`edition = "2024"`、`rust-version = "1.89"`、`license = "Apache-2.0"`、`repository = "https://github.com/DEEIX-AI/cpui"`、`homepage = "https://cpui.io"`，作者 Chenyme 与 DEEIX AI。
- `crates/` 目录实际包含 6 个 crate：`cpui`、`cpui-render`、`cpui-icons`、`cpui-desktop`、`cpui-notify`、`cpui-test`（经 GitHub 目录页 HTML 核对；各 crate 是否都独立发布到 crates.io 见 #2）。
- `crates/cpui/examples/` 目录实际包含 9 个示例文件：`canvas.rs`、`catalog.rs`、`gallery.rs`、`hello.rs`、`icons.rs`、`list.rs`、`overlay.rs`、`theme.rs`、`windows.rs`。中文 README 的示例命令列出其中 8 个（未列 `overlay`），入门指南第 12 节推荐 5 个（`hello`、`list`、`canvas`、`theme`、`windows`）；i18n 专题提到的 `i18n` 示例不在该目录列表中（见 #4）。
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
- 通用状态：`disabled(true)` 可停用整个容器；单项停用方法包括 `disabled_options`、`disabled_tabs`、`disabled_dates`、`disabled_week`；无可见标签的开关用 `aria_label`。

### 2.3 列表、弹层、后台、自绘、窗口、测试（guide 第 6–11 节）

- 第 6 节：组件默认以"父组件 + 种类 + 同类兄弟序号"推导身份，条件显示的文字不影响后续组件身份；**会增删/重排的条目必须用 `ui.key(id, |ui| …)`（或 `list.key(id, …)`）指定稳定键**。`ui.list()` 提供虚拟化，只构建可见项与少量缓冲，示例为十万行；`table` 先给列定义再在 `show` 闭包逐行声明，支持排序与多选。筛选模式：输入框 + 过滤后的 `Vec` 索引/数据。
- 第 7 节：弹出层开关由框架记录，声明内容的闭包可自由使用 `self`；弹出框/右键菜单从所属组件打开，对话框用应用指定的键打开（`open_dialog(key)`、`close_dialog(key)` 一类方法，精确签名以 rustdoc 为准，见 #3）；`ui.is_dialog_open(key)`、`ui.dialog_dismissed(key)` 区分用户按 Esc/点遮罩/取消与应用主动关闭；`ui.reveal(key, open)` 控制子树淡出（淡出期不可交互、跳过焦点与辅助技术，完全隐藏后不再构建，支持 `.restore_focus(&trigger)`）；Tooltip 可用 `.tooltip("…")` 或 `ui.tooltip_with(&resp, "…").side(Side::Top).align(Align::Center).delay(Duration)`，支持 `.children(…)` 自定义内容，文字仍供读屏。
- 第 8 节：后台任务推荐 `std::thread` + `std::sync::mpsc`（或其他通道），工作线程不接触 `Ui`；通过 `Waker` 唤醒事件循环并在 `update`/`ui` 中 `try_recv` 排空消息后更新状态。
- 第 9 节：`canvas` 用 `Painter` 绘制路径/矩形/圆/线段/文字/图片等，适合图表与自定义图形；`custom_area` 提供任意自定义布局与命中；普通组件组合优先于自绘；自绘内容需自行考虑无障碍（见 accessibility 页与 #6）。
- 第 10 节：`ui.key_pressed(Key::Escape)`、`ui.shortcut_pressed(Shortcut::command('s'))` 检测按键；已被焦点组件或打开弹层处理的键不再上报；`ui.take_key(Key::Enter)` 可截留按键（补全菜单场景）；`actions!` 宏声明动作（id、标题、快捷键、启用条件），`Keymap` 绑定键位，菜单/按钮/快捷键共用同一动作与启用状态；多窗口通过应用级窗口构建方法创建（`windows` 示例为权威用法），iOS/Android 忽略多窗口请求；不开窗口运行用后台模式（`run_in_background` 一类入口，精确签名以 rustdoc 为准）。
- 第 11 节：测试用独立 `cpui-test` crate（指南写 `cpui-test = "0.4.3"`，dev-dependency），提供测试台、`Setup`/`Role` 查询、模拟指针与键盘、推进时间、断言文本与无障碍树、截图/快照；另有 `Offscreen` 宿主可在无窗口环境直接驱动帧并取像素（详见 testing 子技能参考）。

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

## 3. 待核实清单

7 条按"**能不能靠资料解决**"管理：能查 rustdoc/仓库的标为 A 类（查文档即可），需要真实桌面/移动环境运行的标为 B 类（需环境实测）。已解决条目从本表移除，并在第 2 节记录结论。

| # | 条目 | 出现位置 | 影响面 | 处理方式 / 验证途径 |
|---|---|---|---|---|
| 1 | CPUI 对 WebAssembly/浏览器目标的正式支持口径：设计页明确"浏览器不是正式支持平台，WASM 仅用于官网实时示例"，但仓库 `Cargo.toml` 含 `wasm-bindgen`/`js-sys`/`web-sys` 依赖，指南个别段落提到网页行为（如浏览器无系统字体、置顶限制）；0.4.3 能否直接 `wasm-pack` 构建应用、支持到什么程度未在指南给出 | `references/ecosystem-and-versioning.md` | 中：避免给用户"可正式发布 Web 版"的错误预期 | 查仓库 CI（`.github/workflows/`）、`crates/cpui` 的 `cfg(target_arch = "wasm32")` 模块与官网示例构建脚本；结论回填生态参考并在正文保留"非官方支持目标" |
| 2 | `cpui-test`、`cpui-desktop`、`cpui-notify`、`cpui-icons`、`cpui-render` 是否都已独立发布到 crates.io 及是否与 `cpui` 严格同版本（指南均写 `= "0.4.3"`，`Cargo.toml` 仅证实 workspace 内 `cpui`/`cpui-render`/`cpui-icons` 的 path+version 依赖） | `references/ecosystem-and-versioning.md` | 中：影响 `[dev-dependencies]` 与独立安装命令是否可直接复制 | 查 crates.io API 各 crate（`https://crates.io/api/v1/crates/<name>`）；未发布的 crate 改为 git/path 依赖写法或注明"随仓库使用" |
| 3 | 指南提到的方法级精确签名尚未逐一对照 rustdoc，包括但不限于：对话框开关方法名（`open_dialog`/`close_dialog`）、`Waker` 的获取与唤醒 API、`App::update`/`App::close_requested` 等 trait 方法、`run_in_background` 入口、多窗口构建方法、`Keymap`/`actions!` 宏的完整参数、`ui.key` 与 `list.key` 闭包签名、`table` 列定义与 `TableResponse` 字段、`FileDialog`/`FileFilter` 完整构造参数 | `skills/widgets-forms/references/widget-catalog.md`、`skills/data-collections/references/lists-tables-dnd.md` | 高：技能中的方法名若与 0.4.3 rustdoc 有出入，直接导致编译失败 | 以 `cargo doc -p cpui --open`（或 docs.rs/cpui/0.4.3）逐模块核对；克隆仓库运行 `hello`/`gallery`/`overlay`/`windows` 示例验证；核对后把确定签名回填各子技能参考并移除本标注 |
| 4 | i18n 专题页给出的 `cargo run -p cpui --example i18n --features i18n` 示例，在本次抓取的 `crates/cpui/examples/` 目录列表（9 个 `.rs`）中未出现；可能位于其他 crate、`examples/` 子目录、较新 main 提交或页面预发内容 | `skills/theme-i18n/references/theme-and-locale.md` | 低：仅影响跟随示例动手的路径 | 克隆 main 后 `find . -name '*i18n*'` 与 `cargo run --example` 自动补全确认；若示例不存在则在正文删除该运行命令，只保留 `.ftl` 与 `t!` 写法 |
| 5 | Linux 下 `cpui-desktop`（全局快捷键/托盘/单实例）与 `cpui-notify` 在不同桌面环境（GNOME/KDE/Wayland/X11）的可用性边界、缺失门户/通知守护进程时的具体降级行为，指南只给原则性说明 | `skills/windows-desktop/references/desktop-integration.md` | 中：影响 Linux 发行版适配与安装包依赖声明 | 在 Ubuntu（GNOME/Wayland）、KDE 与纯 X11 环境实跑 `cpui-desktop`/`cpui-notify` 示例；对照 `distribution` 页 deb `depends` 列表（libx11/xcb/xcb/xkbcommon/wayland-client/fontconfig）补充运行时依赖 |
| 6 | 自绘 API 全量清单未核对：`Painter` 的方法集合、`canvas` 与 `custom_area` 的事件/命中接口、`Frame`/`App::paint` 的生命周期与坐标/DPI 换算、自绘组件如何完整接入 AccessKit 与 IME | `skills/custom-ui/references/custom-drawing-a11y.md` | 中：复杂图表/自绘控件任务可能缺少关键方法 | 读 `cpui` rustdoc 的 `canvas`/`paint`/`widget` 模块与 `canvas.rs` 示例源码；按示例整理最小可编译自绘片段后回填 |
| 7 | 性能页提到的 `cpui-bench` 基准程序在仓库中的实际路径（workspace 通配为 `tools/*` 与 `crates/*`，未展开 `tools/` 目录）、运行命令与 `CPUI_TRACE` 输出字段未核对；官方对比数字来自特定开发版提交与特定 macOS 机型，不可直接当作当前版本基准 | `skills/delivery/references/packaging-and-quality.md` | 低：影响性能复测路径，不影响功能开发 | 抓取 `tools/` 目录树与性能页原文脚注；本地 `cargo run -p cpui-bench --release`（若包名不同以 `cargo metadata` 为准）复测并记录自有硬件数据 |

## 4. 内容更新约定

- 升级版本基线时：先更新本文件标题、第 1 节入口与第 2.1 节元数据（版本号、发布时间、Rust 版本、平台表），再逐个子技能对照新版 CHANGELOG 的 Breaking 条目修订。
- 新增/修改事实性内容时，同步更新第 2 节（已核对，注明来源页面与日期）或第 3 节（待核实）；待核实条目解决后从第 3 节删除，并把结论（含 rustdoc 链接或实测环境）写入第 2 节。
- 引用官方资料一律给出 `https://cpui.io/zh-cn/...` 或 GitHub 永久链接（必要时固定到 tag，如 `https://github.com/DEEIX-AI/cpui/tree/v0.4.3/...`）；抓取日期写在本节或条目末尾。
- 技能仓库不复制上游 Apache-2.0 源码与商标素材；代码片段保持简短并以教学为目的，完整示例引导用户运行上游 `crates/cpui/examples/`。
- 无法从资料确认的 API、参数、默认值与平台行为，必须在正文写 `⚠️ 待核实：…` 并在第 3 节登记编号；禁止为了"看起来完整"而编造方法名。
- 每次改动后在仓库根运行 `python3 scripts/check_skill_docs.py --skill cpui`，确认 frontmatter、代码围栏、表格列数、相对链接与待核实双向一致性全部通过。
