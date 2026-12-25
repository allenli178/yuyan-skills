---
name: cpui-layout
description: CPUI 0.4.3 布局子技能。覆盖嵌套容器模型（row/column/flow/grid/grid_cols/scroll/card/container/stack/overlay/list）、Sizing 尺寸规则（内容/固定/w_fill/Grow 权重/Percent 比例/min-max 约束）、内外边距与 gap、主轴 justify 与交叉轴 items/self 对齐、spacer、aspect_ratio、layout_priority、absolute/inset 定位、scale/translate 子树变换、文字折行截断与行高字距等宽数字、滚动尺寸规则/scroll_into_view/scroll_to_row/stick_to_end/滚动条与 snap、resizable 分栏、floating_panel、常见页面结构（侧栏+内容）与布局故障排查。当用户问 CPUI 界面如何居中/填满/分行分列/对齐/滚动/固定侧栏/分栏拖拽/文字省略时使用。
version: 1.0.0
author: YuYan
license: MIT (完整条款见仓库根 LICENSE.md)
---

# 布局、尺寸与滚动（CPUI 0.4.3）

> 所属总技能：[cpui](../../SKILL.md)。本技能解决"组件在空间上如何摆放"。组件本身的取值与事件见 [widgets-forms](../widgets-forms/SKILL.md)；虚拟列表/表格的数据侧见 [data-collections](../data-collections/SKILL.md)；弹层定位见 [overlays-actions](../overlays-actions/SKILL.md)。

## 1. 核心模型

界面由**嵌套容器**构成：容器沿一个方向排列子组件或叠放它们，可设置内边距、间距与对齐；每个子组件自行决定尺寸——适应内容、占用剩余空间或固定尺寸。所有设置都是链式方法，长度为逻辑像素（整数或浮点）。窗口本身是与内容区等大的列，因此 `App::ui` 中直接声明的组件默认从上到下排列。

```rust
ui.row().w_fill().px(16).py(8).gap(8).children(|ui| {
    ui.heading("文件");
    ui.spacer();                 // 吃掉剩余空间，把后面的组件推到右端
    ui.button("新建").primary();
    ui.button("打开");
});
```

## 2. 工作流：按顺序回答五个问题

1. **方向**：横排 `row`、竖排 `column`、自动换行 `flow`、等宽卡片网格 `grid(最小列宽)`、固定列数 `grid_cols(n)`、滚动 `scroll`、卡片 `card`、复用样式 `container(Style)`、叠放 `stack`、浮层 `overlay`。
2. **尺寸**：每个轴选一条 `Sizing` 规则（见第 3 节），需要边界再加 `min_*`/`max_*`。
3. **间距与对齐**：`p/px/py/pt..`、`m*`、`gap/gap_x/gap_y`；主轴 `justify_*`，交叉轴 `items_*`/`self_*`；需要两端分布插 `spacer()`。
4. **溢出处理**：文字折行/截断；容器 `overflow_hidden` 裁剪；超出内容用 `scroll`（必须给滚动方向尺寸）。
5. **特殊结构**：侧栏+内容、`resizable` 可拖拽分栏、`floating_panel` 可移动面板、`absolute` 角标、`scale/translate` 缩放画布。

## 3. 尺寸规则（Sizing）

| 规则 | 写法 | 含义 |
|---|---|---|
| 适应内容 | 默认 | 刚好容纳内容 |
| 固定 | `.w(240)` / `.h(32)` / `.size(240, 32)` | 固定逻辑像素 |
| 占满 | `.w_fill()` / `.h_fill()` / `.fill()` | 先容纳内容，再占用父容器剩余空间 |
| 权重 | `.w(Sizing::Grow(2.0))` | 按权重分配剩余空间；`Sizing::FILL` 权重为 1 |
| 比例 | `.w(Sizing::Percent(0.5))` | 父容器内容区的比例 |

