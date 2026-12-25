# CPUI 核心概念与帧模型

> 所属技能：[cpui](../SKILL.md)（单一技能结构；本文为主题参考文档）。本文件解释跨所有主题参考共用的心智模型；具体组件 API 见各主题参考。内容依据官方入门指南与设计页（0.4.3，2026-12-25 核对）。

## 1. 应用 = 状态 + 一个 `ui` 函数

CPUI 应用是一个实现 `App` trait 的类型：字段保存应用数据，`ui(&mut self, ui: &mut Ui<'_>)` 每帧描述完整界面。入口 `cpui::run` 打开窗口并运行到窗口关闭：

```rust
use cpui::{App, Options, Ui};

#[derive(Default)]
struct Counter {
    count: u32,
}

impl App for Counter {
    fn ui(&mut self, ui: &mut Ui<'_>) {
        ui.column().p(24).gap(12).children(|ui| {
            ui.heading(format_args!("已点击 {} 次", self.count));
            if ui.button("加一").primary().clicked() {
                self.count += 1;
            }
        });
    }
}

fn main() -> Result<(), cpui::Error> {
    cpui::run(Options::new("计数器").size(360, 200), Counter::default())
}
```

- `Options` 设置标题、大小、最小尺寸、图标、深浅色与字体；也可用 `Options::default()`（README 示例）。
- 返回 `Result<(), cpui::Error>`；`cpui::Error` 是框架入口的错误类型（如字体/平台初始化失败），应用自身错误可用 `fn main() -> anyhow::Result<()>` 等方式衔接。

## 2. 立即模式：界面是状态的函数

CPUI **没有需要创建、保存和销毁的组件对象**。每次调用 `ui` 都重新描述完整界面，框架负责布局、命中、焦点、无障碍节点与差异重绘。这与保留模式（持久化 widget 树 + 命令式修改）和带响应式运行时的框架都不同：

- 不持有按钮/输入框对象，不做 `button.set_text(...)` 式同步；界面文本直接来自 `self` 字段。
- 组件在"写下它的那一行"通过返回值报告本帧交互结果（`clicked()`、`changed()` 等），事件处理就是普通的 `if` 块。
- 框架仍管理**界面瞬态状态**：展开/收起、弹出层开关、滚动位置、键盘焦点、悬停与动画进度——这些不需要应用建字段；需要外部控制时通过键（key）或链式设置声明。

## 3. 三条更新规则（必须遵守）

1. **状态归应用所有。** 输入框文字、开关状态、选中值都是应用结构体字段，以 `&mut` 传给组件；组件在返回前写入新值，下一帧显示。
2. **只在需要时绘制。** 仅在收到输入、窗口尺寸变化、过渡动画进行中、延时提示到期时运行 `ui`；空闲窗口不绘制、不占 CPU。
   - 持续动画：`ui.request_repaint()` 请求下一帧。
   - 延时再画一帧（如时钟）：`ui.request_repaint_after(Duration::from_millis(…))`。
   - 后台线程唤醒：用 `Waker`（见 [app-fundamentals](./app-fundamentals.md) 与 [windows-desktop](./windows-desktop.md)）。
3. **一帧内 `ui` 可能运行两次。** 若本帧处理了输入或布局变化，框架会在呈现前再运行一次 `ui`，保证画面与最新状态一致。**交互结果只在第一次运行时返回**，因此 `if ui.button(…).clicked() { … }` 中的代码只执行一次；但 `ui` 中的其他代码可能执行两次：
   - 不要在 `ui` 闭包里做与交互无关的计数、累加、发请求、写文件等副作用；这类工作放到事件 `if` 块、后台线程或 `App` 的生命周期方法中。
   - 渲染描述本身应是幂等的。

## 4. 一帧的生命周期

依据设计页，一帧是窗口的一次更新：

1. 应用在 `ui` 中描述界面；组件的位置与尺寸先取自**上一帧**的布局（因此 `response.rect()` 是上一帧结果）。
2. 整个界面描述完毕后，框架计算本帧布局（测量 → 分配 → 对齐 → 滚动/溢出处理）。
3. 若输入、动作或布局改变了状态，同一帧内**重新构建界面直到稳定**（可能多次调用 `ui`，但交互结果只在首次返回）。
4. 每个节点的绘制结果与上一帧比较，只重绘有差异的区域；大面积重绘分摊到多个线程。
5. 稳定帧不分配堆内存：构建器位于栈上，文字写入复用缓冲区。

