---
name: cpui-data-collections
description: CPUI 0.4.3 数据集合子技能。覆盖组件身份与 ui.key 稳定键、虚拟列表 ui.list（row_height/estimated_row_height/row_key/top_row）、应用侧筛选模式（shown 索引向量 + empty 空状态）、表格 ui.table/TableColumn（列定义、selected 选择、逐行 show、排序与多选能力）、树 tree、reorderable 重排列表、拖放 drag_source/drop_target/drag_preview/take_dropped_outside、十万行性能模式。当用户需要 CPUI 写长列表/虚拟滚动/表格排序多选/树形数据/搜索筛选/拖拽排序/标签拖出窗口时使用。
version: 1.0.0
author: YuYan
license: MIT (完整条款见仓库根 LICENSE.md)
---

# 列表、表格、树与拖放（CPUI 0.4.3）

> 所属总技能：[cpui](../../SKILL.md)。本技能负责"集合数据如何高效、稳定地呈现与重排"。通用布局与滚动控制见 [layout](../layout/SKILL.md)；组件值绑定见 [widgets-forms](../widgets-forms/SKILL.md)；OS 文件拖入与剪贴板见 [windows-desktop](../windows-desktop/SKILL.md)。

## 1. 第一原则：身份跟随数据

框架按"组件种类 + 同级同类位置"保存焦点、光标和滚动位置。**条目会增加、删除或重排时，必须给稳定键**，否则删除一项后焦点/输入光标会落到相邻数据上：

```rust
for todo in todos.iter_mut() {
    ui.key(todo.id, |ui| {                 // 稳定的唯一 id
        ui.row().gap(8).children(|ui| {
            ui.text_input(&mut todo.text).placeholder("待办");
            if ui.button("删除").clicked() {
                removed = Some(todo.id);  // 先记录，循环后再 retain
            }
        });
    });
}
if let Some(id) = removed {
    todos.retain(|t| t.id != id);
}
```

键也用于 `list.key(id, …)`、`description_list` 动态条目与浮动面板置顶排序；键类型通常是整数/字符串/唯一 ID。

## 2. 虚拟列表 `ui.list`

行数多时用虚拟列表：**只构建、布局、绘制可见行**，十万行与一百行的每帧开销同量级（官方数据：滚动十万行列表约 0.2 ms/帧，测量条件见 [delivery](../delivery/SKILL.md)）。

```rust
ui.list(lines.len())
    .row_height(24)          // 等高行：给固定行高
    .fill()
    .show(|ui, row| {
        ui.text(&lines[row]).mono();
    });
```

- 高度不一（消息、卡片）：改用 `.estimated_row_height(48)`，每行按内容撑高，未量过的行按估计值；显示过之前滚动偏移是近似值。
- 视口上方会增删行时用 `.row_key(|row| data[row].id)`（或等价的逐行键设置）保持视口位置；记录阅读位置用 `ui.top_row(&list)`，恢复用 `ui.set_top_row(..)`。
- 日志/聊天跟随末尾：`.stick_to_end()` + `ui.is_scrolled_to_end` / `ui.scroll_to_end`（见 [layout](../layout/SKILL.md) 第 7 节）。
- 列表本身是滚动区：`h(..)`/`h_fill()`/`max_h(..)` 决定高度，滚动条与吸附设置同样适用。

## 3. 筛选由应用完成

列表和表格只显示交给它们的行。标准模式：保留 `query` 与 `shown: Vec<usize>`（匹配行的索引），查询或数据变化时重新计算（启动时也算一次）：

```rust
fn filter(&mut self) {
    self.shown.clear();
    self.shown.extend((0..self.names.len()).filter(|i| self.names[*i].contains(&self.query)));
}

// ui 中：
if ui.text_input(&mut self.query).placeholder("筛选").changed() {
    self.filter();
}
if self.shown.is_empty() {
    ui.empty("没有匹配的文件");
    return;
}
let columns = [cpui::TableColumn::new("名称")];
ui.table(&columns, self.shown.len()).show(|row, i| {
    row.text(&self.names[self.shown[i]]);
});
```

要点：

- 不要在 `show` 闭包里做过滤/排序的重计算；预处理成 `shown` 索引或排序后的视图模型。
- 空结果用 `ui.empty(..)` 给出原因与下一步动作（可在其下放置"清除筛选"按钮）。
- 大数据集的过滤可放到后台线程 + `Waker`（见 [app-fundamentals](../app-fundamentals/SKILL.md)），避免每次击键阻塞帧。

