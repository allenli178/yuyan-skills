# 布局、尺寸与滚动（CPUI 0.4.3）

> 所属技能：[cpui](../SKILL.md)（单一技能结构；本文为主题参考文档）。本主题参考解决"组件在空间上如何摆放"。组件本身的取值与事件见 [widgets-forms](./widgets-forms.md)；虚拟列表/表格的数据侧见 [data-collections](./data-collections.md)；弹层定位见 [overlays-actions](./overlays-actions.md)。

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
- 行多的列表用 `ui.list(len).row_height(h).show(...)` 虚拟化；高度不一用 `.estimated_row_height(h)`；视口上方会增删行时用 `row_key` 保持位置（详见 [data-collections](./data-collections.md)）。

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

**侧栏 + 内容**：外层 `row().fill().items_stretch()`；侧栏固定宽 `column().w(200)..`；内容 `scroll().fill()..`。完整代码见 [layout.md](#deep-reference) 第 6 节。

**可拖拽分栏**：`ui.resizable(&mut first_width).min(140).max(360).first(|ui| …).second(|ui| …)`；`.vertical()` 上下排列（此时 size 是高度），`.size_second()` 让尺寸绑定第二个面板，`.min_rest(..)` 限制另一面板最小空间；可嵌套组成多面板。

**浮动面板**：`ui.floating_panel(&mut (x, y)).title(..).closable().resizable(&mut (w, h))`，位置尺寸由应用保存（可持久化到设置）；`closed()` 在关闭按钮按下的帧为真；标题栏可获焦，方向键移动、Shift+方向键调整大小；多面板置顶用 `ui.key` 包裹并把 `pressed()` 的面板移到列表末尾。

## 10. 常见问题（官方排障表）

| 现象 | 原因与解决 |
|---|---|
| `w_fill()` 没有变宽 | 父容器适应内容、没有剩余空间；沿祖先链给父容器设置 `w_fill()`/固定宽度直到窗口 |
| 滚动/`overflow_hidden` 容器不占空间 | 滚动方向尺寸不由内容决定；纵向给 `h_fill()`/`h()`/`max_h()`，横向给 `w_fill()`/`w()`/`max_w()` |
| 焦点跳到相邻列表项 | 增删/重排的列表项没有稳定键；普通容器/描述列表用 `ui.key`（描述列表闭包内为 `list.key`）包裹每项，虚拟列表用 `.row_key(..)` |
| 文字不折行 | 容器无宽度限制，或位于表格行/定高 list 行（默认截短）；给宽度，或给 list 设置 `estimated_row_height` |
| 行内子组件未撑满行高 | 行默认交叉轴居中；在行上 `.items_stretch()` |
| 按钮和输入框同行时按钮被挤 | 输入框默认 `w_fill()` 吃掉剩余空间；给输入框容器限定宽度或用 `row` + 固定宽 |
| 自绘缩放后命中位置偏移 | 用 `ui.subtree_scale()` 换算窗口坐标到局部坐标；弹出层不随 `.scale` 缩放 |

## 11. 参考

- 深度速查（含完整代码模板）：[layout.md](#deep-reference)
- 官方布局指南：<https://cpui.io/zh-cn/guides/layout/>
- 主题令牌（颜色/圆角/间距取值）：[theme-i18n](./theme-i18n.md)
- 列表演示：上游 `examples/list.rs`；整体页面：`examples/gallery.rs`

---

<a id="deep-reference"></a>
## 附录：布局代码模板与速查

### 1. 容器选型表

| 需求 | 容器 | 主轴 / 默认交叉对齐 |
|---|---|---|
| 窗口内纵向堆叠 | `ui.column()`（窗口本身即列） | 从上到下 / 靠左 |
| 横向工具条 | `ui.row()` | 从左到右 / 居中 |
| 标签、按钮自动换行 | `ui.flow()` | 横向换行 / 居中 |
| 自适应卡片网格 | `ui.grid(最小列宽)` | 等宽列，列数随宽度 |
| 固定列数表单 | `ui.grid_cols(n)` | n 列等宽，可 `col_span` |
| 可滚动内容 | `ui.scroll()`（`.flex_row()` 横向，`.both_axes()` 双向） | 纵向 / 靠左 |
| 带主题外观的卡片 | `ui.card()` | 纵向，内置 padding/gap/底色/边框/阴影 |
| 复用 `Style` | `ui.container(style)` | 由样式决定 |
| 角标/叠层 | `ui.stack()` | 子项叠放，取最大尺寸 |
| 浮于内容之上且不占空间 | `ui.overlay(Place::…)` / `ui.overlay_for(&resp, place)` | 通常优先用语义组件（popover/dialog/tooltip） |
| 虚拟化长列表 | `ui.list(len).row_height(h).show(..)` | 见 [data-collections](./data-collections.md) |

未调用 `.children(..)` 的容器仍参与布局（可做纯色条）。

### 2. 尺寸链排查模板

"子组件 `w_fill()` 不生效"时，沿祖先链逐层确认：

```rust
ui.column().w_fill().h_fill().children(|ui| {        // 窗口级：占满
    ui.row().w_fill().gap(12).children(|ui| {        // 行：有宽度
        ui.column().w(200).children(|ui| { /* 固定侧栏 */ });
        ui.column().w_fill().children(|ui| {          // 此 w_fill 才有剩余空间
            ui.scroll().w_fill().h_fill().children(|ui| {
                ui.text_input(&mut self.query);       // 控件自身默认 w_fill
            });
        });
    });
});
```

规则：

- 适应内容的父容器没有"剩余空间"，`w_fill()`/`Grow` 无效。
- 滚动容器与 `overflow_hidden` 容器在滚动方向上不被子内容撑开，必须显式给 `h_fill()/h()/max_h()`（纵向）或宽度（横向）。
- `min_*` 与 `max_*` 冲突时下限优先。

### 3. 对齐模板

```rust
// 对话框底部按钮：靠右
ui.row().w_fill().gap(8).justify_end().children(|ui| {
    ui.button("取消");
    ui.button("确定").primary();
});

// 空状态：整区居中
ui.column().fill().center().gap(8).children(|ui| {
    ui.heading("这里还没有内容");
    ui.text("点「新建」开始。").muted();
});

// 基线对齐：大数字 + 小标签
ui.row().items_baseline().gap(8).children(|ui| {
    ui.title(files);
    ui.text("个文件").muted();
});

// 单个子组件交叉对齐
ui.button("保存").self_end();
```

### 4. 叠放、绝对定位与角标

```rust
// 头像 + 右上角计数
ui.stack().children(|ui| {
    ui.row().size(40, 40).rounded(20).bg_muted().children(|_| {});
    ui.badge(unread).self_start().justify_self_end();
});

// 卡片：伸出角标 + 底部贴线
ui.column().w(240).p(16).rounded(8).bg_muted().children(|ui| {
    ui.text("收件箱");
    ui.badge(unread).absolute().top(-6).right(-6);
    let border = ui.theme().border;
    ui.row().absolute().inset_x(0).bottom(0).h(2).bg(border).children(|_| {});
});
```

变换子树（节点画布）：

```rust
ui.stack().fill().overflow_hidden().scale(zoom).translate(pan.0, pan.1).children(|ui| {
    ui.card().absolute().left(40).top(40).w(200).children(|ui| {
        ui.heading("振荡器");
        ui.slider(gain, 0.0..=1.0);
    });
});
// 自定义命中换算：local = (window_pos - offset) / ui.subtree_scale()
```

### 5. 文字模板

```rust
ui.text(long_text).truncate();                 // 单行省略
ui.text(long_text).line_clamp(3);              // 三行省略
ui.text("12:03").tabular_nums(true);           // 等宽数字，计时不抖
ui.text("标题").text_align(Align::Center);
ui.heading("PROJECT STATUS").letter_spacing(1);
ui.text("段落").line_height(24);

// 容器级文字样式
ui.row().w_fill().px(16).py(8).gap(16).text_sm().muted().children(|ui| {
    ui.text(format_args!("扫描用时 {seconds:.1} 秒"));
    ui.spacer();
    ui.text("回车打开");
});
```

### 6. 典型页面：侧栏 + 内容（官方结构）

```rust
fn page(ui: &mut Ui<'_>, section: &mut usize) {
    ui.row().fill().items_stretch().children(|ui| {
        // 固定宽侧栏
        ui.column().w(200).p(12).gap(4).bg_muted().children(|ui| {
            for (i, name) in ["通用", "外观", "关于"].into_iter().enumerate() {
                let button = ui.button(name).w_fill().when(*section != i, |b| b.ghost());
                if button.clicked() {
                    *section = i;
                }
            }
        });
        // 剩余空间 + 滚动内容
        ui.scroll().fill().p(24).gap(12).children(|ui| {
            ui.title("设置");
            ui.text("所选分区的内容放在这里。");
        });
    });
}
```

### 7. 可拖拽分栏 `resizable`

```rust
ui.resizable(sidebar)          // &mut f32：第一个面板宽度
    .min(140)
    .max(360)
    .first(|ui| { /* 左面板 */ })
    .second(|ui| { /* 右面板 */ });
```

- `.vertical()`：上下分栏，`size` 变为高度。
- `.size_second()`：尺寸绑定第二个面板（右侧检查器/底部终端）。
- `.min_rest(485)`：另一面板至少保留的空间；嵌套分栏可组成 IDE 布局。
- 分栏占满分配空间，放在有尺寸的容器或窗口最外层。

### 8. 浮动面板 `floating_panel`

```rust
fn layers(ui: &mut Ui<'_>, open: &mut bool, at: &mut (f32, f32), size: &mut (f32, f32)) {
    if !*open { return; }
    let panel = ui.floating_panel(at).title("图层").closable().resizable(size);
    let (_, response) = panel.children_with_response(|ui| {
        ui.checkbox(&mut true, "背景");
        ui.checkbox(&mut false, "参考线");
    });
    *open = !response.closed();
}
```

位置与尺寸由应用保存（可写入设置文件）；与对话框不同，它不占布局空间、始终留在窗口内、不阻塞其他内容。

### 9. 滚动模式合集

```rust
// 固定高滚动区
ui.scroll().w_fill().h(240).p(12).gap(8).children(|ui| { /* 条目 */ });

// 最高 200，不足时与内容等高
ui.scroll().w_fill().max_h(200).children(|ui| { /* 建议项 */ });

// 横向轮播 + 吸附
ui.scroll().flex_row().w_fill().h(160).gap(8).snap_start().children(|ui| {
    for photo in photos {
        ui.column().size(240, 160).bg_muted().rounded_lg().children(|ui| {
            ui.text(photo);
        });
    }
});

// 日志跟随末尾
let log = ui.list(lines.len()).h(320).stick_to_end().show(|ui, row| {
    ui.text(&lines[row]);
});
if !ui.is_scrolled_to_end(&log) && ui.button("最新").clicked() {
    ui.scroll_to_end(&log);
}
```

代码定位与恢复：

```rust
ui.scroll_into_view(&response);
ui.scroll_to_row(&list, row);
let offset = ui.scroll_offset(&area);
ui.set_scroll_offset(&area, saved_offset);
let m = ui.scroll_metrics(&area); // m.progress() 可做联动
```

### 10. 容器外观速查

| 类别 | 方法 |
|---|---|
| 底色 | `bg(Color)`、`bg_muted()`、`bg_surface()`、`bg_gradient(..)` + `via/from_at/via_at/to_at` |
| 圆角 | `rounded(r)`、`rounded_sm/md/lg/full`、`rounded_t/r/b/l/tl/tr/br/bl` 变体 |
| 边框 | `border(w, color)`、`bordered()`、`border_dashed/dotted/solid()` |
| 阴影 | `shadow(blur, offset, color)`、`shadow_sm/md/lg`、`box_shadow(BoxShadow::new(..))` |
| 焦点/透明/裁剪 | `ring(w, color)`、`opacity(0..1)`、`overflow_hidden()` |
| 条件/交互态 | `when(cond, |c| …)`、`when_some(opt, |c,v| …)`、`hover/active/focus_within(|s| …)` |

复用样式：

```rust
fn panel(t: &Theme) -> Style {
    Style::column().w(280).h_fill().p(16).gap(12).bg(t.muted)
}
let t = ui.theme();
ui.container(panel(&t)).children(|ui| { /* … */ });
```

注意先 `let t = ui.theme();` 取主题，再开始链式调用——链式方法会持续借用 `ui`。

### 11. 自适应断点模式

```rust
ui.column().w_fill().p(12).children(|ui| {
    let wide = ui.available_width() >= 320.0;   // 容器宽度，可复用
    let style = if wide { Style::row() } else { Style::column() };
    ui.container(style.gap(12)).children(|ui| {
        ui.heading("标题");
        ui.text("副信息").muted();
    });
});
```

需要真正的窗口尺寸监听时，在 `App` 中记录 `Options`/窗口事件给出的尺寸（窗口事件 API 以 rustdoc 为准）；绝大多数响应式需求用 `available_width()` 即可。
