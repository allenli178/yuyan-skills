---
name: cpui-custom-ui
description: >-
  在 CPUI 中复用与定制 UI：函数组件、Widget trait 构建器（ui.add）、ui.local 组件本地状态、ui.canvas + Painter 自绘图表/图形、ui.custom_area + App::paint/Frame 大规模直接绘制、ui.animate 动画、手势（pinch_on/grab）、自定义键盘交互，以及通过 accesskit::Role/aria_label/aria_value/aria_range/focusable/keys 接入无障碍。当用户询问“自定义组件/封装控件/自绘/画布绘图/Painter/图表/折线图/仪表/动画/本地状态/屏幕阅读器/aria/AccessKit/键盘可达性”时使用。
version: 1.0.0
author: YuYan
license: MIT (完整条款见仓库根 LICENSE.md)
---

# 自定义组件、自绘与无障碍（custom-ui）

> 所属总技能：[cpui](../../SKILL.md)

## 1. 目标

当内置组件组合不能满足需求时，按「函数 → `Widget` 构建器 → `canvas` 自绘 → `custom_area`/`Frame` 直绘」的渐进顺序选择合适的复用/定制层级，并保证自绘内容可键盘操作、可被屏幕阅读器理解。

## 2. 适用 / 不适用

- 适用：抽取可复用 UI 片段、带链式配置的组件库类型、图表/仪表/评分等自绘控件、组件本地临时状态、过渡动画、无障碍补全。
- 不适用：常规表单与列表（优先用内置组件，见 [widgets-forms](../widgets-forms/SKILL.md)、[data-collections](../data-collections/SKILL.md)）；像素级大规模渲染管线（需先评估 `custom_area` 与渲染层能力）。

## 3. 动手前先确认

1. 能否用内置组件 + 容器组合实现？能则不要自绘——组合组件自动保留焦点、动画与无障碍信息。
2. 状态归属：应用数据走 `&mut`；组件私有临时状态走 `ui.local/local_mut`；开合/动画/焦点由框架托管。
3. 自绘控件是否需要交互？需要则必须补 `focusable()` + `keys(&[...])` + ARIA 角色/值，并处理对应按键。

## 4. 工作流

### 4.1 三层复用方式

1. **函数组件**：`fn stat(ui: &mut Ui, caption: &str, value: impl Display)`，数据由参数传入；适合无配置的静态片段。
2. **`Widget` 构建器**：结构体持有配置与 `&mut` 值，链式 setter，实现 `cpui::Widget`：

```rust
impl Widget for Chip<'_> {
    fn show(self, ui: &mut Ui<'_>) -> Response {
        ui.button(self.text).small()
            .when(!self.selected, |b| b.outline())
            .response()
    }
}
// 使用：ui.add(Chip::new("全部").selected(*selected == i))
```

`ui.add` 返回 `Element`，同样支持 `.tooltip(..)`、`.disabled(..)` 与 `.clicked()` 等结果；`Element::with` 可在 `ui.add(...)` 之后追加组件库自定义设置。
3. **自绘**：`ui.canvas(size).paint(|p| { ... })` 或 `ui.custom_area(...)`。

### 4.2 canvas + Painter

- 尺寸：`ui.canvas(Sizing::FILL, 48)`（宽填充、高 48 逻辑像素）或固定 `(w, h)`；闭包立即执行并记录绘制命令，命令与上一帧相同时不重绘。
- `Painter` 能力：`size()`、`theme()`（取 accent/border 等令牌，自动适配深浅色）、`line`、`rect`/`rounded`（统一或分角圆角）、`circle`、`icon(IconName, rect, color)`、`text`、路径 `Path`（填充/描边）、任意多个 `ColorStop` 的渐变；位图、多边形、裁剪等完整方法集以 rustdoc 为准（待核实 #6）。
- 交互：canvas 返回的 `Response` 提供 `clicked/hovered/pressed/rect`；绘制闭包内 `p.response()` 同样可取；纯展示画布（如可点击行内的状态点）加 `.pointer_events_none`，让事件穿透给下层。
- 值变更：修改 `&mut` 值后调用 `response.mark_changed()`，框架据此感知变化（如测试与增量更新）。
- 光标：悬停可交互区域时 `ui.set_cursor(CursorIcon::Pointer)`。
- 触摸/拖动：可拖动组件用 `ui.grab(&response)` 声明（避免触摸拖动被识别为滚动、手指按下立即触发）；缩放手势用 `ui.pinch_on(&response)` 取缩放倍数与中心（触屏/触控板两指捏合，或 Ctrl/⌘+滚轮；Linux 不报告触控板捏合）。
- 动画：在画布前 `ui.animate(key, target)` 取平滑值。
- 随指针变化的提示：`ui.tooltip(&response, 文字)` 可显示图表中指针位置对应数值。

### 4.3 custom_area 与 Frame 直绘