- 任意规则都可叠加 `.min_w(..)`/`.max_w(..)`/`.min_h(..)`/`.max_h(..)`；上下限冲突时**下限优先**。占满子组件达到上限后，剩余空间分给兄弟。
- **占满/权重只能分配父容器已有的空间**：适应内容的父容器没有剩余空间，子组件的 `w_fill()` 不生效。修复方法是沿祖先链给每一层设置占满或固定尺寸，直到窗口。
- 两个 `w_fill()` 子组件平分剩余空间，但都不会窄于自身内容。
- 默认占满的控件：输入框、数字框、滑块、进度条、表格；默认适应内容的：按钮、选择框、文字（需要宽度时显式设置）。
- 容器设宽度上限后，其中文字按该宽度折行。

## 4. 间距、对齐与定位

**间距**

- 内边距：`.p(16)` 四边；`.px(16)`/`.py(8)`；`.pt/.pr/.pb/.pl`；四边不同用 `.padding(Edges { .. })`，两值用 `Edges::xy(16, 8)`。
- 外边距：`.m(8)`/`.mx`/`.my`/`.mt/.mr/.mb/.ml`，负值可拉近；子组件等距优先用 `gap`。
- 间距：`.gap(8)`（换行时也是行距）、`.gap_x(..)`、`.gap_y(..)`。

**对齐**

- 主轴（排列方向）：`justify_start/center/end/between/around/evenly`。
- 交叉轴：`items_start/center/end/stretch`（容器级）；单个子组件 `.self_start/self_center/self_end/self_stretch`；`.center()` 双向居中；行上 `.items_baseline()` 按文字基线对齐（大小字混排、标签配输入框）。
- `ui.spacer()` 占用剩余空间；`.aspect_ratio(16.0/9.0)` 保持宽高比；`.layout_priority(1.0)` 决定空间不足时谁先收缩（可折行/截短文字按优先级从低到高变窄）；`.offset(x, y)` 偏移但不影响布局（伸出角落的徽标）。

**叠放与绝对定位**

- `ui.stack()`：子组件叠放，后者覆盖前者，容器取最大子组件尺寸；子组件默认左上角对齐，可用 `justify_self_*`/`self_*` 单独对齐。
- `.absolute()` 脱离布局：其他组件按它不存在排列；`.top/right/bottom/left(..)` 设边距（负值伸出），`.inset(0)`/`.inset_x(..)`/`.inset_y(..)` 双向拉伸；滚动区内随内容滚动但不增加可滚动距离。
- `.scale(倍率)` / `.translate(x, y)` 变换整个子树（含命中、焦点、无障碍边界、文字光栅化），适合节点编辑器/图表缩放画布；指针窗口坐标需除以 `ui.subtree_scale()` 换局部坐标；滚动区与浮层本身忽略这两个方法（嵌套一层解决）。整体应用缩放用 `Options::zoom` 或 `Ui::set_zoom`。

## 5. 文字规则

- 默认按容器宽度折行，遵循 Unicode 断行（中日韩按字断开，其他在空格/连字符后断），`\n` 强制换行；无固定宽度的容器不会窄于最长词。
- 东南亚文字按词断行需启用 `word-break` feature（约 +1.1 MB），否则按字符断开。
- `.truncate()`：单行放不下以"…"截短（表格行、定高 list 行默认截短）。
- `.line_clamp(3)`：最多 3 行，末行省略；最窄仍不小于最长词；`rich_text` 同样可用。
- `.text_align(Align::Center/End)`、`.line_height(24)`、`.letter_spacing(1)`（参与测量换行）、`.tabular_nums(true)`（等宽数字，计时器不抖动）。
- 容器上 `.text_sm()`/`.muted()`/`.text_color(..)`/`.text_size(..)` 作用于内部文字与图标（除非子项另行设置）。

## 6. 换行、网格与自适应

