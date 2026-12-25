# cpui-test 测试参考

整理自 CPUI 0.4.3 官方指南「测试」页（2026-12 抓取）。依赖：`cpui-test = "0.4.3"`（dev-dependencies；独立发布状态见 [doc-sources.md](../../../references/doc-sources.md) 待核实 #2）。

## 1. 测试台构成

| 部分 | 能力 |
|---|---|
| 查找组件 | `get`（唯一否则失败）、`find`、`only`、`all`、`focused` |
| 指针 | 按名称 `click`/`double_click`/`secondary_click`/`hover`；按坐标按下、拖动、滚动 |
| 键盘 | `key`、`shortcut`、`type_text`、`compose`，与窗口真实输入一致 |
| 时间 | 独立时钟：`advance` 推进、`settle` 走到稳定 |
| 参考图 | `assert_snapshot` 与 PNG 逐像素对比 |

- 测试位置：`tests/` 集成测试或 `#[cfg(test)]` 单元模块。
- 默认环境：800×600 逻辑像素、scale=1、浅色主题，创建后第一帧已绘制。
- 自定义：`Harness::with(Setup::new().size(360, 640).scale(2.0).motion(true).fonts(..), app)`；`harness.resize(w, h)` 模拟拖窗口。
- `harness.app` 是应用本身；`harness.ctx` 是 `Context`；`harness.output()` 是最近一帧的 `FrameOutput`（含首帧）。
- 确定性：内置字体、无次像素渲染、时间受控、过渡默认关闭。

## 2. 查询与 Element

### 2.1 角色名称对照

| 组件 | Role | Name |
|---|---|---|
| `ui.button` | `Button` | 文字 |
| `ui.checkbox` / `ui.switch` | `CheckBox` / `Switch` | 文字 |
| `ui.text_input` | `TextInput` | `field` 标签或 `aria_label` |
| `ui.slider` | `Slider` | `aria_label` |
| `ui.text` | `Label` | 文字内容 |
| `ui.heading` | `Heading` | 文字内容 |

### 2.2 查询严格性

- `get(role, name)`：无匹配或多于一个都失败，失败信息列出当前该角色全部组件。
- `find`：无匹配返回 `None`，多个仍失败。
- `only(role)`：不看名称的唯一角色查询；`all(role)` 按声明顺序返回全部。
- 名称完整匹配；同名多个用 `all` 区分。
- 辅助技术看不到的内容查不到（如打开对话框后面的界面）。

### 2.3 Element 快照

```rust
let wifi = harness.get(Role::Switch, "无线网络");
assert_eq!(wifi.node.toggled(), Some(Toggled::True));
assert_eq!(harness.get(Role::TextInput, "名称").node.value(), Some("Ada"));
assert!(harness.find(Role::Dialog, "登录").is_none());
```

可用：`name()`、`rect()`（逻辑像素）、`center()`、`node.value()`、`node.toggled()`、`is_disabled()`、`is_expanded()`、`numeric_value()`。Element 是查找时刻副本，操作后重新查询。

## 3. 输入模拟详解

### 3.1 指针时序

- `click(role, name)`：移动到中心 → 一帧按下 → 下一帧松开；遮挡物接收事件、禁用组件不响应；中心在窗口外无法点击（先滚动）。
- `double_click` / `secondary_click` / `hover` 同规则查找。

| 坐标方法 | 行为 |
|---|---|
| `click_at` / `secondary_click_at` / `middle_click_at` | 对应按键点击 |
| `drag_at(from, to)` | 按下→移动→松开 |
| `press_at` / `move_to` / `release_at` | 拖动分步，可中途断言 |
| `press` / `release` | 在当前指针位置按下/松开 |
| `scroll_at(at, dx, dy)` | 定点滚轮 |
| `leave` | 指针离开窗口 |

### 3.2 键盘与剪贴板

```rust
harness.click(Role::TextInput, "名称");
harness.type_text("Adaa");
harness.key(Key::Backspace);
assert_eq!(harness.app.0, "Ada");

harness.shortcut(Shortcut::command('a'));
let output = harness.shortcut(Shortcut::command('x'));
assert_eq!(output.clipboard.as_deref(), Some("Ada")); // 测试内无真实剪贴板
```

- `Shortcut::command`：macOS=Command，其他平台=Control，同一测试跨平台。
- `hold_shift(true)` / `hold_command(true)` 保持修饰，之后的点击与按键都带修饰，直到显式松开。
- `compose` 模拟 IME 候选组合中的文字，`type_text` 提交。
- 粘贴：先把文本放进 `harness.ctx.input.text`，再发粘贴快捷键。
- 未覆盖输入（触摸、OS 文件拖入、同帧多键）：直接写 `harness.ctx.input` 后 `harness.frame()`。
- 每个输入动作占一帧（点击两帧）；每帧内部会反复重建直到稳定，方法返回时结果已生效。
- 直接修改 `harness.app` 后需手动 `harness.frame()`。

