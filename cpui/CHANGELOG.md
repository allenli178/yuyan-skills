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

- 顶层 [SKILL.md](./SKILL.md)：CPUI 定位（纯 CPU 渲染的原生 Rust 立即模式 GUI 框架）、适用边界、版本/平台基线、10 个子技能的意图路由表、跨子技能通用约定、组合场景与自检清单。
- `references/` 共享参考 3 篇：
  - [core-concepts.md](./references/core-concepts.md)：帧模型、`App`/`Ui`/`Response`、状态所有权、组件身份、链式 API 与接口设计原则。
  - [ecosystem-and-versioning.md](./references/ecosystem-and-versioning.md)：crate 生态、feature、平台矩阵、资料地图与 0.x 版本策略。
  - [doc-sources.md](./references/doc-sources.md)：官方资料入口、已核对条目与 7 条待核实清单。
- `skills/` 下 10 个原子子技能，每个含 `SKILL.md` 与 1 篇深度参考：
  - `app-fundamentals`：应用骨架、帧更新三规则、重绘调度、后台任务与 `Waker`。
  - `widgets-forms`：组件声明、`Response` 方法、40+ 组件分类速查、表单校验与富文本。
  - `layout`：容器、尺寸/间距/对齐、溢出、滚动与定位速查。
  - `theme-i18n`：主题令牌、外观/字体/动效、Fluent 国际化与 RTL 现状。
  - `data-collections`：key 身份、虚拟列表、表格/树、筛选、重排与拖放。
  - `overlays-actions`：弹出层/对话框/菜单/Toast/Tooltip、`actions!` 与键位映射。
  - `windows-desktop`：窗口控制、多窗口、后台运行、文件对话框/剪贴板、`cpui-desktop`/`cpui-notify`。
  - `custom-ui`：函数组件/`Widget` trait、`canvas`/Painter、`custom_area`、动画与自绘无障碍。
  - `testing`：`cpui-test` 测试台、模拟输入、断言、快照与 `Offscreen` 离屏渲染。
  - `delivery`：cargo-packager 打包、签名公证、iOS/Android 工程、性能预算与升级清单。
- 仓库根 [README.md](../README.md) 目录结构章节新增「### 4. cpui」小节，并把整仓安装注释中的技能清单补上 cpui。
- 新增本文件 `cpui/CHANGELOG.md`。

### 待核实

- 首版登记 7 条（`#1`–`#7`），集中在：Web/WASM 支持表述、可选 crate 的独立发布与版本同步、方法级 rustdoc 签名、i18n 示例路径、Linux 桌面环境差异、自绘 API 全量清单、`cpui-bench` 工具位置；详见 [doc-sources.md](./references/doc-sources.md) 第 3 节。

---
