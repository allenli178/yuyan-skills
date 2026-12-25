---
name: cpui-widgets-forms
description: CPUI 0.4.3 组件声明与表单子技能。覆盖链式 builder 与语句放置规则、Response 交互结果（clicked/double_clicked/secondary_clicked/hovered/pressed/changed/submitted/lost_focus/released/rect）、40+ 内置组件分类速查（文字/按钮/选择/输入/日期/导航/表格/反馈/菜单/容器/图片图标）、&mut 值绑定与借用冲突的局部副本写法、field/form 校验与 Ui::focus、rich_text 富文本链接标签、disabled 与无障碍名称。当用户询问某个 CPUI 组件怎么用、按钮点击/输入变化/回车/失焦如何读取、表单如何校验、富文本如何嵌链接标签时使用。
version: 1.0.0
author: YuYan
license: MIT (完整条款见仓库根 LICENSE.md)
---

# 组件、交互结果与表单（CPUI 0.4.3）

> 所属总技能：[cpui](../../SKILL.md)。本技能负责"单个组件如何声明、取值、响应交互与校验"。组件如何摆放见 [layout](../layout/SKILL.md)，表格/树/虚拟列表/拖拽见 [data-collections](../data-collections/SKILL.md)，对话框/菜单/Toast 见 [overlays-actions](../overlays-actions/SKILL.md)，自绘与自定义组件见 [custom-ui](../custom-ui/SKILL.md)。

## 1. 目标

让每个交互控件都满足同一套写法：**`ui.组件(…) → 链式配置 → 读取结果或放入界面`**，值通过 `&mut` 由应用持有，事件通过 `Response` 返回值在 `if` 中处理；表单校验按"值派生问题、提交后再展示错误"的官方模式实现。

## 2. 适用与不适用

**适用**

- 选择并使用内置组件：按钮、文本、输入框、复选/单选/开关/滑块、下拉/组合框、日期时间、标签页、步骤条、面包屑、描述列表、分页、进度/徽标/警告/骨架/空状态等。
- 读取交互：点击/双击/多击/右键/中键、悬停/按下、值变化、回车提交、失焦、松手、组件矩形。
- 表单：`field` 的 `description`/`error`/`required`、`form`、提交后校验、`Ui::focus` 定位错误字段。
- 富文本：混合样式片段、可点击链接/标签及其应用自定义键。
- 禁用态与无障碍命名：`disabled`、`disabled_options/tabs/dates/weekdays`、`aria_label`。

**不适用**

- 组件的空间排布、尺寸、滚动 → [layout](../layout/SKILL.md)。
- `table`/`list`/`tree` 的数据组织、排序多选、虚拟化与拖放 → [data-collections](../data-collections/SKILL.md)（本技能只给组件分类入口）。
- 弹层类组件（`dialog`/`drawer`/`popover`/`dropdown_menu`/`context_menu`/`toast`/`tooltip`）→ [overlays-actions](../overlays-actions/SKILL.md)。
- 实现 `Widget` trait 封装新组件、`canvas` 绘制 → [custom-ui](../custom-ui/SKILL.md)。

## 3. 组件声明的四条语法规则

1. **一条语句完成声明**：builder 在放入界面前一直借用 `ui`，不要把未完成的 builder 跨语句保存；需要多项结果或几何信息时先 `.response()` 放入并保存 `Response`。
2. **闭包参数用语句块**：`|ui| { ui.text("…"); }`；闭包不能返回借用自身参数的组件。`match` 分支里声明不同组件时每个分支都用语句块。
3. **文字接受 `impl Into<…>` / `format_args!`**：直接传 `&str`、`String`、`&String` 或 `format_args!("{}", x)`；文字在创建组件时复制。
4. **链式方法词汇统一**：外观（`primary`/`outline`/`ghost`/`danger`/`link`/`small`/`large`）、布局（`w/h/min_w/min_h`、`p/gap` 等，见 layout）、状态（`.disabled(bool)`、`.loading(bool)`）、提示（`.tooltip("…")`）、图标（`.icon(IconName::Check)` 或 `&Bitmap`）。

```rust
use cpui::{IconName, Ui};

fn toolbar(ui: &mut Ui<'_>, name: &mut String, busy: bool) {
    ui.text("名称").muted();
    ui.text_input(name).placeholder("未命名").autofocus();

    let save = ui.button("保存").icon(IconName::Check).primary().loading(busy);
    if save.disabled(name.trim().is_empty()).clicked() {
        // 一次性提交逻辑
    }

    ui.button("帮助").ghost().tooltip("打开使用手册");
}
```

## 4. 交互结果怎么读

| 需求 | 用法 | 注意 |
|---|---|---|
| 普通点击/空格回车激活 | `if ui.button("确定").clicked() { … }` | 有焦点时空格/回车也触发；事件块只执行一次 |
| 双击/三击 | `resp.double_clicked()` / `resp.clicks()` | `clicks()` 无点击时为 0，三击为 3 |
| 右键/中键 | `resp.secondary_clicked()` / `resp.middle_clicked()` | 触屏右键对应长按 |
| 悬停/按下样式 | `resp.hovered()` / `resp.pressed()` | 触摸不算 hover；`pressed` 仅 `Response` 提供 |
| 控件值改变 | `if ui.checkbox(&mut on, "启用").changed() { … }` | 组件已先把新值写入 `&mut` |
| 输入框回车 | `resp.submitted()` | 多行输入框中回车是换行 |
| 失焦保存/校验 | `resp.lost_focus()` | 适合提交草稿或触发校验 |
| 拖拽松手 | `resp.released()` | 按下起点在本组件即可，指针可已移出 |
| 多结果/位置 | `let r = ui.slider(...).response();` 后用 `r.clicked()`、`r.rect()` | `rect()` 为上一帧布局后的位置 |

