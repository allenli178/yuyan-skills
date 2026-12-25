# 列表、表格、树与拖放模板

> 属于 [cpui-data-collections](../SKILL.md)。模板整理自入门指南第 5–6 节、中文 README 组件表与布局指南滚动章节（0.4.3，2026-12-25 核对）。

> ⚠️ 待核实：表格的**排序与多选**具体 API（排序列状态、列点击回调、多选绑定类型）、`tree` 组件的构造参数与节点类型、`row_key` 与 `drag_source`/`drop_target` 的完整泛型签名尚未逐一对照 0.4.3 rustdoc；README 仅明确"表格支持排序与多选、组件含树"。实现这些能力时以 `cargo doc -p cpui` 与上游 `catalog.rs`/`list.rs` 示例为准，登记见 [doc-sources.md](../../../references/doc-sources.md) 第 3 节 #3。

## 1. 身份规则与 key 用法

| 场景 | 写法 |
|---|---|
| 普通容器内的动态条目 | `ui.key(item.id, \|ui\| { /* 子树 */ })` |
| 虚拟列表行身份 | `.row_key(\|row\| data[row].id)`（方法名以 rustdoc 为准） |
| 描述列表动态条目 | `list.key(id, \|list\| { .. })` |
| 浮动面板置顶 | 给每个面板套 `ui.key`，把 `pressed()` 为真者移到列表末尾 |
| 标签/按钮作为拖放目标 | `let resp = ui.key(title, \|ui\| ui.button(title).response());` |

标识由"种类 + 同级同类位置"推导；条件渲染一段文字不会改变后续输入框身份，但**增删和重排会**，这是必须用 key 的唯一判据。

## 2. 虚拟列表三种高度模式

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

## 3. 筛选视图模型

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
- 超大数据集（十万级以上字符串过滤）放后台线程，结果通过 `mpsc + Waker` 回投（见 [app-lifecycle.md](../../app-fundamentals/references/app-lifecycle.md)）。

## 4. 表格模板

### 4.1 只读多列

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

### 4.2 单选 + 借用冲突处理

```rust
let mut selected = self.selected; // Option<usize>，Copy
let columns = [TableColumn::new("名称")];
ui.table(&columns, self.names.len())
    .selected(&mut selected)
    .show(|row, i| row.text(&self.names[i]));
self.selected = selected;
```

### 4.3 排序与多选（能力已确认，API 待核对）

中文 README 第 37 行明确："40+ UI 组件，包括支持排序与多选的表格、树、虚拟列表……"。实现时按以下顺序找权威签名：

1. `cargo doc -p cpui --open`，搜 `Table`/`TableColumn`/`TableResponse`。
2. 上游 `crates/cpui/examples/catalog.rs`（组件目录，每组件一行）与 `gallery.rs`（全组件自适应页面）。
3. 仓库 `CHANGELOG.md` 中 `table` 相关的 Added/Changed 条目。

在核对前，技能回答应给出能力说明与查找路径，不编造 `.sort_by(..)` 之类未经证实的方法名。

## 5. 树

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

## 6. 重排与拖放

### 6.1 简单重排：内置 `reorderable`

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

### 6.2 自定义载荷拖放（指南原例）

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

### 6.3 与 OS 拖放的区别

| 来源 | 入口 | 典型用途 |
|---|---|---|
| 应用内组件 | `drag_source` / `drop_target::<T>` / `take_dropped_outside` | 排序、标签拖出、看板 |
| 操作系统（文件管理器等） | 窗口/应用级拖放事件（桌面集成） | 打开文件、导入 |

OS 文件拖入的事件类型与窗口配置见 [windows-desktop 参考](../../windows-desktop/references/desktop-integration.md)（含待核实 #5）。

## 7. 性能清单

- 长列表必须虚拟化（`ui.list`/`table`），不要为每行创建持久对象——CPUI 本就没有组件对象，主要风险是闭包内重计算与大量文字整形。
- 过滤/排序结果缓存为索引向量，仅在 query/数据变化时重算。
- 行高尽量固定；`estimated_row_height` 会带来近似滚动与额外测量。
- release 构建测量（官方 release profile 开启 fat LTO、`codegen-units=1`、`panic=abort`、strip）；debug 下交互慢不代表框架性能。
- 官方参考数字（特定硬件/开发版，勿当作通用基准）：完整绘制 800×600 约 0.1 ms；滚动十万行列表约 0.2 ms/帧；空闲窗口内存约 28 MB。复测方法见 [delivery 性能与质量参考](../../delivery/references/packaging-and-quality.md)。

## 8. 参考

- 官方入门指南：<https://cpui.io/zh-cn/guides/guide/>（§6 列表和标识）
- 布局指南滚动章节：<https://cpui.io/zh-cn/guides/layout/>
- 组件目录：<https://cpui.io/zh-cn/components/>
- 上游示例：`list.rs`、`catalog.rs`、`gallery.rs`
