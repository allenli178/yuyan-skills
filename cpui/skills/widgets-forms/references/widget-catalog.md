# CPUI 0.4.3 组件分类速查与选型

> 属于 [cpui-widgets-forms](../SKILL.md)。本速查整理自入门指南第 4–5 节与中文 README 组件表（2026-12-25 核对）。组件的实时效果与可复制代码以 <https://cpui.io/zh-cn/components/> 和上游 `gallery`/`catalog` 示例为准。

> ⚠️ 待核实：本速查中的方法名与参数按官方指南原文整理，但**尚未逐一对照 0.4.3 rustdoc 签名**，包括对话框开关、`App`/`Ui` 部分方法、`actions!`/`Keymap`、`table` 列与 `TableResponse`、`FileDialog`/`FileFilter`、`disabled_week` 与 `disabled_weekdays` 命名差异等。落地前用 `cargo doc -p cpui --open` 或 `docs.rs/cpui/0.4.3` 核对；完整清单见 [doc-sources.md](../../../references/doc-sources.md) 第 3 节 #3。

## 1. 文字与展示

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
| `ui.toast(…)` | 轻提示消息 | 由应用状态或 Toast 宿主管理，见 [overlays-actions](../../overlays-actions/SKILL.md) |

## 2. 按钮与命令

| 组件 | 用途 | 常用样式/状态 |
|---|---|---|
| `ui.button(label)` | 按钮 | `.primary()`/`.outline()`/`.ghost()`/`.danger()`/`.link()`、`.small()`/`.large()`、`.icon(…)`、`.loading(bool)`、`.disabled(bool)`、`.tooltip(…)` |
| `ui.toggle(&mut bool, …)` | 切换按钮（按钮形态的布尔态） | 与 `switch` 区分：开关用于设置项，toggle 用于工具条按下态 |
| `ui.toggle_group(&mut Option<V>)` | 互斥切换按钮组 | 值为 `Option`，允许全部不选 |
| `ui.segmented(&mut V)` | 必选其一的分段控件 | 值类型 `V` 需匹配选项 |

## 3. 选择类控件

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

## 4. 文本与数值输入

| 组件 | 绑定值 | 关键设置 |
|---|---|---|
| `ui.text_input(&mut String)` | `String` | `.placeholder(..)`、`.multiline()`、`.autofocus()`、`.max_rows(n)`（随内容增高）、`.h_fill()`（占满剩余高度，编辑器用法）、`.no_wrap()`（不折行）、`.mono()`（等宽字体，代码/日志） |
| `ui.number_input(&mut N, range)` | 整数/`f32`/`f64` | 范围如 `0..=100`；`.no_steppers()` 隐藏 −/+ 按钮 |
| `ui.slider(&mut N, range)` | 同上 | `.min_h(40)` 加高命中区域，不改变轨道/拇指视觉尺寸 |
| `ui.range_slider(&mut N, &mut N, range)` | 两个 `N` | 区间滑块；同样支持 `min_h` |

输入相关响应：`changed()`（值本帧变化）、`submitted()`（单行回车）、`lost_focus()`（失焦，适合校验/保存）。

## 5. 导航与结构

| 组件 | 用途 |
|---|---|
| `ui.sidebar_item(&mut V, value, label)` / `ui.sidebar_label(…)` | 侧栏导航项与分组标题 |
| `ui.breadcrumb().children(\|ui\| { … })` | 面包屑：`item("主页")` 用 `.clicked()` 读点击，末尾 `current("收件箱")` |
| `ui.steps(current).children(\|s\| { s.item("账户")… })` | 步骤条：`item` 支持 `.description(..)`、`.icon(..)`、`.failed()`、`.vertical()`；当前步之前显示对勾 |
| `ui.pagination(&mut page, page_count)` | 分页：`.siblings(n)` 当前页两侧页数；`.simple()` 只显示当前页与总数 |
| `ui.tabs(..)` | 也可承担页内导航（见第 3 节） |
| `ui.menu_bar()` / `ui.menu(..)` / `menu_item` / `submenu` / `menu_separator` / `menu_label` | 菜单栏与菜单体系，详见 [overlays-actions](../../overlays-actions/SKILL.md) |

