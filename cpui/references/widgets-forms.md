# 组件、交互结果与表单（CPUI 0.4.3）

> 所属技能：[cpui](../SKILL.md)（单一技能结构；本文为主题参考文档）。本主题参考负责"单个组件如何声明、取值、响应交互与校验"。组件如何摆放见 [layout](./layout.md)，表格/树/虚拟列表/拖拽见 [data-collections](./data-collections.md)，对话框/菜单/Toast 见 [overlays-actions](./overlays-actions.md)，自绘与自定义组件见 [custom-ui](./custom-ui.md)。

> 签名核对（2026-12-25）：本速查涉及的关键方法已对照 v0.4.3 tag 源码与 rustdoc 注释核实，包括对话框开关（`Ui::open_dialog/close_dialog/is_dialog_open/dialog_dismissed`，均收 `key: impl Hash`）、`actions!`/`Keymap`、`TableColumn`/`TableResponse`、`FileDialog`/`FileDialogOutcome`、日历 `disabled_weekdays(&[u8])`（**不存在** `disabled_week` 方法，指南抓取文本中的该写法已修正）。仍建议在升级版本时用 `cargo doc -p cpui --open` 复核；核实记录见 [doc-sources.md](./doc-sources.md) 第 2.5 节。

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

- 组件的空间排布、尺寸、滚动 → [layout](./layout.md)。
- `table`/`list`/`tree` 的数据组织、排序多选、虚拟化与拖放 → [data-collections](./data-collections.md)（本主题参考只给组件分类入口）。
- 弹层类组件（`dialog`/`drawer`/`popover`/`dropdown_menu`/`context_menu`/`toast`/`tooltip`）→ [overlays-actions](./overlays-actions.md)。
- 实现 `Widget` trait 封装新组件、`canvas` 绘制 → [custom-ui](./custom-ui.md)。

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
- 单项禁用的专用方法：下拉/组合框 `disabled_options`、标签页 `disabled_tabs`、日历/日期选择器 `disabled_dates` 与 `disabled_weekdays(&[u8])`（rustdoc：[`Element::disabled_weekdays`](https://docs.rs/cpui/0.4.3/cpui/struct.Element.html#method.disabled_weekdays)；该方法在 `ui.calendar(..)`/`ui.date_picker(..)`/`ui.calendar_range(..)`/`ui.date_range_picker(..)` 返回的 `Element` 构建器上，已发布源码 `ui/calendar.rs` 共 4 处，参数为星期编号切片（周一为 0）；**没有** `disabled_week` 单数方法，`Calendar` 结构体本身的 inherent 方法只有 `show`——入门指南抓取文本里的 `disabled_week` 是页面简化写法，写代码以 `disabled_weekdays` 为准）。
- 无可见标签的控件（如图标开关）用 `.aria_label("…")` 提供读屏名称；自定义组件也要暴露角色/名称/值，见 [custom-ui](./custom-ui.md) 与官方无障碍指南。

## 9. 工作流清单

1. 从 [widgets-forms.md](#deep-reference) 按用途定位组件与关键参数。
2. 确认状态字段归属：应用结构体持有，`&mut` 绑定；临时交互态不建字段。
3. 写链式声明与事件 `if`；需要多结果时存 `Response`。
4. 表单按"派生问题 → 提交后显示 → `focus` 定位"实现。
5. `cargo run` 人工验证键盘（Tab/空格/回车/Esc）与鼠标两条路径；关键流程加 [cpui-test](./testing.md) 用例。
6. 遇到目录未覆盖的方法名，查 `cargo doc -p cpui`，不要凭其他框架经验编造。

## 10. 参考

- 组件分类速查与选择指南：[widgets-forms.md](#deep-reference)
- 官方入门指南 §4–5：<https://cpui.io/zh-cn/guides/guide/>
- 实时组件目录与代码：<https://cpui.io/zh-cn/components/>
- 上游可运行示例：`gallery.rs`（全组件）、`catalog.rs`（每组件一行）

---

<a id="deep-reference"></a>
## 附录：CPUI 0.4.3 组件分类速查与选型

### 1. 文字与展示

| 组件 / 方法 | 用途 | 关键设置 |
|---|---|---|
| `ui.text(…)` | 普通文本 | `.muted()` 弱化、`.text_sm()`/`.text_size(n)` 字号、`.selectable()` 选择 |
| `ui.heading(…)` / `ui.title(…)` | 标题层级 | 与 `text` 相同的文字设置 |
| `ui.rich_text(\|t\| …)` | 多一样式片段、链接、标签 | `.selectable()`、`clicked_key()`、`middle_clicked_key()`、`key_with_response()` |
| `ui.icon(IconName::X)` / `ui.image(bitmap)` | 图标与图片 | 按钮/菜单的 `.icon(…)` 接受 `IconName` 或 `&Bitmap` |
| `ui.avatar(…)` | 头像 | 图片/文字回退（具体参数以 rustdoc 为准） |
| `ui.badge(…)` | 徽标/计数 | 可设 `closable`，`closed()` 报告关闭点击 |
| `ui.alert(…)` | 提示条 | 语义色调、`closable`/`closed` |
| `ui.kbd("⌘S")` | 按键帽展示 | 用于快捷键说明 |
| `ui.skeleton(…)` | 骨架屏占位 | 加载布局占位 |
| `ui.spinner()` | 加载指示器 | 不确定进度 |
| `ui.progress(fraction)` | 进度条 | 工作量未知传 `None`（不确定态）；`.w(200)` 设宽 |
| `ui.empty(…)` | 空状态 | 空列表/无结果插画与说明 |
| `ui.toast(…)` | 轻提示消息 | 由应用状态或 Toast 宿主管理，见 [overlays-actions](./overlays-actions.md) |

### 2. 按钮与命令

| 组件 | 用途 | 常用样式/状态 |
|---|---|---|
| `ui.button(label)` | 按钮 | `.primary()`/`.outline()`/`.ghost()`/`.danger()`/`.link()`、`.small()`/`.large()`、`.icon(…)`、`.loading(bool)`、`.disabled(bool)`、`.tooltip(…)` |
| `ui.toggle(&mut bool, …)` | 切换按钮（按钮形态的布尔态） | 与 `switch` 区分：开关用于设置项，toggle 用于工具条按下态 |
| `ui.toggle_group(&mut Option<V>)` | 互斥切换按钮组 | 值为 `Option`，允许全部不选 |
| `ui.segmented(&mut V)` | 必选其一的分段控件 | 值类型 `V` 需匹配选项 |

### 3. 选择类控件

| 组件 | 绑定值 | 说明 |
|---|---|---|
| `ui.checkbox(&mut bool, label)` | `bool` | 复选框 |
| `ui.radio(&mut V, value, label)` | 任意 `V: PartialEq` | 单个单选；同组传同一 `&mut V` |
| `ui.radio_group(&mut V)` | `&mut V` | 带名称整体的单选组容器 |
| `ui.switch(&mut bool, label)` | `bool` | 设置开关；`.min_w()`/`.min_h()` 扩大命中区但不改变轨道尺寸；无可见标签时 `.aria_label(…)` |
| `ui.select(&mut V, &[(V, label)])` | `V` | 下拉选择；`.disabled_options(…)` 禁单项 |
| `ui.combobox(&mut V, &[(V, label)])` | `V` | 可输入筛选的组合框；`.creatable(&mut Option<String>)` 允许新建选项 |
| `ui.multi_combobox(&mut Vec<V>, &[(V, label)])` | `Vec<V>` | 多选组合框；同样支持 `creatable` |
| `ui.tabs(&mut V, &[(V, label)])` | `V` | 标签页；`.closable` 可关闭，放不下横向滚动；`.disabled_tabs(…)` |
| `ui.calendar(&mut Option<Date>)` | 日期 | 月历选择；`.disabled_dates(..)`/`.disabled_weekdays(..)` 禁选 |
| `ui.date_picker(&mut Option<Date>)` | 日期 | 输入框 + 弹出日历 |
| `ui.calendar_range(&mut Option<(Date, Date)>)` | 日期区间 | 区间日历 |
| `ui.date_range_picker(&mut Option<(Date, Date)>)` | 日期区间 | 区间选择输入框 |
| `ui.time_input(&mut Option<Time>)` | 时间 | `.min(..)`/`.max(..)`/`.step(分钟)`/`.no_steppers()`；12 小时制语言环境按 12 小时输入 |
| `ui.color_picker(...)` | 颜色 | 颜色选择器（README 组件表列出，具体绑定类型以 rustdoc 为准） |

### 4. 文本与数值输入

| 组件 | 绑定值 | 关键设置 |
|---|---|---|
| `ui.text_input(&mut String)` | `String` | `.placeholder(..)`、`.multiline()`、`.autofocus()`、`.max_rows(n)`（随内容增高）、`.h_fill()`（占满剩余高度，编辑器用法）、`.no_wrap()`（不折行）、`.mono()`（等宽字体，代码/日志） |
| `ui.number_input(&mut N, range)` | 整数/`f32`/`f64` | 范围如 `0..=100`；`.no_steppers()` 隐藏 −/+ 按钮 |
| `ui.slider(&mut N, range)` | 同上 | `.min_h(40)` 加高命中区域，不改变轨道/拇指视觉尺寸 |
| `ui.range_slider(&mut N, &mut N, range)` | 两个 `N` | 区间滑块；同样支持 `min_h` |

输入相关响应：`changed()`（值本帧变化）、`submitted()`（单行回车）、`lost_focus()`（失焦，适合校验/保存）。

### 5. 导航与结构

| 组件 | 用途 |
|---|---|
| `ui.sidebar_item(&mut V, value, label)` / `ui.sidebar_label(…)` | 侧栏导航项与分组标题 |
| `ui.breadcrumb().children(\|ui\| { … })` | 面包屑：`item("主页")` 用 `.clicked()` 读点击，末尾 `current("收件箱")` |
| `ui.steps(current).children(\|s\| { s.item("账户")… })` | 步骤条：`item` 支持 `.description(..)`、`.icon(..)`、`.failed()`、`.vertical()`；当前步之前显示对勾 |
| `ui.pagination(&mut page, page_count)` | 分页：`.siblings(n)` 当前页两侧页数；`.simple()` 只显示当前页与总数 |
| `ui.tabs(..)` | 也可承担页内导航（见第 3 节） |
| `ui.menu_bar()` / `ui.menu(..)` / `menu_item` / `submenu` / `menu_separator` / `menu_label` | 菜单栏与菜单体系，详见 [overlays-actions](./overlays-actions.md) |

### 6. 数据展示（概览，详见 data-collections）

| 组件 | 用途 | 深度文档 |
|---|---|---|
| `ui.list(count).show(\|ui, i\| …)` | 虚拟化列表，只构建可见项与缓冲；增删/重排行用 `.row_key(\|i\| stable_id)` 绑定稳定身份 | [data-collections](./data-collections.md) |
| `ui.table(&columns, row_count).show(\|row, i\| …)` | 表格：`.sort(&mut Option<Sort>)` 排序、`.selected(&mut Option<usize>)` 单选、`.selection(&mut BTreeSet<usize>)` 多选，逐行声明；`TableColumn::new("列名").sortable()` | 同上 |
| `ui.tree(&mut selected).children(…)` | 树：`.selection(&mut BTreeSet<T>)` 多选、`.expanded(&mut BTreeSet<T>)` 展开集合，`tree.item(value, "标签")` | 同上 |
| `ui.reorderable(&mut [T], key)` | 可拖拽重排列表：`.row()`/`.gap(..)`/`.w_fill()`；Alt + 方向键可键盘移动 | 同上 |
| `ui.description_list().children(…)` | 描述列表：`item("状态")` + `.text("已发货")` 或 `.children(…)`；窄屏自动上下布局；`.vertical()` 强制上下；动态分组用 `DescriptionListUi::key(id, \|dl\| …)` | 本文件第 8 节 |

### 7. 容器、分组与布局（概览）

| 类别 | 方法 | 详细文档 |
|---|---|---|
| 基础容器 | `row`、`column`、`flow`、`grid`、`container`、`overlay`、`scroll`、`list` | [layout](./layout.md) |
| 分组 | `card`、`collapsible`、`accordion`、`separator`、`vertical_separator` | [layout](./layout.md) |
| 浮层 | `popover`、`hover_card`、`dropdown_menu`、`context_menu`、`dialog`、`drawer`、`alert_dialog`、`floating_panel(&mut (x,y))` | [overlays-actions](./overlays-actions.md) |

`floating_panel` 由用户拖动标题栏移动；`.resizable` 加边缘缩放，`.closable` 加关闭按钮。

### 8. 描述列表与动态条目

```rust
ui.description_list().children(|list| {
    list.item("订单号").text("A-1024");
    list.item("状态").children(|ui| {
        ui.badge("已发货");
    });
    // 条目会增删或重排时，用 DescriptionListUi::key（此处闭包参数 list 的类型）：
    // for order in orders {
    //     list.key(order.id, |list| { list.item("动态项").text(order.no); });
    // }
});
```

两列放不下时标签自动位于值上方；`.vertical()` 始终采用上下布局。

### 9. 反馈层

| 组件 | 用法要点 |
|---|---|
| `ui.toast(..)` | 轻量反馈；通常由应用的 toast 状态向量驱动，自动消失，具体宿主 API 见弹层主题参考 |
| `ui.badge` / `ui.alert` | 均可用 `.closable` 显示关闭按钮，`.closed()` 在被关闭的那一帧返回 true |
| `ui.progress(None)` | 未知总量时的不确定进度；已知比例传 `Some`/浮点（按签名） |
| `ui.spinner()` / `ui.skeleton(..)` | 局部加载与骨架占位 |

### 10. 表单结构

- `ui.field("标签")`：字段容器，链式 `.description("帮助文字")`、`.error("错误文字")`、`.required()`，子内容用 `.children(|ui| ui.text_input(..).response())`。
- `.when_some(option, |builder, value| …)`：条件式配置，官方校验示例用它只在 `tried` 后附加 `error`。
- `ui.form(..)`：表单语义容器（提交组织、回车行为等，具体 API 以 rustdoc 为准）。
- `ui.focus(&field_response)`：把键盘焦点送到指定字段（官方用于提交失败后聚焦错误项）。

### 11. 组件选型速查

| 需求 | 首选 | 备选/备注 |
|---|---|---|
| 一个动作 | `button` + `clicked()` | 图标按钮用 `.icon(..).ghost()`；工具条保持按下用 `toggle` |
| 布尔设置 | `switch`（设置项）/ `checkbox`（表单） | 需要互斥多选用 `radio_group`/`segmented` |
| 从少量固定项选一个 | `select` / `segmented` | 项多用 `combobox`（可搜索） |
| 多选 | `multi_combobox` | 标签页式筛选可用 `toggle_group` |
| 自由文本 | `text_input` | 多行 `.multiline()`；代码/日志 `.mono().no_wrap()` |
| 数值 | `slider`（范围明确）/ `number_input`（精确输入） | 区间用 `range_slider` |
| 日期/时间 | `date_picker` / `time_input` | 需要总览用 `calendar`；区间用 `*_range` |
| 长时间任务反馈 | 按钮 `.loading()` + `spinner`/`progress` | 全局结果用 `toast`/`alert` |
| 空数据 | `empty` | 配合引导动作按钮 |
| 键值详情 | `description_list` | 设置项用 `field` + 控件 |
| 导航层级 | `sidebar_item` / `tabs` / `breadcrumb` / `steps` | 按信息架构组合 |
| 自定义可视化 | `canvas`/`custom_area` | 见 [custom-ui](./custom-ui.md) |

### 12. 参考

- 官方组件指南（本页上游）：<https://cpui.io/zh-cn/guides/guide/> 第 4–5 节
- 组件实时目录：<https://cpui.io/zh-cn/components/>
- 图标检索：<https://cpui.io/zh-cn/icons/>
- 示例：上游 `examples/gallery.rs`、`examples/catalog.rs`、`examples/hello.rs`
- 校验脚本与待核实登记：仓库根 `python3 scripts/check_skill_docs.py --skill cpui`