- `ui.flow()` 放满换行，子组件保持自身宽度（标签组、按钮组）；任意容器可加 `.flex_wrap()`；`.flex_row()`/`.flex_col()` 切换方向。`ui.line_break()` 在换行布局中强制结束当前行。
- `ui.grid(最小列宽)`：列数取能容纳的最大值，窗口变窄自动减列（最少 1 列）。
- `ui.grid_cols(n)`：固定 n 列；`.col_span(k)` 跨列；`.col_weights(&[1.0,2.0,1.0])` 列权重；定高网格可用 `.row_weights(&[..])`。
- 自适应切换：`ui.available_width()` 返回**正在声明的容器**宽度（不是窗口宽度），同一段界面可随处复用；宽度变化当帧重建。

```rust
let wide = ui.available_width() >= 320.0;
let style = if wide { cpui::Style::row() } else { cpui::Style::column() };
ui.container(style.gap(12)).children(|ui| { /* ... */ });
```

## 7. 滚动（高频踩坑区）

`ui.scroll()` 默认纵向滚动，`.flex_row()` 横向，`.both_axes()` 双向。**滚动方向上的尺寸不由内容决定**，必须三选一：

- `.h_fill()` / `.w_fill()`：分得剩余空间（最常用）；
- `.h(240)` / `.w(240)`：固定尺寸；
- `.max_h(240)` / `.max_w(200)`：上限，内容不足时与内容等高，超出时滚动。

三者都不设时，滚动方向缩到只剩内边距。`.overflow_hidden()` 容器沿排列方向遵循同样规则。

**代码控制滚动**

| API | 用途 |
|---|---|
| `ui.scroll_into_view(&resp)` | 把控件滚进可见区，不改变焦点，当帧生效 |
| `ui.scroll_to_row(&list, row)` | 跳到指定行（即使未构建、距离很远）；列表 `.scroll_smooth()` 时平滑滚动 |
| `ui.scroll_offset(&area)` / `ui.set_scroll_offset(&area, v)` | 读取/设置滚动距离（恢复上次位置）；横向用 `_x` 版本 |
| `ui.scroll_metrics(&area)` | 可见长度与内容总长，`.progress()` 做联动比例滚动 |
| `ui.scroll_viewport(&area)` | 窗口逻辑坐标的裁剪矩形（含可滚过的内边距） |
| `.stick_to_end()` + `ui.is_scrolled_to_end(&area)` + `ui.scroll_to_end(&area)` | 聊天/日志跟随末尾：在底部时自动跟随，上翻时停止，可做"最新"按钮 |
| `.snap_start()/snap_center()/snap_end()` | 滚动停止后吸附到子项/行（轮播、翻页列表） |

- 滚动条：默认 `Scrollbar::Auto`（溢出时常显，指针进入变宽，停止后淡出的交互细节以指南为准）；`.scrollbar(Scrollbar::Scroll)` 仅滚动/可抓取时显示，`Scrollbar::Never` 隐藏但滚轮/触摸/键盘仍可滚；`.scrollbar_gutter()` 预留位置避免遮挡内容。
- 嵌套滚动：内层先滚，到边界停住，下一次手势才滚外层；弹层/对话框内滚动不带动底层页面。
- 行多的列表用 `ui.list(len).row_height(h).show(...)` 虚拟化；高度不一用 `.estimated_row_height(h)`；视口上方会增删行时用 `row_key` 保持位置（详见 [data-collections](../data-collections/SKILL.md)）。

## 8. 外观链式方法（容器）