推论：

- 不要依赖"本帧刚创建的组件立刻能读到最终 `rect()`"；需要几何信息做命中/自绘时，用上一帧布局或 `custom_area` 提供的当前布局信息（v0.4.3 源码复核见 [doc-sources.md](./doc-sources.md) 2.5 节 #3/#6）。
- 状态变化后无需手动"刷新控件"，修改 `self` 字段即可，框架会在下次构建时反映。

## 5. 组件声明语法与借用规则

每个组件都是 `ui` 上的一个方法，后接链式配置，读取结果或语句结束时被放入界面：

```rust
ui.text("名称").muted();
ui.text_input(name).placeholder("未命名");

let save = ui.button("保存").icon(IconName::Check).primary();
if save.disabled(name.is_empty()).clicked() {
    *saved = true;
}

ui.button("帮助").ghost().tooltip("打开使用手册");
```

关键规则：

- builder 在"放入界面"前一直借用 `ui`，所以**声明应在一条语句内完成**；需要稍后读取结果时用 `let resp = ui.….response();` 先放入并取得 `Response`。
- 只做声明的闭包必须是语句块：`|ui| { ui.text("…"); }`；闭包不能返回借用自身参数的组件。`match` 各分支声明不同组件时同理，分支体用语句块。
- 所有接受文字的位置都可用 `format_args!`（零分配格式化）；文字在创建组件时复制，不借用 `self` 字符串。
- 样式方法在容器、控件与 `Style` 上同名同义：长度是逻辑像素数（不是刻度档位），例如 `.p(24)`、`.gap(12)`、`.w(200)`。

## 6. `Response`：交互结果词汇表

| 方法 | 含义 |
|---|---|
| `clicked()` | 本帧完成点击；或组件有焦点时按下空格/回车 |
| `double_clicked()` | 本帧点击是双击 |
| `clicks()` | 连续点击序号（三击为 3），无点击为 0 |
| `secondary_clicked()` | 右键按下（触屏为长按） |
| `middle_clicked()` | 中键在组件上按下并松开 |
| `hovered()` / `pressed()` | 指针悬停（触摸不算悬停）/ 主键保持按下或手指停留；`pressed` 仅在 `Response` 上 |
| `changed()` | 组件值本帧发生变化（输入框、复选框、滑块等） |
| `submitted()` | 单行输入框按回车 |
| `lost_focus()` | 键盘焦点本帧离开组件——适合此时校验或保存 |
| `released()` | 始于该组件的按下在本帧结束，无论指针位置（如拖滑块后松手） |
| `response()` | 放入组件并返回 `Response`，用于多项结果或 `rect()` |

## 7. 身份模型：位置身份与显式 key

- 默认情况下，组件身份由**父组件 + 组件种类 + 同类兄弟序号**决定。因此按条件显示的一段文字不会改变其后兄弟组件的身份（序号按同类计数，具体推导规则以版本策略页"身份推导属兼容承诺"为准）。
- 当列表条目会**增加、删除、重排**时，位置序号会错位，导致输入焦点、展开状态、动画串到别的数据上。此时必须用稳定键：

```rust
// 虚拟列表：行数 + 行内容闭包；行会增删/重排时用 row_key 绑定数据 id
ui.list(self.items.len())
    .row_height(28)
    .row_key(|row| self.items[row].id)   // K: Hash
    .show(|ui, row| {
        ui.text(&self.items[row].title);
    });

// 普通容器中的动态条目：用 ui.key 给整棵子树稳定作用域
ui.key(item.id, |ui| { /* 该条目整棵子树 */ });
```