## 6. 数据展示（概览，详见 data-collections）

| 组件 | 用途 | 深度文档 |
|---|---|---|
| `ui.list(\|list\| …)` | 虚拟化列表，只构建可见项与缓冲；`list.key(id, …)` 稳定身份 | [data-collections](../../data-collections/SKILL.md) |
| `ui.table(&columns, row_count).show(\|row, i\| …)` | 表格：排序、多选、逐行声明；`TableColumn::new("列名")` | 同上 |
| `ui.tree(...)` | 树（README 组件表列出） | 同上 |
| `ui.reorderable(&mut [T], key)` | 可拖拽重排列表：`.row()`/`.gap(..)`/`.w_fill()`；Alt + 方向键可键盘移动 | 同上 |
| `ui.description_list().children(…)` | 描述列表：`item("状态")` + `.text("已发货")` 或 `.children(…)`；窄屏自动上下布局；`.vertical()` 强制上下；动态条目用 `list.key(id, …)` | 本文件第 8 节 |

## 7. 容器、分组与布局（概览）

| 类别 | 方法 | 详细文档 |
|---|---|---|
| 基础容器 | `row`、`column`、`flow`、`grid`、`container`、`overlay`、`scroll`、`list` | [layout](../../layout/SKILL.md) |
| 分组 | `card`、`collapsible`、`accordion`、`separator`、`vertical_separator` | [layout](../../layout/SKILL.md) |
| 浮层 | `popover`、`hover_card`、`dropdown_menu`、`context_menu`、`dialog`、`drawer`、`alert_dialog`、`floating_panel(&mut (x,y))` | [overlays-actions](../../overlays-actions/SKILL.md) |

`floating_panel` 由用户拖动标题栏移动；`.resizable` 加边缘缩放，`.closable` 加关闭按钮。

## 8. 描述列表与动态条目

```rust
ui.description_list().children(|list| {
    list.item("订单号").text("A-1024");
    list.item("状态").children(|ui| {
        ui.badge("已发货");
    });
    // 条目会增删或重排时：
    // list.key(order.id, |list| { list.item("动态项")... });
});
```

两列放不下时标签自动位于值上方；`.vertical()` 始终采用上下布局。

## 9. 反馈层

| 组件 | 用法要点 |
|---|---|
| `ui.toast(..)` | 轻量反馈；通常由应用的 toast 状态向量驱动，自动消失，具体宿主 API 见弹层子技能 |
| `ui.badge` / `ui.alert` | 均可用 `.closable` 显示关闭按钮，`.closed()` 在被关闭的那一帧返回 true |
| `ui.progress(None)` | 未知总量时的不确定进度；已知比例传 `Some`/浮点（按签名） |
| `ui.spinner()` / `ui.skeleton(..)` | 局部加载与骨架占位 |

## 10. 表单结构

- `ui.field("标签")`：字段容器，链式 `.description("帮助文字")`、`.error("错误文字")`、`.required()`，子内容用 `.children(|ui| ui.text_input(..).response())`。
- `.when_some(option, |builder, value| …)`：条件式配置，官方校验示例用它只在 `tried` 后附加 `error`。
- `ui.form(..)`：表单语义容器（提交组织、回车行为等，具体 API 以 rustdoc 为准）。
- `ui.focus(&field_response)`：把键盘焦点送到指定字段（官方用于提交失败后聚焦错误项）。

## 11. 组件选型速查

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
| 自定义可视化 | `canvas`/`custom_area` | 见 [custom-ui](../../custom-ui/SKILL.md) |

## 12. 参考

- 官方组件指南（本页上游）：<https://cpui.io/zh-cn/guides/guide/> 第 4–5 节
- 组件实时目录：<https://cpui.io/zh-cn/components/>
- 图标检索：<https://cpui.io/zh-cn/icons/>
- 示例：上游 `examples/gallery.rs`、`examples/catalog.rs`、`examples/hello.rs`
- 校验脚本与待核实登记：仓库根 `python3 scripts/check_skill_docs.py --skill cpui`
