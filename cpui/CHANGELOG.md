# 变更记录（cpui 技能）

本文件记录 `cpui/` 技能包的版本变更。约定：

- 版本号对应**技能包版本**（从 1.0.0 起），并在条目里注明对齐的 CPUI 上游版本。
- 每次改动按 `适配 / API 变化 / 新增 / 修改 / 待核实` 分类追加，新的写在最上面。
- 待核实项用 doc-sources 第 3 节的编号引用（`#n`），便于回溯；已解决的条目写明结论并同步移到 [doc-sources.md](./references/doc-sources.md) 第 2 节。
- 每条变更给出"改了什么 + 为什么 + 涉及文件"，不接受只写"优化文档"。

## 1.0.0 — 2026-12-25（首次发布，对齐 CPUI 0.4.3）

### 适配

- 首次落地 CPUI 技能包，内容以 **CPUI 0.4.3**（crates.io 2026-12-21 发布的最新稳定版）与 2026-12-25 抓取的官方中文指南（<https://cpui.io/zh-cn/guides/>）为准；仓库元数据（`Cargo.toml`、README、CHANGELOG、`crates/` 与 `examples/` 目录）取自 GitHub `DEEIX-AI/cpui` 的 `main` 分支。
- 明确上游许可是 **Apache-2.0**（见上游 `LICENSE` 与 `NOTICE`，渲染层拆分自 Winc）；本技能包仅整理公开文档与原创示例，技能文档本身按团队仓库根 [LICENSE.md](../LICENSE.md) 以 MIT 发布。

### 新增

- 顶层 [SKILL.md](./SKILL.md)：单一技能入口，包含 CPUI 定位（纯 CPU 渲染的原生 Rust 立即模式 GUI 框架）、适用边界、版本/平台基线、标准执行流程、10 个主题的索引表、跨主题通用约定、组合场景与自检清单。
- `references/` 下共 13 篇 Markdown 参考：
  - 共享参考 3 篇：
    - [core-concepts.md](./references/core-concepts.md)：帧模型、`App`/`Ui`/`Response`、状态所有权、组件身份、链式 API 与接口设计原则。
    - [ecosystem-and-versioning.md](./references/ecosystem-and-versioning.md)：crate 生态、feature、平台矩阵、资料地图与 0.x 版本策略。
    - [doc-sources.md](./references/doc-sources.md)：官方资料入口、已核对条目（含 2.5 节 v0.4.3 tag 源码/crates.io 复核记录）与待核实清单（第一轮核实后仅剩 1 条 Linux 桌面实测项）。
  - 主题参考 10 篇（每篇合并原主题工作流与深度速查，含可复制代码和检查项）：
    - [app-fundamentals.md](./references/app-fundamentals.md)：应用骨架、帧更新三规则、重绘调度、后台任务与 `Waker`。
    - [widgets-forms.md](./references/widgets-forms.md)：组件声明、`Response` 方法、40+ 组件分类速查、表单校验与富文本。
    - [layout.md](./references/layout.md)：容器、尺寸/间距/对齐、溢出、滚动与定位速查。
    - [theme-i18n.md](./references/theme-i18n.md)：主题令牌、外观/字体/动效、Fluent 国际化与 RTL 现状。
    - [data-collections.md](./references/data-collections.md)：key 身份、虚拟列表、表格/树、筛选、重排与拖放。
    - [overlays-actions.md](./references/overlays-actions.md)：弹出层/对话框/菜单/Toast/Tooltip、`actions!` 与键位映射。
    - [windows-desktop.md](./references/windows-desktop.md)：窗口控制、多窗口、后台运行、文件对话框/剪贴板、`cpui-desktop`/`cpui-notify`。
    - [custom-ui.md](./references/custom-ui.md)：函数组件/`Widget` trait、`canvas`/Painter、`custom_area`、动画与自绘无障碍。
    - [testing.md](./references/testing.md)：`cpui-test` 测试台、模拟输入、断言、快照与 `Offscreen` 离屏渲染。
    - [delivery.md](./references/delivery.md)：cargo-packager 打包、签名公证、iOS/Android 工程、性能预算与升级清单。
- 仓库根 [README.md](../README.md) 目录结构章节新增「### 4. cpui」小节，并把整仓安装注释中的技能清单补上 cpui。
- 新增本文件 `cpui/CHANGELOG.md`。

### 结构调整（同日重构，1.0.0 尚未打 tag/对外发布）