### 3.3 Shift 区间选择示例（表格）

```rust
let rows = harness.all(Role::Row);
harness.click_at(rows[0].center());
harness.hold_shift(true);
harness.click_at(rows[2].center());
harness.hold_shift(false);
assert_eq!(harness.app.0, BTreeSet::from([0, 1, 2]));
```

## 4. 时间与动画

| 方法 | 时间行为 |
|---|---|
| `advance(duration)` | 推进指定时长，期间绘制窗口会画的帧（变化中的刷新帧、等待到期帧） |
| `settle()` | 推进到界面不再请求帧（过渡结束、滚动停止）；10 秒仍有新帧则失败 |

- 时钟创建时起步并冻结；连续两次点击无时间间隔即双击；需要两次单击就在中间 `advance`。
- 默认过渡关闭，变化当帧可见；`Setup::new().motion(true)` 保留动画，此后必须 `advance/settle` 才能看到终态。
- 持续转动的加载指示器会让 `settle` 超时——此类场景改用 `advance` 做定量断言。

Tooltip 时序示例：

```rust
harness.hover(Role::Button, "保存");
assert!(harness.find(Role::Label, "写入文件").is_none());
harness.advance(Duration::from_secs(1));
assert!(harness.find(Role::Label, "写入文件").is_some());
```

## 5. 快照测试

### 5.1 目录与录制

```rust
let mut harness = Harness::with(Setup::new().size(240, 80), Settings(false));
harness.assert_snapshot("settings");
harness.click(Role::Switch, "Wi-Fi");
harness.assert_snapshot("settings-wifi-on");
```

参考图路径（按运行平台自动选择）：

```text
tests/snapshots/macos/settings.png
tests/snapshots/windows/settings.png
tests/snapshots/linux/settings.png
```

- 逐像素一致；平台间文字绘制（字号、字形像素对齐）不同，因此**每平台一套基线**。
- 同平台跨机器/处理器确定性一致（测试台提供字体、受控时钟、无系统次像素渲染）。
- 录制/更新：`CPUI_UPDATE_SNAPSHOTS=1 cargo test`；录制图必须人工审查后随测试提交。
- 失败产物：`<name>.new.png`（实际帧）、`<name>.diff.png`（红色差异）；通过后自动删除；勿提交（`.gitignore` 加 `*.new.png`、`*.diff.png`）。

### 5.2 字体注意

内置 Inter 与 Geist Mono 仅覆盖拉丁、希腊、西里尔；缺字回退机器字体导致跨机差异（中文即如此）。需要其他文字时，从 `cpui_test::fonts()` 开始构造字体集，用 `Setup::fonts(..)` 注入应用自带字体。

## 6. 低层驱动：Context + Offscreen

`Harness` = `Context`（界面状态）+ `Offscreen`（绘制宿主）。需要透明目标等测试台未提供能力时直接驱动：

```rust
let mut target = Offscreen::new(200.0, 100.0, 1.0)?; // 宽、高、scale
let mut ctx = Context::new(Theme::light());
let mut app = Review { stars: 0 };

ctx.frame(&mut target, &mut app);
ctx.input.pointer = Some((2.0 * (DOT + GAP) + DOT / 2.0, DOT / 2.0));
ctx.input.pressed = true;
ctx.frame(&mut target, &mut app);
ctx.input.released = true;
ctx.frame(&mut target, &mut app);
assert_eq!(app.stars, 3);
```

特殊应答：

- 文件对话框：把选中路径写入 `harness.ctx.input.file_dialog`。
- 多窗口：其他窗口不会在测试中自动运行；用 `harness.ctx.set_windows(window, &[Window::MAIN, window])` 指定当前窗口后 `frame()`。
- 只有界面时间受测试台控制；应用自行读取的系统时钟为真实时间。

## 7. 测试编写检查清单

1. 依赖是否在 `[dev-dependencies]` 且版本与 `cpui` 对齐（#2）。
2. 查询是否使用完整名称；图标按钮是否有可访问名称（否则测试与读屏都找不到）。
3. 点击后断言前是否需要 `advance/settle`（Tooltip、Toast、动画、滚动）。
4. 快照是否按平台录制、中文字体是否注入、临时图片是否忽略。
5. 涉及真实 OS 集成的部分（通知/托盘/全局快捷键/原生对话框）另行手工验证，不依赖 cpui-test。
6. 最后用真实屏幕阅读器走查朗读顺序与焦点环。

## 8. 参考

- 官方测试指南：<https://cpui.io/zh-cn/guides/testing/>
- 无障碍验证：[custom-drawing-a11y.md](../../custom-ui/references/custom-drawing-a11y.md)
- 上游示例与测试：克隆 <https://github.com/DEEIX-AI/cpui> 后查看 `crates/cpui-test/` 与各 crate 的 `tests/`
