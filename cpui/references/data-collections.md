# 列表、表格、树与拖放（CPUI 0.4.3）

> 所属技能：[cpui](../SKILL.md)（单一技能结构；本文为主题参考文档）。本主题参考负责"集合数据如何高效、稳定地呈现与重排"。通用布局与滚动控制见 [layout](./layout.md)；组件值绑定见 [widgets-forms](./widgets-forms.md)；OS 文件拖入与剪贴板见 [windows-desktop](./windows-desktop.md)。

> 签名核对（2026-12-25，v0.4.3 tag 源码）：`Ui::key::<R>(key: impl Hash, f: FnOnce(&mut Ui) -> R)`；虚拟列表稳定身份是 `List::row_key::<K: Hash>(impl Fn(usize) -> K) -> KeyedList`（**没有** `ui.list(|list| …)` 或 `list.key(..)` 这种闭包构造）；`List::show`/`KeyedList::show` 均返回 `Response`，`Ui::top_row(&Response)`/`set_top_row(&Response, row, offset)` 收该 Response；表格为 `Table::selected(&mut Option<usize>)`、`Table::selection(&mut BTreeSet<usize>)`、`Table::sort(&mut Option<Sort>)`，`TableResponse` 暴露 `response()`/`activated()`/`hovered()`/`changed()`/`sort_changed()`；树为 `Ui::tree::<T: PartialEq + Hash>(&mut Option<T>)` 加 `.selection(&mut BTreeSet<T>)`/`.expanded(&mut BTreeSet<T>)`；拖放为 `Ui::drag_source::<T>(&Response, impl FnOnce() -> T) -> bool`、`Ui::drop_target::<T>(&Response) -> DropTarget<T>`（`.drop() -> Option<T>`）与 `Ui::take_dropped_outside::<T>() -> Option<T>`。详见 [doc-sources.md](./doc-sources.md) 第 2.5 节。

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

同类稳定键还用于：虚拟列表的 `.row_key(|row| …)`、描述列表子作用域 `DescriptionListUi::key(id, |dl| …)` 与浮动面板置顶排序；键类型通常是整数/字符串/唯一 ID（实现 `Hash`）。注意 `ui.key(id, |ui| …)` 是任意子树作用域，`row_key` 才是虚拟列表行身份，二者不要混用。

## 2. 虚拟列表 `ui.list`

行数多时用虚拟列表：**只构建、布局、绘制可见行**，十万行与一百行的每帧开销同量级（官方数据：滚动十万行列表约 0.2 ms/帧，测量条件见 [delivery](./delivery.md)）。

```rust
ui.list(lines.len())
    .row_height(24)          // 等高行：给固定行高
    .fill()
    .show(|ui, row| {
        ui.text(&lines[row]).mono();
    });
```

- 高度不一（消息、卡片）：改用 `.estimated_row_height(48)`，每行按内容撑高，未量过的行按估计值；显示过之前滚动偏移是近似值。
- 视口上方会增删行时用 `.row_key(|row| data[row].id)`（签名 `row_key<K: Hash>(self, impl Fn(usize) -> K) -> KeyedList`，键在构建当帧读取）保持视口位置；记录阅读位置用 `let resp = ui.list(..).show(..); let (row, offset) = ui.top_row(&resp);`，恢复用 `ui.set_top_row(&resp, row, offset)`（offset 为行内逻辑像素偏移，收 `impl Length`）。
- 日志/聊天跟随末尾：`.stick_to_end()` + `ui.is_scrolled_to_end` / `ui.scroll_to_end`（见 [layout](./layout.md) 第 7 节）。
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
- 大数据集的过滤可放到后台线程 + `Waker`（见 [app-fundamentals](./app-fundamentals.md)），避免每次击键阻塞帧。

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
- 单选：`.selected(&mut selected)`，其中 `selected: Option<usize>`（最后选中行；`TableResponse::changed()` 表示本帧选择变化）；绑定值同时被借用时用局部副本再写回（见 [widgets-forms](./widgets-forms.md) 第 5 节）。
- 多选：`.selection(&mut picked)`，其中 `picked: BTreeSet<usize>`；点击选中、⌘/Ctrl+点击切换、Shift+点击区间选择、⌘/Ctrl+A 全选；此时 `.selected(..)` 绑定值保存"最后选中行"。
- 排序：列定义用 `TableColumn::new("名称").sortable()`；应用自持排序状态 `let mut sort: Option<Sort> = None;` 并 `.sort(&mut sort)` 绑定。`Sort::ascending(column)` / `Sort::descending(column)` 构造，点击表头按升序→降序→无循环；**行排序由应用完成**（官方注释：The application sorts the rows; the table does not），可用 `sort.order(a.cmp(b))` 生成比较序；`TableResponse::sort_changed()` 告知本帧是否变化。
- 双击/回车激活行用 `table.activated() -> Option<usize>`，悬停行用 `table.hovered() -> Option<usize>`；整表 `table.response()` 可挂右键菜单。
- 表体同样虚拟化，只构建可见行；带表头的数据优先用 `table` 而不是手写 `grid`。