- 按使用要求将首版草稿中的 `cpui/skills/` 多子技能结构合并为**单一技能结构**：删除 `cpui/skills/` 目录，原 10 个子技能 `SKILL.md` 的工作流与其 `references/` 深度文档分别合并为 `cpui/references/<topic>.md`；顶层 `SKILL.md` 只保留执行流程、主题索引、通用约定与自检。因 1.0.0 尚未发布，本次结构调整并入 1.0.0，不另增版本号。
- 同步修正合并文档中的全部相对链接、跨主题引用与“子技能”措辞，并把 [doc-sources.md](./references/doc-sources.md) 第 3 节的待核实出现位置改登到新的 `references/<topic>.md` 路径。原因是避免一个技能包内出现 11 个可被 Skills CLI 发现的 `SKILL.md`，同时让入口文件保持轻量、细节按主题加载；本次调整不删除原有技术内容。

### 验证与修正（同日两层验证，1.0.0 未发布，并入本版本）

- **技能可用性（skills CLI）**：在仓库根执行 `npx -y skills@latest add ./cpui --list` 仅识别出 **1 个技能 `cpui`**（重构前的 11 个 `SKILL.md` 问题消除）；在临时目录以本地路径源实际安装（`add <abs>/cpui --skill cpui -y`）得到 `Installed 1 skill`，安装目录含 `SKILL.md`、`CHANGELOG.md` 与 `references/` 下 13 篇共 15 个 Markdown，与工作区 `cpui/` 逐文件 `diff -r` 完全一致，`skills list` 仅显示 `cpui`。
- **触发与索引走查**：用 12 个典型提问（10 个主题 + WASM 跨主题 + 1 个无关负例）做确定性关键词/索引走查，description 触发词与 [SKILL.md](./SKILL.md) 主题索引表均能把问题导到正确参考文件（该走查为脚本化关键词追踪，不等同真实 LLM 路由评测）。
- **内容准确性（原 7 条待核实）**：以 v0.4.3 git tag 浅克隆源码（commit `1ae45c6`）+ crates.io 匿名 API 逐条核对，**#1、#2、#3、#4、#6、#7 共 6 条关闭**，结论与证据（文件/行级签名）写入 [doc-sources.md](./references/doc-sources.md) 新增的 **2.5 节**；**#5（真实 Linux 桌面环境集成）保留**，在第 3 节重新编号为 1。
- **实质纠错（会导致编译失败的写法）**：
  - 虚拟列表不存在 `ui.list(|list| …)` 闭包构造与 `list.key(..)` 方法；正确为 `ui.list(count)` + `List::row_key::<K: Hash>(impl Fn(usize) -> K)`，滚动位置用 `Ui::top_row(&Response)` / `set_top_row(&Response, …)`；普通子树稳定键才是 `Ui::key(key, |ui| …)`，描述列表闭包内为 `DescriptionListUi::key`。已同步 [core-concepts.md](./references/core-concepts.md)、[data-collections.md](./references/data-collections.md)、[widgets-forms.md](./references/widgets-forms.md)、[layout.md](./references/layout.md) 与 [SKILL.md](./SKILL.md) 自检第 5 条。
  - 日历没有 `disabled_week` 单数方法，只有 `disabled_weekdays(&[u8])`；已改 [widgets-forms.md](./references/widgets-forms.md) 与 doc-sources 2.2 节。
  - 补全并回填精确签名：对话框四方法、`Table` 单选/多选/排序与 `TableResponse`、`Tree`/`TreeItem`、拖放三方法、`FileDialog` 构造链与 `FileDialogOutcome` 三变体、`Waker`/`run_in_background`/`App::close_requested`/`AppControl::open_window`、`actions!`/`Keymap`、`Canvas`/`Painter` 17 方法与 `custom_area`/`App::paint`、`tools/cpui-bench` 与 `CPUI_TRACE` 判定语义。
  - 更正资料抓取遗漏：v0.4.3 tag 示例实为 **10 个**（含 `i18n.rs`，`required-features = ["i18n"]`，资源在 `examples/locales/`）；6 个 crate（cpui、cpui-render、cpui-icons、cpui-test、cpui-desktop、cpui-notify）均独立发布 0.4.3。
- **未完成的验证**：本环境无 `rustc`/`cargo`（无 `~/.cargo`、`~/.rustup`），未做 cargo 最小示例编译；v0.4.3 需 Rust ≥ 1.89（edition 2024）及 Linux 系统库（xkbcommon/wayland/fontconfig 等 `-sys` 依赖），已在 doc-sources 2.5 节末与第 3 节注明，留待有工具链与桌面环境时补做。
- 每轮改动后运行 `python3 scripts/check_skill_docs.py --skill cpui`：frontmatter、代码围栏、表格列数、相对链接、待核实双向一致全部 PASS（待核实 1 条、含标记文件 1 个；具体链接条数以校验器当次输出为准）。

