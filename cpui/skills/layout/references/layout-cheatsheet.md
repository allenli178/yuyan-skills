# 布局代码模板与速查

> 属于 [cpui-layout](../SKILL.md)。模板整理自官方布局指南（0.4.3，2026-12-25 核对），方法名与指南一致；未在指南出现的参数以 `cargo doc -p cpui` 为准。

## 1. 容器选型表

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
| 虚拟化长列表 | `ui.list(len).row_height(h).show(..)` | 见 [data-collections](../../data-collections/SKILL.md) |

未调用 `.children(..)` 的容器仍参与布局（可做纯色条）。

## 2. 尺寸链排查模板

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

## 3. 对齐模板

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

## 4. 叠放、绝对定位与角标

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

## 5. 文字模板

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

## 6. 典型页面：侧栏 + 内容（官方结构）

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

## 7. 可拖拽分栏 `resizable`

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

## 8. 浮动面板 `floating_panel`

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

## 9. 滚动模式合集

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

## 10. 容器外观速查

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

## 11. 自适应断点模式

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