## 5. 树 `tree` 与可重排列表

- 树组件 `ui.tree::<T: PartialEq + Hash>(&mut selected)`（`selected: &mut Option<T>` 保存最后选中项），链式 `.selection(&mut BTreeSet<T>)`（多选集合）、`.expanded(&mut BTreeSet<T>)`（展开集合）、`.children(|tree| { … })`；节点用 `tree.item(value, "标签")`，可 `.icon(IconName::Folder)`、`.default_open(true)`、`.show()` 作为叶子，或再 `.children(|tree| …)` 形成层级。点击/⌘/Shift/⌘A 选择规则与表格一致；展开/选中数据均由应用持有。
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
- 拖到窗口外放下的载荷用 `ui.take_dropped_outside::<T>()` 取得——可用于把拖出的标签页放进新窗口（配合 [windows-desktop](./windows-desktop.md) 的多窗口 API）。
- 接收**操作系统文件拖入**（从文件管理器拖文件到窗口）走桌面集成的拖放事件，见 [windows-desktop](./windows-desktop.md)，与应用内载荷拖放是两套入口。

## 7. 工作流清单

1. 定义稳定 ID（数据库 id / 路径 / UUID），把它作为 `ui.key`/`row_key`。
2. 选呈现方式：等高长列表 `list + row_height`；不等高 `estimated_row_height`；多列数据 `table`；层级 `tree`；少量可重排项 `reorderable`。
3. 过滤/排序/搜索在应用侧预处理为索引视图；变更时重算并处理空状态。
4. 选择状态用 `Option<usize>`/集合字段；注意借用冲突时复制局部副本。
5. 拖拽：载荷类型统一（索引或 ID），循环中只记录 `(from, to)`，循环结束后一次性改数据。
6. 用 `cpui-test` 模拟滚动、点击行、拖拽与筛选输入（见 [testing](./testing.md)）；十万行性能用 release 构建与官方测量方法复测。

## 8. 参考