## 4. 表格 `ui.table`

```rust
let columns = [TableColumn::new("名称"), TableColumn::new("大小")];
ui.table(&columns, rows.len())
    .selected(&mut selected)          // 单选：&mut Option<usize>
    .show(|row, i| {
        row.text(&rows[i].name);
        row.text(format_args!("{} KB", rows[i].size_kb));
    });
```

- `TableColumn::new("标题")` 定义列；列宽可配置，自动填充列至少保留 40 逻辑像素；列总宽超出表格时表头与行一起横向滚动，表格获焦后可用左右方向键；放进外层横向滚动区时表格与列总宽一致，由外层滚动。
- 单选状态为 `Option<usize>`（行索引）；绑定值同时被借用时用局部副本再写回（见 [widgets-forms](../widgets-forms/SKILL.md) 第 5 节）。
- README 明确表格支持**排序与多选**；对应的排序状态、列点击与多选绑定方法（如列定义上的排序设置、多选状态类型）以 0.4.3 rustdoc 与 `catalog`/`gallery` 示例为准（见文末待核实）。
- 表体同样虚拟化，只构建可见行；带表头的数据优先用 `table` 而不是手写 `grid`。

## 5. 树 `tree` 与可重排列表

- 组件目录包含**树（tree）**组件，适合文件树/层级设置；展开状态与子节点身份同样依赖稳定 key，节点数据由应用持有（展开集合或节点字段）。具体构造参数与缩进/连接线 API 以 rustdoc 为准。
- 简单的顺序调整优先用内置 `ui.reorderable(&mut [T], key)`：可拖拽排序，支持 `row()`/`gap(..)`/`w_fill()`，键盘可用 Alt + 方向键移动项。
- 自定义拖拽（跨组件载荷、标签拖出窗口）用第 6 节的底层拖放 API。

## 6. 拖放（应用内）

官方入门指南第 6 节模板：每个可拖条目同时挂拖动源和放置目标；鼠标移动数像素或触屏长按开始拖动，Esc 取消：

```rust
for (i, title) in tabs.iter().enumerate() {
    let tab = ui.key(title, |ui| ui.button(title).ghost().response());
    ui.drag_source(&tab, || i);                       // 载荷：原始索引
    if let Some(from) = ui.drop_target::<usize>(&tab).drop() {
        moved = Some((from, i));
    }
}
if let Some((from, to)) = moved {
    let tab = tabs.remove(from);
    tabs.insert(to, tab);
}
```

- `ui.drag_preview(..)` 在指针旁显示拖动内容。
- 拖到滚动区域边缘自动滚动；放置只会落到拖动开始窗口内的目标。
- 拖到窗口外放下的载荷用 `ui.take_dropped_outside::<T>()` 取得——可用于把拖出的标签页放进新窗口（配合 [windows-desktop](../windows-desktop/SKILL.md) 的多窗口 API）。
- 接收**操作系统文件拖入**（从文件管理器拖文件到窗口）走桌面集成的拖放事件，见 [windows-desktop](../windows-desktop/SKILL.md)，与应用内载荷拖放是两套入口。

## 7. 工作流清单

1. 定义稳定 ID（数据库 id / 路径 / UUID），把它作为 `ui.key`/`row_key`。
2. 选呈现方式：等高长列表 `list + row_height`；不等高 `estimated_row_height`；多列数据 `table`；层级 `tree`；少量可重排项 `reorderable`。
3. 过滤/排序/搜索在应用侧预处理为索引视图；变更时重算并处理空状态。
4. 选择状态用 `Option<usize>`/集合字段；注意借用冲突时复制局部副本。
5. 拖拽：载荷类型统一（索引或 ID），循环中只记录 `(from, to)`，循环结束后一次性改数据。
6. 用 `cpui-test` 模拟滚动、点击行、拖拽与筛选输入（见 [testing](../testing/SKILL.md)）；十万行性能用 release 构建与官方测量方法复测。

## 8. 参考

- 深度参考：[lists-tables-dnd.md](./references/lists-tables-dnd.md)
- 官方入门指南 §6：<https://cpui.io/zh-cn/guides/guide/>
- 上游示例：`examples/list.rs`（十万行虚拟列表）、`examples/catalog.rs`（表格/树目录）
- 性能说明：<https://cpui.io/zh-cn/guides/performance/>