### 第三轮：docs.rs rustdoc 复核（同日，1.0.0 未发布，并入本版本）

- 网络复测：直连 `docs.rs:443` 超时（DNS 正常解析到 Fastly，属出口 TCP 限制，非 DNS/证书问题）；经沙箱代理 `HTTPS_PROXY=http://127.0.0.1:18080` 可访问（首页 HTTP 200，大页面偶发 TLS EOF/读超时，重试可成功），抓取了 `cpui` 0.4.3 全部相关类型页（Ui/List/KeyedList/Calendar/Element/Table/Tree/FileDialog/Waker/App/Painter/Canvas/Keymap 等 20+ 页）及 docs.rs 托管源码视图。
- 逐条核对结果：第二轮两处关键纠错在 rustdoc 上成立——[`Ui::list(count)`](https://docs.rs/cpui/0.4.3/cpui/struct.Ui.html#method.list) + [`List::row_key(self, impl Fn(usize)->K)`](https://docs.rs/cpui/0.4.3/cpui/struct.List.html#method.row_key) 与 [`Element::disabled_weekdays(&[u8])`](https://docs.rs/cpui/0.4.3/cpui/struct.Element.html#method.disabled_weekdays)（归属 `Element` 的 Calendar/DatePicker/CalendarRange/DateRangePicker 四个特化 impl，`Calendar` 结构体 inherent 只有 `show`）；2.5 节 #3/#4/#6/#7 其余签名（对话框、表格、树、拖放、FileDialog、Waker/App/AppControl、Painter 17 方法、i18n 示例等）均与 rustdoc 一致。
- 据 rustdoc 修正两处**方法归属**偏差（正文用法原本就正确，主要是证据精确化与防止误改）：
  - 动作运行时方法 [`Ui::action/trigger/set_action_enabled/key_for`](https://docs.rs/cpui/0.4.3/cpui/struct.Ui.html#method.action) 不在 `Keymap` 上；[`Keymap`](https://docs.rs/cpui/0.4.3/cpui/struct.Keymap.html) 只负责绑定（`new/bind/keys/with_overrides/to_text`），`Context` 提供 `keymap()/set_keymap()`。[overlays-actions.md](./references/overlays-actions.md) 现有 `ui.trigger/set_action_enabled/key_for` 写法无需改。
  - [`Canvas`](https://docs.rs/cpui/0.4.3/cpui/struct.Canvas.html) 方法链只有 `focusable/keys/ime/aria_*/rounded/pointer_events_none/track_pointer/paint`；`.opaque()/.revision(u64)` 属于 [`Element<CustomArea>` 特化 impl](https://docs.rs/cpui/0.4.3/cpui/struct.Element.html#method.opaque)（发布源码 `ui/canvas.rs` L140-169）。ARIA 五方法另有泛型 `impl<W: Widget> Element<'_, '_, W>` 来源，因此 custom_area 链仍可使用。已同步 [custom-ui.md](./references/custom-ui.md) 顶部签名块与 4.3 节、[core-concepts.md](./references/core-concepts.md) 第 7 节、[data-collections.md](./references/data-collections.md) 身份表的 rustdoc 锚点链接。
- [doc-sources.md](./references/doc-sources.md) 2.5 节 #3/#4/#6/#7 的证据从"本地克隆 tag 源码"升级/补充为可点击的 rustdoc 与 docs.rs 源码视图永久链接；#1（CI/打包脚本）与 #7（`tools/cpui-bench`）因 rustdoc 不收录这些非发布物，仍以 GitHub `blob/v0.4.3` tag 链接为准；#5 仍是唯一待核实项（真实 Linux 桌面实测），本轮无桌面环境，结论不变。

### 待核实

- 首版登记 7 条（`#1`–`#7`），集中在：Web/WASM 支持表述、可选 crate 的独立发布与版本同步、方法级 rustdoc 签名、i18n 示例路径、Linux 桌面环境差异、自绘 API 全量清单、`cpui-bench` 工具位置。2026-12-25 两层验证后仅原 `#5`（真实 Linux 桌面 GNOME/KDE/Wayland/X11 与缺失门户/通知守护进程的实测）保留，doc-sources 第 3 节重新编号为 1；其余 6 条结论见 [doc-sources.md](./references/doc-sources.md) 2.5 节。

---