- 需要位图、多边形、裁剪，或内容规模很大时用 `ui.custom_area`；内容由 `App::paint` 通过 `Frame` 直接绘制。
- 该区域只有部分需要重绘时才调用，且一帧内可能调用多次——回调中**只做绘制**，不做状态修改。
- `custom_area` 与画布一样可接收焦点、按键和文字输入。
- 自行排版的文字（如编辑器）用 `ui.font_system()` 测量，其宽度/光标位置/度量与绘制用的 `Frame` 一致；`ui.scale_factor()` 给出逻辑像素→物理像素比例，用于按绘制尺寸准备图片。
- `Frame`/`App::paint` 生命周期、坐标 DPI 换算与完整绘制 API 待核实 #6。

### 4.4 组件本地状态 ui.local

| 状态类型 | 存放位置 |
| --- | --- |
| 组件值（文字、选中项、分数） | 应用字段，`&mut` 传入 |
| 分区展开、弹层开合 | 框架按 key 保存（`open_dialog(key)` 等） |
| 过渡进度 | 框架保存，`ui.animate` 读取 |
| 组件私有临时状态（拖动起点、详情开关、点击计数） | `ui.local("key", || default)` / `ui.local_mut("key", init, \|v\| …)`，每实例一份；组件不再显示时丢弃并执行 `Drop` |
| 焦点、光标、滚动 | 框架按组件标识保存；列表项用 `ui.key` 稳定身份 |

### 4.5 键盘与无障碍接入

- 可聚焦：`.focusable()`（成为 Tab 停靠点；按下获焦，键盘聚焦显示主题焦点环；`.rounded(r)` 设焦点环圆角）；`response.focused()` 查询。
- 按键：`.keys(&[Key::Left, Key::Right])` 声明聚焦时处理的键，用 `ui.key_pressed_on(&response, key)` 读取；持有焦点期间窗口其他位置的 `ui.key_pressed` 收不到这些键；`ui.input().shift` 取修饰键状态。
- ARIA（`cpui::accesskit::Role`，再导出 AccessKit）：
  - `.aria_role(Role::Slider/Meter/...)`：角色；给了名称/值但无角色的画布按图像描述；
  - `.aria_label("磁盘")`：名称（不绘制任何东西；名称需随国际化翻译）；
  - `.aria_value("3 of 5 stars")`：朗读值；
  - `.aria_range(value, min, max)`：仪表/滑块/进度类数值；
  - `.aria_description(...)`：补充说明（对辅助技术取代 tooltip；字段错误又取代它）；
  - 组合组件写作 `ui.add(widget).aria_role(…)`。
- 键盘可达性通则：指针能到的地方键盘也要能到；Tab/Shift+Tab 移动，Enter/Space 激活，方向键在单选/切换组与自定义滑块内移动，Esc 关弹层；对话框关闭后焦点回到打开者。
- 焦点管理：`ui.focus(&response)` 编程聚焦（表单首字段/出错字段）；`ui.focus_on_open(&response)` 对话框打开时指定初始焦点（每次打开仅一次，不抢回）；`.tab_stop(false)` 移出 Tab 序（谨慎，需有替代到达路径）；`.focusable_when_disabled(true)` 让禁用按钮仍可被找到并用 tooltip/description 解释原因。
- 调试：`ui.inspect_focus(true)` 在聚焦组件上绘制 id/角色/边界；`ui.focus_history()` 输出焦点变化来源（仅开发用）。
- 验证：`cpui-test` 按 Role+名称查找组件（与读屏朗读内容一致），严格查询会暴露重名；最后必须用真实读屏（macOS VoiceOver ⌘F5、Windows Narrator/NVDA、Linux Orca）走查朗读顺序。

## 5. 常见问题

- **自绘画布对读屏「不存在」**：画布默认无角色无名称；至少补 `aria_role` + `aria_label`，可交互再补 `focusable/keys/aria_range`。
- **自定义滑块键盘无效**：必须 `.keys(&[Key::Left, Key::Right])` 并在 `key_pressed_on` 中改值、`mark_changed`。
- **两个组件实例串状态**：私有状态用 `ui.local` 且 key 在该组件身份下唯一；列表中还要保证外层 `ui.key(id)` 稳定。
- **canvas 里做重活/改状态**：绘制闭包可能一帧多次且用于记录命令；重计算放到 `ui` 主流程，`custom_area` 的 paint 回调只绘制。
- **图标按钮调试构建报警告**：纯图标按钮仍要保留文字并加 `.tooltip(..)`，供看图标用户与辅助技术使用。
- **装饰图片**：纯装饰图不需要 `alt`；有含义的图像必须给 `alt` 文案。

## 6. 参考

- 完整代码模式（Widget/Rating/Stars/local 计数）：[references/custom-drawing-a11y.md](references/custom-drawing-a11y.md)
- 官方指南：[自定义组件](https://cpui.io/zh-cn/guides/widgets/)、[无障碍](https://cpui.io/zh-cn/guides/accessibility/)、[主指南 §9 自定义绘制](https://cpui.io/zh-cn/guides/guide/#_9-自定义绘制)
