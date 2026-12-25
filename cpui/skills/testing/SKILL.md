---
name: cpui-testing
description: >-
  使用 cpui-test 为 CPUI 应用写无头 UI 测试：Harness 测试台、Setup 配置（尺寸/缩放/主题/字体/动效）、按 Role 与名称查询组件（get/find/only/all/focused 与 Element 的 value/toggled/disabled/expanded）、模拟指针（click/double_click/secondary_click/hover/drag/scroll）、键盘输入（key/shortcut/type_text/compose/hold_shift/hold_command）、虚拟时钟 advance/settle、assert_snapshot 跨平台参考图（CPUI_UPDATE_SNAPSHOTS），以及直接驱动 Context + Offscreen 的低层测试。当用户询问“单元测试/集成测试/UI 测试/模拟点击/快照测试/screenshot/CI 无头测试/如何测试 cpui 界面”时使用。
version: 1.0.0
author: YuYan
license: MIT (完整条款见仓库根 LICENSE.md)
---

# 测试（cpui-test）

> 所属总技能：[cpui](../../SKILL.md)

## 1. 目标

不打开窗口、不依赖显示器，在 `tests/` 或 `#[cfg(test)]` 中像辅助技术与真实用户一样驱动界面并断言：按角色/名称查询、模拟指针键盘、控制时间流逝、像素级快照对比；同一套测试在开发机与 CI 运行。

## 2. 适用 / 不适用

- 适用：组件交互与状态断言、键盘/焦点/选择逻辑、Tooltip/动画时序、渲染回归（快照）、无窗口 CI。
- 不适用：真实 OS 集成（文件对话框原生 UI、系统通知、托盘、全局快捷键）——这些需在目标桌面环境手工/专项验证；性能基准（见 [delivery](../delivery/SKILL.md)）。

## 3. 动手前先确认

1. 依赖放在 `[dev-dependencies]`：`cpui-test = "0.4.3"`（独立发布状态见待核实 #2）。
2. 测试需要默认 800×600@1 浅色，还是 `Setup` 自定义尺寸/缩放/主题/字体/开启动效？
3. 断言对象是 `harness.app`（应用状态）、查询到的 `Element` 节点信息，还是快照 PNG？

## 4. 工作流

### 4.1 最小测试

```rust
use cpui_test::{Harness, Role};

let mut harness = Harness::new(Counter(0));   // 已画好第一帧
harness.click(Role::Button, "加一");
assert_eq!(harness.app.0, 1);
assert!(harness.find(Role::Label, "计数 1").is_some());
```

- `harness.app`：应用本体；`harness.ctx`：界面 `Context`，测试台未封装的操作经它完成。
- 自定义环境：`Harness::with(Setup::new().size(360, 640).scale(2.0).motion(true), app)`；运行中改尺寸用 `harness.resize(..)`。
- 确定性保证：内置字体（Inter、Geist Mono）、无系统次像素渲染、时间受控、过渡默认关闭（变化当帧生效）。

### 4.2 查询组件

| 查询 | 语义 |
| --- | --- |
| `get(role, name)` | 恰好一个，否则失败并列出当前该角色组件 |
| `find(role, name)` | 无则 `None`；多个则失败 |
| `only(role)` | 该角色唯一组件，不看名称 |
| `all(role)` | 该角色全部组件，按声明顺序 |
| `focused()` | 当前拥有键盘焦点的组件 |

- 名称必须**完整匹配**；角色/名称就是读屏所读内容——测试找不到即无障碍不可达。
- 常用角色：`Button`、`CheckBox`、`Switch`、`TextInput`、`Slider`、`Label`、`Heading`、`Row`、`Dialog`。
- `Element` 是查询时刻副本：`name()`、`rect()`、`center()`、`node.value()`、`node.toggled()`、`is_disabled()`、`is_expanded()`、`numeric_value()`；操作后重新查询。
- 模态对话框之后的界面查询不到（与辅助技术一致）。

### 4.3 模拟输入