## 5. 值绑定与借用冲突

- 所有表单控件以 `&mut 值` 接收状态，用户修改后组件在返回前写入；应用不需要在事件里手动取值。
- 当同一个值还要被其他代码不可变借用（例如先算一段提示文本、或表格同时借用 `self.names`），**复制一份局部值绑定给组件，之后写回**：

```rust
let mut selected = self.selected;            // Copy 类型（Option<usize>）
let first = self.names.first();              // 不可变借用 self.names
ui.text(format_args!("第一项：{}", first.map_or("无", String::as_str)));
let columns = [cpui::TableColumn::new("名称")];
ui.table(&columns, self.names.len())
    .selected(&mut selected)
    .show(|row, i| { row.text(&self.names[i]); });
self.selected = selected;                    // 写回
```

- `String` 等非 Copy 字段可在局部作用域内 `std::mem::take`/clone 后再合并，具体取舍按借用检查器提示；优先缩小借用作用域，而不是全局 `RefCell`。

## 6. 表单校验官方模式

原则（指南原文）：**值是应用自己的，校验也是**。每一帧根据当前值计算问题，但只在用户尝试提交后（`tried == true`）才把错误交给 `Field::error`——失焦即时弹出的错误会把下方内容推开，可能把提交按钮从指针下挪走而丢掉点击。

```rust
fn rename(ui: &mut Ui<'_>, name: &mut String, tried: &mut bool) {
    let problem = name.trim().is_empty().then_some("请输入名称。");

    let field = ui
        .field("名称")
        .required()
        .when_some(problem.filter(|_| *tried), |f, p| f.error(p))
        .children(|ui| ui.text_input(name).response());

    if ui.button("保存").primary().clicked() {
        *tried = true;
        if problem.is_some() {
            ui.focus(&field); // 把键盘送到有问题的字段
        } else {
            // 真正的保存逻辑
        }
    }
}
```

- `field(title)` 支持 `.description("…")`、`.error("…")`、`.required()`；条件错误可用 `.when_some(option, |f, msg| f.error(msg))`。
- 多字段表单可用 `form` 组织提交语义（完整方法以 rustdoc 为准，见参考文档的待核实说明）。
- 提交按钮的禁用条件可以直接由值派生（`.disabled(name.trim().is_empty())`），但不要仅靠禁用阻止提交——仍保留提交时校验与错误聚焦，覆盖回车/编程提交路径。

## 7. 富文本 `rich_text`

一段内混合多种样式、链接与标签，片段一起折行，`.selectable()` 后可跨片段选中复制纯文本；Markdown 等标记由应用自行解析成片段：

```rust
use cpui::Ui;

#[derive(Clone, Copy)]
enum Target { User(u32), Plan }

fn message(ui: &mut Ui<'_>) -> Option<Target> {
    ui.rich_text(|t| {
        t.text("指派给 ");
        t.tag("@alice", Target::User(7));
        t.text("，见");
        t.link("计划", Target::Plan);
        t.text("，并运行 ");
        t.code("cargo test");
        t.text("。");
    })
    .selectable()
    .clicked_key() // 也可用 middle_clicked_key / key_with_response
}
```

- 样式可叠加：`t.bold("现在").italic()`；同一段字号相同，用 `.text_size(..)`/`.text_sm()` 调整。
- 链接/标签可用 Tab 到达、回车/空格激活，读屏列为链接；中键点击（或 Ctrl/⌘+点击，由应用判断 `ui.input().command`）用于"新标签打开"。
- 没有链接/标签的段落也要写明键类型，例如 `ui.rich_text::<()>(|t| { t.text("纯文本"); })`。

## 8. 禁用、单项禁用与无障碍名称

- `.disabled(true)` 用于任意组件；用于**容器**时停用其中全部组件。
- 单项禁用的专用方法：下拉/组合框 `disabled_options`、标签页 `disabled_tabs`、日历/日期选择器 `disabled_dates` 与 `disabled_weekdays`（注意：入门指南第 5 节抓取文本写作 `disabled_week`，专题/组件页可能为 `disabled_weekdays`，以 0.4.3 rustdoc 为准，见 [doc-sources](../../references/doc-sources.md) #3）。
- 无可见标签的控件（如图标开关）用 `.aria_label("…")` 提供读屏名称；自定义组件也要暴露角色/名称/值，见 [custom-ui](../custom-ui/SKILL.md) 与官方无障碍指南。

## 9. 工作流清单

1. 从 [widget-catalog.md](./references/widget-catalog.md) 按用途定位组件与关键参数。
2. 确认状态字段归属：应用结构体持有，`&mut` 绑定；临时交互态不建字段。
3. 写链式声明与事件 `if`；需要多结果时存 `Response`。
4. 表单按"派生问题 → 提交后显示 → `focus` 定位"实现。
5. `cargo run` 人工验证键盘（Tab/空格/回车/Esc）与鼠标两条路径；关键流程加 [cpui-test](../testing/SKILL.md) 用例。
6. 遇到目录未覆盖的方法名，查 `cargo doc -p cpui`，不要凭其他框架经验编造。

## 10. 参考

- 组件分类速查与选择指南：[widget-catalog.md](./references/widget-catalog.md)
- 官方入门指南 §4–5：<https://cpui.io/zh-cn/guides/guide/>
- 实时组件目录与代码：<https://cpui.io/zh-cn/components/>
- 上游可运行示例：`gallery.rs`（全组件）、`catalog.rs`（每组件一行）