- 底色：`.bg(color)`、`.bg_muted()`、`.bg_surface()`；渐变 `.bg_gradient(Gradient::linear(角度, 起, 止))` / `Gradient::radial(..)` + `.via(..)`/`.from_at(0.2)` 等停靠点。
- 圆角：`.rounded(r)`、`rounded_sm/md/lg/full`；单角/单边 `.rounded_t_md()`、`.rounded_bl(0)` 等。
- 边框：`.border(width, color)`、`.bordered()`（1px 主题边框色）、`.border_dashed()/dotted()/solid()`。
- 阴影：`.shadow(模糊, 偏移, 颜色)`、`shadow_sm/md/lg`；`.box_shadow(BoxShadow::new(..).offset(x,y).spread(s))` 替换式单层阴影。
- 其他：`.ring(width, color)` 焦点环、`.opacity(0..1)`、`.overflow_hidden()`、`.disabled(true)`、`.when(cond, |c| ..)`、`.when_some(opt, |c,v| ..)`。
- 交互态：`.hover(|s| ..)`、`.active(|s| ..)`、`.focus_within(|s| ..)` 必须写在其他样式方法之后，按主题动效时长过渡；触摸按 active 处理。
- 卡片/行整体可点：`let (_, resp) = card.children_with_response(|ui| { .. });` 然后 `resp.clicked()`；点击内部按钮归按钮，点击图标/图片/徽标等归容器。
- 复用样式：写返回 `Style` 的函数（`Style::column().w(280).p(16).bg(t.muted)`），用 `ui.container(style).children(..)` 放置；`Style` 方法与容器相同但没有读取主题的方法，因此先 `let t = ui.theme();` 取色再传入。

## 9. 常见页面结构

**侧栏 + 内容**：外层 `row().fill().items_stretch()`；侧栏固定宽 `column().w(200)..`；内容 `scroll().fill()..`。完整代码见 [layout-cheatsheet.md](./references/layout-cheatsheet.md) 第 6 节。

**可拖拽分栏**：`ui.resizable(&mut first_width).min(140).max(360).first(|ui| …).second(|ui| …)`；`.vertical()` 上下排列（此时 size 是高度），`.size_second()` 让尺寸绑定第二个面板，`.min_rest(..)` 限制另一面板最小空间；可嵌套组成多面板。

**浮动面板**：`ui.floating_panel(&mut (x, y)).title(..).closable().resizable(&mut (w, h))`，位置尺寸由应用保存（可持久化到设置）；`closed()` 在关闭按钮按下的帧为真；标题栏可获焦，方向键移动、Shift+方向键调整大小；多面板置顶用 `ui.key` 包裹并把 `pressed()` 的面板移到列表末尾。

## 10. 常见问题（官方排障表）

| 现象 | 原因与解决 |
|---|---|
| `w_fill()` 没有变宽 | 父容器适应内容、没有剩余空间；沿祖先链给父容器设置 `w_fill()`/固定宽度直到窗口 |
| 滚动/`overflow_hidden` 容器不占空间 | 滚动方向尺寸不由内容决定；纵向给 `h_fill()`/`h()`/`max_h()`，横向给 `w_fill()`/`w()`/`max_w()` |
| 焦点跳到相邻列表项 | 增删/重排的列表项没有稳定键；用 `ui.key`/`list.key` 包裹每项 |
| 文字不折行 | 容器无宽度限制，或位于表格行/定高 list 行（默认截短）；给宽度，或给 list 设置 `estimated_row_height` |
| 行内子组件未撑满行高 | 行默认交叉轴居中；在行上 `.items_stretch()` |
| 按钮和输入框同行时按钮被挤 | 输入框默认 `w_fill()` 吃掉剩余空间；给输入框容器限定宽度或用 `row` + 固定宽 |
| 自绘缩放后命中位置偏移 | 用 `ui.subtree_scale()` 换算窗口坐标到局部坐标；弹出层不随 `.scale` 缩放 |

## 11. 参考

- 深度速查（含完整代码模板）：[layout-cheatsheet.md](./references/layout-cheatsheet.md)
- 官方布局指南：<https://cpui.io/zh-cn/guides/layout/>
- 主题令牌（颜色/圆角/间距取值）：[theme-i18n](../theme-i18n/SKILL.md)
- 列表演示：上游 `examples/list.rs`；整体页面：`examples/gallery.rs`