- 语义化：`click(role, name)`（中心移动→下一帧按下→再下一帧松开，共两帧；遮挡与禁用规则与真实用户一致；中心在窗口外需先滚动可见）；另有 `double_click`、`secondary_click`、`hover`。
- 坐标化：`click_at`/`secondary_click_at`/`middle_click_at`、`drag_at(from, to)`、`press_at`/`move_to`/`release_at`、`press`/`release`、`scroll_at(at, dx, dy)`、`leave`；坐标取 `Element::center()/rect()`。
- 键盘：`key(Key::Backspace)`、`shortcut(Shortcut::command('a'))`（`command` 在 macOS=⌘、其他=Ctrl，跨平台通用）、`type_text("…")`（发给焦点组件）、`compose(..)`（IME 组合中的未提交文字）、`hold_shift(true/false)`、`hold_command(true/false)`。
- 未封装输入（触摸手指、拖入文件、同帧多键）：写入 `harness.ctx.input` 后调 `harness.frame()`。
- 返回值是最后一帧 `FrameOutput`：如 `output.clipboard` 即复制内容（测试内无真实剪贴板）；粘贴前把文字放入 `harness.ctx.input.text`。
- 直接改了 `harness.app` 后要 `harness.frame()` 补画一帧；`harness.output()` 取最近帧的窗口请求。

### 4.4 虚拟时钟

- 时钟从 Harness 创建起冻结，仅测试推动：
  - `harness.advance(Duration)`：推进指定时长并画出期间应画的帧（动画刷新帧、定时器到期帧）；
  - `harness.settle()`：推进到界面不再请求帧（过渡结束/滚动停止）；若 10 秒后仍持续请求（如无限 Spinner）会失败，此时改用 `advance`。
- 典型时序：hover 后 Tooltip 不立即出现，`advance(Duration::from_secs(1))` 后才可查。
- 连续两次 click 且中间无时间流逝 = 双击；要模拟两次单击需在中间 `advance`。
- 测试运动过程需 `Setup::new().motion(true)`，之后用 `advance/settle` 推进。

### 4.5 快照参考图

```rust
harness.assert_snapshot("settings");
harness.click(Role::Switch, "Wi-Fi");
harness.assert_snapshot("settings-wifi-on");
```

- 参考图按平台分目录：`tests/snapshots/macos|windows|linux/<name>.png`，逐像素比较；同平台跨机器/处理器结果一致（字体内置、时钟受控）。
- 首次录制或有意改 UI 后：`CPUI_UPDATE_SNAPSHOTS=1 cargo test`，录制后**先肉眼审查再提交**。
- 失败产物：`<name>.new.png`（实际）与 `<name>.diff.png`（红色标差异），通过后自动删除；加入 `.gitignore`：`*.new.png`、`*.diff.png`。
- 中文字符不在内置字体覆盖范围（内置覆盖拉丁/希腊/西里尔），缺字回退机器字体会破坏跨机一致性；用 `Setup::fonts` 从 `cpui_test::fonts()` 出发注入应用自带字体。

### 4.6 不用 Harness：Context + Offscreen

Harness 本身由 `cpui` 公开类型组成：`Context`（界面状态）+ `Offscreen`（绘制目标，如透明目标）。需要测试台未提供的能力时直接驱动：

```rust
let mut target = Offscreen::new(200.0, 100.0, 1.0)?;
let mut ctx = Context::new(Theme::light());
ctx.frame(&mut target, &mut app);
ctx.input.pointer = Some((x, y));
ctx.input.pressed = true;
ctx.frame(&mut target, &mut app);
```

- 应答文件对话框：把选中路径放进 `harness.ctx.input.file_dialog`。
- 测试多窗口中的非主窗口：`harness.ctx.set_windows(window, &[Window::MAIN, window])` 声明当前构建的是哪个窗口，再 `frame()`；其他窗口不会自动运行。
- 仅界面时间受测试台控制；应用直接读系统时钟仍取真实时间。

## 5. 常见问题

- **点击无效**：先查是否被上层组件遮挡、组件是否禁用、中心是否在窗口外（需滚动）；用 `get` 的失败列表与 `inspect_focus` 思路排查。
- **快照在 CI 上全图差异**：确认平台目录匹配、中文字体已通过 `Setup::fonts` 注入、不要在快照测试里读系统时间/随机数。
- **settle 超时失败**：存在持续动画/Spinner，改用定量 `advance` 并断言目标状态。
- **查不到对话框后的组件**：模态打开时其后内容不构建/不可见，先关闭对话框。
- **测试通过但读屏体验差**：测试只验证名称与结构，朗读顺序与语义需真实读屏走查（VoiceOver/Narrator/Orca）。

## 6. 参考

- API 细节与完整示例：[references/testing-guide.md](references/testing-guide.md)
- 官方指南：<https://cpui.io/zh-cn/guides/testing/>