- 键可以是任意实现 `Hash` 的类型（常见为整数、字符串或唯一 ID 枚举）；v0.4.3 rustdoc 签名为 [`Ui::key<R>(&mut self, key: impl Hash, f: impl FnOnce(&mut Ui<'a>) -> R) -> R`](https://docs.rs/cpui/0.4.3/cpui/struct.Ui.html#method.key) 与 [`List::row_key<K: Hash>(self, key: impl Fn(usize) -> K) -> KeyedList<'u, 'a>`](https://docs.rs/cpui/0.4.3/cpui/struct.List.html#method.row_key)（核对记录见 doc-sources 2.5 #3）。
- 框架内建的 `reorderable(&mut [T], key)`、描述列表的 [`DescriptionListUi::key(id, …)`](https://docs.rs/cpui/0.4.3/cpui/struct.DescriptionListUi.html#method.key) 等也遵循同一身份规则；注意虚拟列表没有 `list.key(..)` 方法，行身份走 `row_key`（rustdoc 的 `List` 页可直接验证该方法归属）。

## 8. 状态边界：应用状态 vs 界面状态 vs 系统状态

| 状态种类 | 持有者 | 例子 | 处理方式 |
|---|---|---|---|
| 应用/领域数据 | 应用结构体字段 | 文档内容、列表数据、表单值、设置 | `&mut` 绑定给组件；后台线程通过通道 + `Waker` 回投 |
| 界面瞬态 | 框架 | 按钮悬停/按下、弹层开关、滚动偏移、焦点、动画进度、文本编辑的光标选择 | 默认交给框架；需要外部控制时用键、`open_dialog(key)`、`scroll_to`、`autofocus` 等声明式入口 |
| 系统/宿主状态 | 操作系统 | 窗口、剪贴板、文件对话框、通知、托盘、输入法、无障碍树 | 通过 `cpui`/`cpui-desktop`/`cpui-notify` 的宿主 API 访问，见 windows-desktop 主题参考 |

CPUI **不提供**全局状态管理/响应式运行时（设计页明确为非目标）。跨组件共享数据时，把状态放在共同祖先的 `App` 结构体，通过方法参数或 `&mut` 向下传递；大型应用可自行引入普通 Rust 状态模块（store、reducer 等），但 UI 层仍是每帧从状态重建。

## 9. 六条接口设计原则（解释 API 为什么这样设计）

来自官方设计页，读懂后更容易推断未见过的组件用法：

1. **元素只有一种写法**：每个元素都以 `ui.xxx(…)` 开始，链式配置，最后查询结果或传入子元素闭包。
2. **样式只有一套词汇**：容器、控件与 `Style` 值的方法同名；长度是逻辑像素。
3. **应用数据由应用持有，界面状态由框架管理**：值通过 `&mut` 绑定；展开、弹出、滚动、焦点由框架记录，也可用键从外部开关。
4. **事件以返回值表示，不使用回调**：没有 `on_click(|…|)`，只有 `if ui.button(…).clicked()`。
5. **默认值覆盖常见情况**：行内元素默认竖直居中，输入框默认占满可用宽度，常见布局无需额外设置。
6. **语法不占内存**：构建器在栈上，不增加每帧分配。

## 10. 常见心智误区

| 误区 | 正确做法 |
|---|---|
| 想把 `ui.button(..)` 存成"按钮对象"以后改文字 | 不存组件；文字来自 `self` 字段，改字段后下一帧自动更新；需要 `Response` 时存 `.response()` |
| 在 `ui` 闭包中直接累加计数器/发网络请求 | 只在 `clicked()` 等事件 `if` 块中处理一次性副作用；可能双跑的描述代码保持幂等 |
| 后台线程直接调用 `ui`/组件方法 | 线程只做计算并通过 `mpsc` 等通道发消息，用 `Waker` 唤醒 UI，在 `update`/`ui` 中排空 |
| 列表增删后输入框/焦点错位 | 给每条数据稳定键：普通子树用 `ui.key(id, …)`，虚拟列表用 `.row_key(\|row\| id)` |
| 用命令式代码手动打开/关闭所有弹层 | 弹层开关默认由框架管理（点击触发、Esc/遮罩关闭）；对话框等用应用持有的键声明式控制 |
| 期望组件立即读到本帧最终坐标 | 布局在描述完成后计算；`response.rect()` 反映上一帧，自绘几何用 `custom_area`/Painter 提供的信息 |
| 在 `match` 分支返回借用 `ui` 的不同 builder | 分支体使用语句块，在块内完成组件声明与结果读取 |
| 把 CPUI 当 Web 框架或 GPU UI 框架 | 它是原生 CPU 渲染桌面框架；WASM 非正式目标，GPU 子图层在路线图 |

## 11. 延伸阅读

- 入门指南（中文）：<https://cpui.io/zh-cn/guides/guide/>
- 设计页（中文）：<https://cpui.io/zh-cn/guides/design/>
- 布局规则：[layout 主题参考](./layout.md) 与 <https://cpui.io/zh-cn/guides/layout/>
- 组件速查：[widgets-forms 主题参考](./widgets-forms.md)
- 版本/生态事实：[ecosystem-and-versioning.md](./ecosystem-and-versioning.md)