- 深度参考：[data-collections.md](#deep-reference)
- 官方入门指南 §6：<https://cpui.io/zh-cn/guides/guide/>
- 上游示例：`examples/list.rs`（十万行虚拟列表）、`examples/catalog.rs`（表格/树目录）
- 性能说明：<https://cpui.io/zh-cn/guides/performance/>

---

<a id="deep-reference"></a>
## 附录：列表、表格、树与拖放模板

### 1. 身份规则与 key 用法

| 场景 | 写法 |
|---|---|
| 普通容器内的动态条目 | `ui.key(item.id, \|ui\| { /* 子树 */ })` |
| 虚拟列表行身份 | `ui.list(count).row_key(\|row\| data[row].id)`（[`List::row_key`](https://docs.rs/cpui/0.4.3/cpui/struct.List.html#method.row_key)，v0.4.3 rustdoc 已核实，见 [doc-sources.md](./doc-sources.md) 2.5 节 #3） |
| 描述列表动态条目 | `DescriptionListUi::key(id, \|list\| { .. })`（即 `description_list().children(\|list\| …)` 闭包内的 `list.key(id, …)`；注意它不是虚拟 `List` 的方法） |
| 浮动面板置顶 | 给每个面板套 `ui.key`，把 `pressed()` 为真者移到列表末尾 |
| 标签/按钮作为拖放目标 | `let resp = ui.key(title, \|ui\| ui.button(title).response());` |

标识由"种类 + 同级同类位置"推导；条件渲染一段文字不会改变后续输入框身份，但**增删和重排会**，这是必须用 key 的唯一判据。

### 2. 虚拟列表三种高度模式

```rust
// 2.1 等高行（最快路径）
ui.list(lines.len()).row_height(24).w_fill().h_fill().show(|ui, row| {
    ui.text(&lines[row]).mono();
});

// 2.2 不等高：估计行高，逐行实测
ui.list(messages.len())
    .estimated_row_height(56)
    .w_fill().h_fill()
    .show(|ui, row| { /* 消息气泡，高度由内容决定 */ });

// 2.3 固定行高 + 末尾跟随（日志）
let log = ui.list(lines.len())
    .row_height(20).h(320).stick_to_end()
    .show(|ui, row| ui.text(&lines[row]));
if !ui.is_scrolled_to_end(&log) && ui.button("跳到最新").clicked() {
    ui.scroll_to_end(&log);
}
```

位置 API：

- `ui.top_row(&list)`：当前视口顶部行（记录阅读位置）。
- `ui.set_top_row(&list, row)`：恢复位置。
- `ui.scroll_to_row(&list, row)`：跳到指定行；`.scroll_smooth()` 时平滑滚动。
- `ui.scroll_offset(&list)` / `ui.set_scroll_offset(&list, px)`：像素级位置。
- 估计行高列表在各行显示过之前，滚动条位置是近似值。

### 3. 筛选视图模型

```rust
struct Files {
    names: Vec<String>,
    query: String,
    shown: Vec<usize>, // 过滤后的原始索引
}

impl Files {
    fn filter(&mut self) {
        let q = self.query.trim();
        self.shown = self.names
            .iter()
            .enumerate()
            .filter(|(_, name)| q.is_empty() || name.contains(q))
            .map(|(i, _)| i)
            .collect();
    }
}
```

注意：

- 查询变化（`changed()`）、数据源增删改后都要重算；初始化时调用一次。
- 需要排序时在同一处生成有序索引（或排序后的视图结构体），UI 闭包只遍历 `shown`。
- 筛选后集合为空要同时处理"无数据"和"无匹配"两种空状态。
- 超大数据集（十万级以上字符串过滤）放后台线程，结果通过 `mpsc + Waker` 回投（见 [app-fundamentals.md](./app-fundamentals.md)）。

### 4. 表格模板

#### 4.1 只读多列

```rust
let columns = [
    TableColumn::new("名称"),
    TableColumn::new("大小"),
    TableColumn::new("修改时间"),
];
ui.table(&columns, self.shown.len()).show(|row, i| {
    let f = &self.files[self.shown[i]];
    row.text(&f.name);
    row.text(format_args!("{} KB", f.size_kb));
    row.text(&f.modified);
});
```

#### 4.2 单选 + 借用冲突处理

```rust
let mut selected = self.selected; // Option<usize>，Copy
let columns = [TableColumn::new("名称")];
ui.table(&columns, self.names.len())
    .selected(&mut selected)
    .show(|row, i| row.text(&self.names[i]));
self.selected = selected;
```

#### 4.3 排序与多选（能力已确认，API 待核对）

中文 README 第 37 行明确："40+ UI 组件，包括支持排序与多选的表格、树、虚拟列表……"。实现时按以下顺序找权威签名：

1. `cargo doc -p cpui --open`，搜 `Table`/`TableColumn`/`TableResponse`。
2. 上游 `crates/cpui/examples/catalog.rs`（组件目录，每组件一行）与 `gallery.rs`（全组件自适应页面）。
3. 仓库 `CHANGELOG.md` 中 `table` 相关的 Added/Changed 条目。

在核对前，技能回答应给出能力说明与查找路径，不编造 `.sort_by(..)` 之类未经证实的方法名。

### 5. 树

- 组件目录（<https://cpui.io/zh-cn/components/>）列有"树"，README 数据组件表为"列表、表格、树"。
- 典型数据模型：

```rust
struct Node {
    id: u64,
    label: String,
    children: Vec<Node>,
    expanded: bool, // 或由应用持有 HashSet<u64>
}
```

- 节点递归声明，展开箭头/缩进由树组件提供；节点身份用 `id`，避免展开状态错位。
- 精确构造方法（如 `ui.tree(..)`、节点 builder、选择绑定）以 rustdoc 与 `catalog.rs` 为准（#3）。

### 6. 重排与拖放

#### 6.1 简单重排：内置 `reorderable`

```rust
ui.reorderable(&mut self.items, |item| item.id)
    .row()
    .gap(8)
    .w_fill()
    .show(|ui, item| {
        ui.text_input(&mut item.title);
    });
```

> 注：上例闭包形态为示意；`reorderable(&mut [T], key)` 的精确参数与子项闭包以 rustdoc 为准（#3）。官方明确其支持拖动与 Alt+方向键键盘移动。

#### 6.2 自定义载荷拖放（指南原例）

```rust
let mut moved = None;
ui.row().gap(4).children(|ui| {
    for (i, title) in tabs.iter().enumerate() {
        let tab = ui.key(title, |ui| ui.button(title).ghost().response());
        ui.drag_source(&tab, || i);
        if let Some(from) = ui.drop_target::<usize>(&tab).drop() {
            moved = Some((from, i));
        }
    }
});
if let Some((from, to)) = moved {
    let tab = tabs.remove(from);
    tabs.insert(to, tab);
}
```

API 行为（指南原文要点）：

- 开始拖动：按住主键移动数像素，或触屏长按；Esc 取消。
- `ui.drag_preview(..)`：自定义指针旁预览。
- 自动滚动：拖到滚动区域边缘时触发。
- 窗口边界：放置只落在拖动开始窗口内的目标；窗口外放下用 `ui.take_dropped_outside::<T>()` 消费载荷。
- 数据修改延迟到事件循环末尾统一执行（记录 `moved`，循环后 `remove/insert`），避免遍历中可变借用。

#### 6.3 与 OS 拖放的区别

| 来源 | 入口 | 典型用途 |
|---|---|---|
| 应用内组件 | `drag_source` / `drop_target::<T>` / `take_dropped_outside` | 排序、标签拖出、看板 |
| 操作系统（文件管理器等） | 窗口/应用级拖放事件（桌面集成） | 打开文件、导入 |

OS 文件拖入的事件类型与窗口配置见 [windows-desktop 参考](./windows-desktop.md)；Linux 桌面集成仍有一项真实环境实测待办，见 [doc-sources.md](./doc-sources.md) 第 3 节。

### 7. 性能清单

- 长列表必须虚拟化（`ui.list`/`table`），不要为每行创建持久对象——CPUI 本就没有组件对象，主要风险是闭包内重计算与大量文字整形。
- 过滤/排序结果缓存为索引向量，仅在 query/数据变化时重算。
- 行高尽量固定；`estimated_row_height` 会带来近似滚动与额外测量。
- release 构建测量（官方 release profile 开启 fat LTO、`codegen-units=1`、`panic=abort`、strip）；debug 下交互慢不代表框架性能。
- 官方参考数字（特定硬件/开发版，勿当作通用基准）：完整绘制 800×600 约 0.1 ms；滚动十万行列表约 0.2 ms/帧；空闲窗口内存约 28 MB。复测方法见 [delivery 性能与质量参考](./delivery.md)。

### 8. 参考

- 官方入门指南：<https://cpui.io/zh-cn/guides/guide/>（§6 列表和标识）
- 布局指南滚动章节：<https://cpui.io/zh-cn/guides/layout/>
- 组件目录：<https://cpui.io/zh-cn/components/>
- 上游示例：`list.rs`、`catalog.rs`、`gallery.rs`
