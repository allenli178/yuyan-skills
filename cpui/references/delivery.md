# 打包分发、发布与性能（delivery）

> 所属技能：[cpui](../SKILL.md)（单一技能结构；本文为主题参考文档）

## 1. 目标

把 CPUI 应用从 `cargo run` 带到可分发产物（桌面三平台 + 移动两平台），建立发布前检查清单，并在出现性能/体积问题时按官方测量方法定位。CPUI 框架本身不负责打包与自动更新。

## 2. 适用 / 不适用

- 适用：release profile 瘦身、Windows 去控制台、图标准备、cargo-packager 配置、签名公证、Linux 运行时依赖与 glibc 基线、iOS/Android 工程要点、许可清单、性能预算与 trace。
- 不适用：应用内业务逻辑设计；OS 集成 API 细节（见 [windows-desktop](./windows-desktop.md)）。

## 3. 动手前先确认

1. 目标平台与产物格式：macOS `.app/.dmg`、Windows NSIS `.exe`/WiX `.msi`、Linux `.deb/.AppImage/.pacman`、iOS IPA/TestFlight、Android APK/AAB。
2. 标识符：反向域名 `identifier`/`applicationId`/Bundle ID 发布后不可更改；macOS 公证需要付费 Apple 开发者账号。
3. 构建机基线：Linux 发布产物必须在 glibc ≤ 目标基线（CPUI 支持 glibc 2.28）的环境构建。

## 4. 工作流

### 4.1 发布构建准备

```toml
# Cargo.toml
[profile.release]
lto = "fat"
codegen-units = 1
strip = true
panic = "abort"   # 可选；需要捕获 panic 时去掉
```

- 官方示例：该配置下 `hello` 小于 2 MB（性能页另一测量口径为 2.97 MB，测量条件不同，引用时注明来源）。
- Windows 在 `main.rs` 开头加 `#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]`：release 无控制台，debug 保留。
- 图标两类：应用图标（安装包资源，≥512×512 PNG，生成 `.icns`/`.ico`，Linux 另列 128/256/512 PNG）；窗口图标（`Options::icon(Bitmap::from_png(..))`，损坏时回退默认，不阻断启动；macOS 无窗口图标）。

### 4.2 cargo-packager（桌面）

安装：`cargo install cargo-packager --locked`。配置位于 `[package.metadata.packager]` 或 `Packager.toml`，关键字段：

- `product-name`、`identifier`（反写域名，macOS 权限/偏好按它保存，**发布后勿改**）、`description`、`long-description`、`authors`、`category`、`icons`；
- `before-packaging-command = "cargo build --release -p <bin>"`（不配置则不会构建）；
- `macos.minimum-system-version = "13.0"`；
- `deb.package-name`（apt 包名）与 `deb.depends`：`libx11-6`、`libx11-xcb1`、`libxcb1`、`libxkbcommon0`、`libxkbcommon-x11-0`、`libwayland-client0`、`fontconfig`。

命令：

```bash
cargo packager --release -p dirsize                    # 当前平台默认格式
cargo packager --release -p dirsize --formats dmg      # 指定格式
cargo packager --release -p dirsize --formats app,dmg
```

产物输出到 `target/release/`（指定 `--target` 时为 `target/<triple>/release/`），`--out-dir` 可改目录。各平台安装包通常在对应 OS 上构建，可用三平台 CI 一次出齐。

### 4.3 macOS 签名与公证

1. Apple Developer 账号创建 Developer ID Application 证书并装入登录钥匙串；`security find-identity -v -p codesigning` 查看名称。
2. 配置 `macos.signing-identity = "Developer ID Application: Name (TEAMID)"`；cargo-packager 自动用 Hardened Runtime 签名、提交公证并附加票据。
3. 公证凭据三选一：`APPLE_KEYCHAIN_PROFILE`（`xcrun notarytool store-credentials`）；CI 推荐 `APPLE_API_KEY` + `APPLE_API_ISSUER` + `APPLE_API_KEY_PATH`；或 `APPLE_ID` + `APPLE_PASSWORD`（App 专用密码）+ `APPLE_TEAM_ID`。
4. CI 钥匙串：证书导出 `.p12` → base64 存 `APPLE_CERTIFICATE`，密码存 `APPLE_CERTIFICATE_PASSWORD`。
5. 验证：`spctl --assess --type execute --verbose DirSize.app` 应输出 `source=Notarized Developer ID`。
6. CPUI 自身不需要 entitlements；应用使用受保护资源（网络/摄像头等）时另配 entitlements 文件。
7. 双架构：分别 `--target aarch64-apple-darwin` / `x86_64-apple-darwin` 打包，或打包前 `lipo` 合并。

### 4.4 Windows

- `--formats nsis` 出 `.exe`（默认按当前用户安装、无需管理员）；`--formats wix` 出 `.msi`（企业组策略部署常用）。
- 签名配置：`windows.certificate-thumbprint`（证书存储 SHA-1）+ `digest-algorithm = "sha256"` + `timestamp-url`；云/硬件令牌证书用 `sign-command = "provider-sign-tool sign --file %1"`。
- 未签名有 SmartScreen 警告；新证书即使签名也需积累下载信誉。
- 可选：`Options::skip_taskbar` 等窗口行为见 [windows-desktop](./windows-desktop.md)。

### 4.5 Linux

- 格式：`deb`（Debian/Ubuntu）、`appimage`（单文件多发行版；打包其他库但不含 glibc）、`pacman`（Arch）。
- 链接特性：可执行文件只直接链接 libc，窗口库运行时 `dlopen`；精简系统通过 `depends` 补装。
- 可选运行时依赖（建议在下载页说明而非强制依赖）：`xdg-desktop-portal`（文件对话框首选）→ `zenity`/`kdialog` 兜底，均无时 `file_dialog_outcome` 报不可显示；CJK 文字需 `fonts-noto-cjk` 等字体。
- **glibc 基线 2.28**：在 Debian 10 / AlmaLinux 8 或同等容器构建；`rust:latest`（Debian 13）产物要求 glibc 2.39，无法在 Debian 12/Ubuntu 22.04 启动。
- 检查产物要求：`objdump -T target/release/<bin> | grep -o 'GLIBC_[0-9.]*' | sort -uV | tail -1`。

### 4.6 iOS（实验性，cargo-packager 不适用）

- 工具：Xcode、XcodeGen（`brew install xcodegen`）、targets `aarch64-apple-ios` + `aarch64-apple-ios-sim`（Intel Mac 模拟器加 `x86_64-apple-ios`）。
- crate 设 `[lib] crate-type = ["staticlib"]`，导出 `#[unsafe(no_mangle)] extern "C" fn xxx_main()` 内调 `cpui::run`；跨平台时放 `lib.rs` 并 `#[cfg(target_os = "ios")]`。
- 工程三件套：`project.yml`（XcodeGen 描述，含 `OTHER_LDFLAGS` 系统框架列表，可用 `cargo rustc --lib --target aarch64-apple-ios -- --print native-static-libs` 生成）、`main.c`（唯一 C 代码，调用入口函数）、`build-rust.sh`（按 Xcode 平台/架构构建合并静态库；需关闭 `ENABLE_USER_SCRIPT_SANDBOXING`）。
- 必须设 `UILaunchScreen`，否则黑边兼容模式；部署目标 16.0。
- 命令行：`xcodegen generate` → `xcodebuild ... -sdk iphonesimulator` → `simctl install/launch`；`.xcodeproj` 不入库，`project.yml` 才是源。
- 真机需开发者团队与开发者模式；App Store/TestFlight 用 Archive 上传，每次递增 `CFBundleVersion`。
- 平台限制：窗口全屏，`Options::size/position/min/max/always_on_top/icon` 不生效；安全区适配；剪贴板读取（`clipboard_text/image`）触发系统授权，系统编辑菜单粘贴除外。
- 参考工程：仓库 `tools/mobile-gallery/ios`。

### 4.7 Android（实验性）

- 工具：SDK 组件 `platforms;android-36`、`build-tools;36.1.0`、`ndk;28.2.13676358`、JDK 17+、`cargo install cargo-ndk`、target `aarch64-linux-android`（模拟器加 `x86_64-linux-android`）。
- crate 设 `crate-type = ["cdylib"]`，入口 `#[unsafe(no_mangle)] fn android_main(android: AndroidApp)` 调 `cpui::run(android, Options::new(..), App)`。
- Gradle 工程关键值：`applicationId`（发布后勿改）、`minSdk = 26`（Android 8）、`targetSdk = 36`、`versionCode` 每次必增、`versionName`；ABI 列表在 `gradle.properties` 的 `cpui.abis`；构建任务跑 `cargo ndk --target arm64-v8a --platform 26 ...`。
- 必须使用 `dev.cpui.CpuiActivity`（源码随 crate 在 `android/java/`，Gradle 经 `cargo metadata` 引入）：只有它支持 IME 组字（拼音）与返回键关闭弹层；原生 `NativeActivity` 只能收按键。
- Manifest 要点：`configChanges` 覆盖旋转/键盘/深色/density（CPUI 自处理不重建）、`windowSoftInputMode="adjustResize"`、`android.app.lib_name` 去掉 `lib` 前缀与 `.so` 后缀、`extractNativeLibs="false"`（16KB 对齐，NDK r28 满足）。
- 调试：`./gradlew installDebug` + `adb shell am start -n <id>/dev.cpui.CpuiActivity`；发布签名 `keytool` 生成 `release.jks`，凭据放不入库的 `keystore.properties`；`assembleRelease` 出 APK，`bundleRelease` 出 Google Play 必需的 AAB。
- 平台限制：全屏、Options 窗口参数不生效；进后台释放窗口与渲染器但保留状态；`show_file_dialog` 暂无结果。
- 参考工程：`tools/mobile-gallery/android`。

### 4.8 许可与更新

- 用 cargo-about 生成第三方许可（CPUI 依赖为 MIT/Apache-2.0/BSD/Zlib/Unicode-3.0 等宽松许可；内嵌字体多为 OFL）：

```bash
cargo install --locked cargo-about --features cli
cargo about init
cargo about generate about.hbs > THIRD-PARTY-LICENSES.html
```

- 随安装包或「关于」窗口分发；CPUI 不做原地更新，可使用 cargo-packager 的 updater 库。

### 4.9 发布前检查清单

1. 版本号：`Cargo.toml version`（桌面安装包/`.app`/安装程序均取此）；Android `versionCode/versionName`；iOS `CFBundleShortVersionString/CFBundleVersion`。
2. 在干净 VM/机器从启动器（非终端）安装启动；macOS 经浏览器下载 dmg 保留隔离标记以触发公证。
3. 各平台走查：图标、文件对话框、剪贴板、通知、托盘/单实例（如使用）、深/浅主题、输入法（中文）。
4. 许可清单与图标/字体许可齐备；卸载/安装升级路径验证。
5. Linux 在 glibc 2.28 基线构建并在 Debian 12/Ubuntu 22.04 等目标验证。

### 4.10 性能方法

- 官方预算与测量口径（M4 Pro/24GB/macOS 27/release/2×，2026-12）：空闲帧 p95 0.002ms、典型整帧 0.093ms、十万行列表滚动 0.202ms；空闲内存 28MB（预算 ≤30）、`run` 到窗口出现 52–69ms（≤100）、hello 二进制 2.97MB（≤3.0）。**数字带硬件/版本条件，不可直接当作当前版本基准**；`cpui-bench` 路径与 `CPUI_TRACE` 字段已对照 v0.4.3 源码核实，见 [doc-sources.md](./doc-sources.md) 2.5 节 #7。
- 大型界面原则：只声明可见的（`ui.list`/`table`/`tree` 虚拟化；`ui.scroll` 仅适合几十项；不等高用 `estimated_row_height`，行会移动用 `row_key`）；慢工作移出 `ui`（排序过滤在数据变化时做，超帧任务走线程 + `Waker`）；文字用 `format_args!` 避免每帧 `format!` 分配；图片只解码一次；动画结束停止 `request_repaint`，时钟类用 `request_repaint_after`；阴影省着用（带阴影卡片滚动约 1.7× 成本）。
- 诊断：`CPUI_TRACE=1` 输出窗口事件与每帧到 stderr（空闲无输出）；`ui.profile_frames(true)` 分输入/布局/绘制计时，`ui.frame_times()` 取最近 120 帧，`ui.frame_trace()` 导出 JSON；测试中可用 cpui-test 计时。
- 版本升级：0.x 次版本可能有 Breaking，先读上游 CHANGELOG 的 Added/Changed/Deprecated/Removed/Fixed 与迁移说明，按 [ecosystem-and-versioning.md](./ecosystem-and-versioning.md) 的版本策略执行。

## 5. 常见问题

- **Linux 包在新系统能跑、旧系统报 GLIBC_2.xx not found**：构建机太新，换到 glibc 2.28 基线容器重新打包。
- **Windows 双击 exe 弹黑控制台**：加 `windows_subsystem = "windows"`（仅 release 生效）。
- **macOS 提示已损坏/无法验证开发者**：未签名公证或 dmg 未经浏览器下载；按 4.3 完成公证并用 `spctl` 验证。
- **Android 中文无法组词/返回键直接退出**：Activity 不是 `dev.cpui.CpuiActivity`，按 4.7 修正清单与源码接入。
- **iOS 剪贴板读取弹授权**：系统行为；仅在用户操作时读取，或引导使用系统编辑菜单。
- **界面越用越卡、CPU 不空**：检查是否每帧 `format!`/解码图片/持续 `request_repaint`，用 `CPUI_TRACE` 与 `profile_frames` 定位多余重绘。

## 6. 参考

- 完整配置与命令、性能预算表：[references/delivery.md](#deep-reference)
- 官方指南：[打包与分发](https://cpui.io/zh-cn/guides/distribution/)、[性能](https://cpui.io/zh-cn/guides/performance/)、[版本策略](https://cpui.io/zh-cn/guides/versioning/)

---

<a id="deep-reference"></a>
## 附录：打包分发与性能质量参考

### 1. 发布构建

```toml
[profile.release]
lto = "fat"
codegen-units = 1
strip = true
panic = "abort"   # 可选：需捕获 panic 时删除
```

- 官方称该配置下 `hello` 示例小于 2 MB；性能页在另一测量口径（M4 Pro、release、2×）记录 hello 可执行文件 2.97 MB、预算 ≤3.0 MB，引用时注意口径差异。
- Windows 去控制台：`#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]` 置于 `main.rs` 顶部；debug 构建保留控制台。
- 图标：
  - 应用图标：≥512×512 正方形 PNG → macOS `.icns`（`sips` 生成 iconset + `iconutil -c icns`）、Windows `.ico`；Linux 包还需 128/256/512 PNG（图标主题无 1024 目录）。
  - 窗口图标：`Options::icon(Bitmap::from_png(include_bytes!("../icons/window.png"))?)`；解码失败应回退默认图标，不阻断启动；macOS 不显示窗口图标。

### 2. cargo-packager 完整配置样例

```toml
# Cargo.toml（或独立 Packager.toml）
[package.metadata.packager]
product-name = "DirSize"
identifier = "dev.example.dirsize"
description = "See which folders take up disk space."
long-description = """
DirSize scans a folder in the background and lists what each item inside takes up, largest
first. Open a folder to look inside it, or reveal an item in the file manager."""
authors = ["Example"]
category = "Utility"
icons = [
  "icons/128x128.png", "icons/256x256.png", "icons/512x512.png", "icons/icon.png",
  "icons/icon.icns", "icons/icon.ico",
]
before-packaging-command = "cargo build --release -p dirsize"

[package.metadata.packager.macos]
minimum-system-version = "13.0"

[package.metadata.packager.deb]
package-name = "dirsize"
depends = [
  "libx11-6", "libx11-xcb1", "libxcb1", "libxkbcommon0", "libxkbcommon-x11-0",
  "libwayland-client0", "fontconfig",
]
```

- 安装：`cargo install cargo-packager --locked`。
- `identifier` 为反写域名，macOS 据此保存权限与偏好，**发布后不要更改**。
- 版本默认取包 `version`，可用字段覆盖；`before-packaging-command` 缺省时不构建。
- `deb.package-name` 为 apt 包名，省略时取 product-name 的短横线形式（可能与可执行文件名不同）。
- 构建命令：

```bash
cargo packager --release -p dirsize
cargo packager --release -p dirsize --formats dmg
cargo packager --release -p dirsize --formats app,dmg
```

- 输出：默认 `target/release/`；指定 `--target` 时 `target/<triple>/release/`；`--out-dir` 改输出目录。
- 官方实测（macOS 配置）：`DirSize.app` 2.2 MB、`DirSize_0.1.0_aarch64.dmg` 1.2 MB（dmg 含应用、Applications 链接与卷图标）。
- 平台构建惯例：dmg 在 macOS、msi/exe 在 Windows、deb/AppImage 在 Linux；三平台 CI 可一次出齐。

### 3. macOS 签名与公证

```toml
[package.metadata.packager.macos]
minimum-system-version = "13.0"
signing-identity = "Developer ID Application: Example Ltd (TEAMID1234)"
```

- 证书：Apple Developer 账号 → Developer ID Application → 装入登录钥匙串；`security find-identity -v -p codesigning` 核对名称。
- 公证凭据（三选一）：
  1. `APPLE_KEYCHAIN_PROFILE`：`xcrun notarytool store-credentials` 保存的配置（本地推荐）；
  2. `APPLE_API_KEY` + `APPLE_API_ISSUER` + `APPLE_API_KEY_PATH`：App Store Connect API 密钥（CI 推荐）；
  3. `APPLE_ID` + `APPLE_PASSWORD`（App 专用密码）+ `APPLE_TEAM_ID`。
- 配置签名身份后，cargo-packager 以 Hardened Runtime 签名、提交公证并附加票据；无凭据时仅签名并跳过公证（有警告）。
- CI 无登录钥匙串：`.p12` base64 → `APPLE_CERTIFICATE`，密码 → `APPLE_CERTIFICATE_PASSWORD`。
- 验证：`spctl --assess --type execute --verbose DirSize.app`，期望 `source=Notarized Developer ID`。
- CPUI 不使用网络/摄像头等受保护资源，默认无需 entitlements；应用自身需要时另配 entitlements 文件。
- 双架构：分别 `--target aarch64-apple-darwin` 与 `x86_64-apple-darwin` 打包，或打包前 `lipo` 合并可执行文件。

### 4. Windows 打包与签名

- `--formats nsis`：NSIS 安装程序 `.exe`，默认当前用户安装、无需管理员。
- `--formats wix`：WiX `.msi`，适合企业组策略部署。

```toml
[package.metadata.packager.windows]
certificate-thumbprint = "A1B2C3D4E5F6..."   # 证书存储中的 SHA-1 摘要
digest-algorithm = "sha256"
timestamp-url = "http://timestamp.digicert.com"

# 证书在云端/硬件令牌时：
# sign-command = "provider-sign-tool sign --file %1"
```

- 时间戳保证证书过期后签名仍有效；`%1` 为待签名文件。
- 未签名安装程序触发 SmartScreen；新证书即使签名也需积累下载信誉。

### 5. Linux 打包、依赖与 glibc

#### 5.1 格式与运行时库

| 库 | 用途 | Debian 包 |
|---|---|---|
| libX11、libX11-xcb、libxcb | X11 窗口 | libx11-6、libx11-xcb1、libxcb1 |
| libxkbcommon、libxkbcommon-x11 | 键盘布局 | libxkbcommon0、libxkbcommon-x11-0 |
| libwayland-client | Wayland 窗口 | libwayland-client0 |
| fc-match（fontconfig） | 查找系统字体 | fontconfig |

- 可执行文件只直接链接 C 运行时；窗口库启动时加载，桌面系统通常已具备。
- 可选依赖（建议下载页说明）：`xdg-desktop-portal`（文件对话框首选）、`zenity`（GNOME 等）/`kdialog`（KDE）兜底；三者皆无时 `ui.file_dialog_outcome` 报告无法显示。
- CJK 文字需要 CJK 字体（如 `fonts-noto-cjk`）。

#### 5.2 glibc 基线

- CPUI 支持 glibc 2.28；产物只能运行在 glibc ≥ 构建环境的系统，因此发布构建应在 Debian 10 / AlmaLinux 8 或同类容器进行。
- AppImage 打包其余库但**不含 glibc**，基线要求相同。
- 检查最高引用版本：

```bash
objdump -T target/release/dirsize | grep -o 'GLIBC_[0-9.]*' | sort -uV | tail -1
```

- 官方反例：`rust:latest`（Debian 13，arm64）容器产物要求 glibc 2.39，无法在 Debian 12 / Ubuntu 22.04 启动；其 deb 样例 `dirsize_0.1.0_arm64.deb` 为 2.7 MB，含 `/usr/bin` 程序、`.desktop` 条目与 hicolor 图标。

### 6. iOS 工程要点

- cargo-packager 不支持 iOS；路径为 Rust `staticlib` + 少量 C 入口 + Xcode 工程；可复制仓库 `tools/mobile-gallery/ios` 改造。
- 工具与目标：Xcode、XcodeGen、`rustup target add aarch64-apple-ios aarch64-apple-ios-sim`（Intel Mac 模拟器另加 `x86_64-apple-ios`）。
- 库配置：

```toml
[lib]
crate-type = ["staticlib"]
```

```rust
#[unsafe(no_mangle)]
extern "C" fn notes_main() {
    if let Err(error) = cpui::run(Options::new("Notes"), Notes) {
        eprintln!("notes: {error}");
    }
}
```

- 工程文件：`ios/project.yml`（XcodeGen）、`ios/main.c`（调用 `notes_main`，唯一非 Rust 代码）、`ios/build-rust.sh`（映射 Xcode 平台/架构到 Rust target 并合并库；`ENABLE_USER_SCRIPT_SANDBOXING: false`）。
- `OTHER_LDFLAGS` 需列出 `-l<app>` 与系统框架（UIKit/Foundation/CoreFoundation/CoreGraphics/CoreText/QuartzCore/IOSurface、`-liconv`）；权威列表由 `cargo rustc --lib --target aarch64-apple-ios -- --print native-static-libs` 生成。
- 必须配置 `UILaunchScreen`，否则以黑边兼容模式运行；部署目标 16.0。
- 常用命令：`xcodegen generate`；`xcodebuild -project Notes.xcodeproj -scheme Notes -configuration Release -sdk iphonesimulator -derivedDataPath build build`；`xcrun simctl install booted <App.app>` 与 `xcrun simctl launch booted <bundle-id>`。
- `.xcodeproj` 不纳入版本控制；真机需设置 DEVELOPMENT_TEAM 并在设备启用开发者模式；上架走 Archive/Organizer，每次上传递增 `CFBundleVersion`。
- 行为差异：窗口始终全屏；`Options::size/position/min_size/max_size/always_on_top/icon` 不生效；内容限制在安全区；系统键盘与 IME；字母键盘联想/自动更正关闭；`clipboard_text()`/`clipboard_image()` 读取会触发 iOS 授权（系统编辑菜单粘贴除外）。

### 7. Android 工程要点

- cargo-packager 不支持 Android；路径为 cargo-ndk 编译 `cdylib` + Gradle 编译 CPUI Java 类并打包；可复制 `tools/mobile-gallery/android`。
- 工具：SDK `platforms;android-36`、`build-tools;36.1.0`、`ndk;28.2.13676358`；JDK 17+；`cargo install cargo-ndk`；`rustup target add aarch64-linux-android`（Intel 模拟器加 `x86_64-linux-android`）。
- 库入口：

```toml
[lib]
crate-type = ["cdylib"]
```

```rust
#[unsafe(no_mangle)]
fn android_main(android: AndroidApp) {
    if let Err(error) = cpui::run(android, Options::new("Notes"), Notes) {
        eprintln!("notes: {error}");
    }
}
```

- Gradle 关键配置（`app/build.gradle.kts`）：`namespace/applicationId = "dev.example.notes"`、`compileSdk = 36`、`ndkVersion = "28.2.13676358"`、`minSdk = 26`、`targetSdk = 36`、`versionCode`（每次必增）、`versionName`；ABI 在 `gradle.properties` 的 `cpui.abis`；Rust 构建任务形如 `cargo ndk --target arm64-v8a --platform 26 --output-dir … build --release`；`android/java/`（`CpuiActivity` 与输入视图）经 `cargo metadata` 定位并加入源码；默认关闭 Kotlin 运行库打包（约省 2 MB）。
- Manifest 关键项：

```xml
<activity android:name="dev.cpui.CpuiActivity" android:exported="true"
    android:configChanges="orientation|screenSize|screenLayout|smallestScreenSize|keyboard|keyboardHidden|uiMode|density"
    android:windowSoftInputMode="adjustResize">
    <meta-data android:name="android.app.lib_name" android:value="notes"/>
</activity>
```

- `extractNativeLibs="false"`：库以不压缩方式存放并按 16 KB 页对齐（NDK r28 满足，Google Play 要求）。
- 调试：`./gradlew installDebug`；`adb shell am start -n dev.example.notes/dev.cpui.CpuiActivity`；日志 `adb logcat --pid=$(adb shell pidof dev.example.notes)`。
- 发布：`keytool -genkeypair -keystore release.jks -alias notes -keyalg RSA -keysize 2048 -validity 10000`；凭据写入不入库的 `keystore.properties`；`./gradlew assembleRelease` 出 APK（`app/build/outputs/apk/release/app-release.apk`），`./gradlew bundleRelease` 出 Play 必需 AAB（`app/build/outputs/bundle/release/app-release.aab`），Play 分发由 Play 签名。
- 行为差异：全屏且 Options 窗口参数无效；内容避开系统栏/刘海/键盘；进后台释放窗口与渲染器、保留状态、回前台重建；仅 `CpuiActivity` 支持 IME 组字与返回键关弹层；`ui.show_file_dialog` 暂无结果。

### 8. 发布前清单与许可

1. 版本号：桌面取 `Cargo.toml version`；Android `versionCode/versionName`；iOS `CFBundleShortVersionString/CFBundleVersion`。
2. 干净 VM/真机从启动器启动（不要从终端）；macOS 经浏览器下载 dmg 以带隔离标记触发公证。
3. 全平台冒烟：安装/卸载/升级、图标、文件对话框、剪贴板、通知、托盘/单实例、深浅色、中文输入。
4. 第三方许可：

```bash
cargo install --locked cargo-about --features cli
cargo about init
cargo about generate about.hbs > THIRD-PARTY-LICENSES.html
```

CPUI 及依赖为 MIT/Apache-2.0/BSD/Zlib/Unicode-3.0 等宽松许可；内嵌字体多为 SIL OFL，需随附许可文本；可放入安装包或「关于」窗口。
5. 自动更新：CPUI 不负责原地更新，可用 cargo-packager 的 updater 库。

### 9. 性能测量与优化

#### 9.1 官方预算（特定环境，勿外推）

测量环境：Apple M4 Pro、24 GB、macOS 27、release、2× 缩放；帧耗时为离屏 p95（20 次运行的中位数/最差）。

| 场景（800×600 除注明） | 典型 p95 | 最差 p95 | 预算 |
|---|---|---|---|
| 空闲帧 | 0.002 ms | 0.003 ms | 0.01 ms |
| 悬停 | 0.016 ms | 0.019 ms | 0.05 ms |
| 键入 | 0.071 ms | 0.075 ms | 0.20 ms |
| 整帧 | 0.093 ms | 0.105 ms | 0.25 ms |
| 阿拉伯文整帧 | 0.147 ms | 0.152 ms | 0.35 ms |
| 十万行列表滚动 | 0.202 ms | 0.208 ms | 0.50 ms |
| 一万项树滚动 | 1.128 ms | 1.160 ms | 2.30 ms |
| 千选项选择框打开 | 0.054 ms | 0.063 ms | 0.12 ms |
| 一万行多行输入键入 | 0.946 ms | 0.973 ms | 2.25 ms |
| 6K 全屏列表滚动 | 0.613 ms | 0.643 ms | 1.25 ms |
| 6K 全屏列表整帧 | 0.603 ms | 0.637 ms | 1.35 ms |
| 6K 全屏子像素文字整帧 | 0.711 ms | 0.731 ms | 2.00 ms |
| 带阴影卡片滚动（800×600） | 0.355 ms | 0.371 ms | 0.75 ms |
| 带阴影卡片滚动（6K） | 1.024 ms | 1.048 ms | 2.10 ms |

窗口项（真实窗口、macOS）：空闲内存 28 MB（预算 ≤30）；空闲 5 秒出帧 0；空闲 5 秒 CPU 时间 0–10 ms（≤30）；启动 2 秒内存峰值 28.3–28.8 MB（≤30）；`run` 到窗口出现 52–69 ms（≤100）；hello 二进制 2.97 MB（≤3.0）。测量要求窗口在最前且无输入干扰，否则基准程序会标记无效。

#### 9.2 大界面成本与优化

- 每帧 `ui` 走过**所有声明的组件**，成本随声明数而非可见数增长。官方 cpui-test 对比（release，800×600，60 次滚动中位数）：

| 行数 | `ui.scroll()` 普通行 | `ui.list` |
|---|---|---|
| 100 | 0.10 ms | 0.01 ms |
| 1,000 | 0.38 ms | 0.01 ms |
| 10,000 | 2.9 ms | 0.01 ms |
| 100,000 | 49 ms | 0.01 ms |

`ui.list` 一百万行滚动同样约 0.01 ms（虚拟化只构建可见项与缓冲）。

- 优化清单：
  1. 只声明可见的：`ui.list`/`table`/`tree` 虚拟化；`scroll` 适合几十个子项；不等高行用 `estimated_row_height`，会移动的行用 `row_key`。
  2. 慢工作移出 `ui`：排序/过滤/解析放在数据变化点并缓存结果；超帧任务放线程，完成后 `Waker::wake`。
  3. 文字零分配：`ui.text(format_args!("{n} items"))` 直接格式化进帧；避免每帧 `format!` 产生 `String`。
  4. 图片只解码一次：加载时生成 `Bitmap` 并保存。
  5. 按需请求帧：动画结束停止 `request_repaint`；时钟类周期刷新用 `request_repaint_after`。
  6. 省用阴影：带阴影卡片滚动约为普通列表 1.7×；阴影只用于少数大面。

#### 9.3 诊断工具

- `CPUI_TRACE`：v0.4.3 源码中以 `std::env::var_os("CPUI_TRACE").is_some()` 判断，即**设置为任意值（含空串）即开启**，文档常用 `CPUI_TRACE=1`；输出走 stderr、统一前缀 `cpui:`，包括启动标记 `cpui: <step> at <ms> ms`、窗口开关（`window opened, N open` / `window closed, N open`）、原始事件（如 `event Focused …`、`event Touch …`，`RedrawRequested` 不打印）、文件对话框结果、剪贴板写入字符数、光标形状等；空闲窗口无事件时不产生输出。注意 `CPUI_TRACE` 日志格式不在版本兼容承诺内（见 [ecosystem-and-versioning.md](./ecosystem-and-versioning.md) 第 7 节）。
- `ui.profile_frames(true)`：按输入处理/构建/布局/绘制记录各帧耗时；`ui.frame_times()` 返回最近 120 帧；`ui.frame_trace()` 导出 JSON 供外部分析。未开启时不记录也不读时钟。
- 测试中可用 cpui-test 给帧计时（见 [testing 参考](./testing.md)）。

> 已核实（2026-12-25，v0.4.3 tag 源码）：基准程序位于 **`tools/cpui-bench/`**（workspace 成员，包名与二进制名均为 `cpui-bench`，无额外 `[[bin]]` 改名），运行命令即文件头注释给出的 `cargo run --release -p cpui-bench`；其 `src/main.rs` 还支持 `--window <name>`、`--at …`、`--size …` 参数，内部会以 `CPUI_TRACE=1` 启动被测窗口采集追踪（`command.args(["--window", name]).env("CPUI_TRACE", "1")`），并用 `ps -o time=` 采样进程 CPU 时间。官方性能页的对比数字来自特定开发版提交（CPUI `fb462866`，晚于 0.2.1）与特定 M4 Pro 机型，**不能当作 0.4.3 在用户硬件上的承诺**；升级或选型时应在目标机用上述命令复测并记录硬件/版本，核实过程见 [doc-sources.md](./doc-sources.md) 第 2.5 节 #7。

### 10. 版本升级

- 0.x 遵循 Cargo 约定：修订号兼容，次版本可能不兼容；升级先读上游 [CHANGELOG](https://github.com/DEEIX-AI/cpui/blob/main/CHANGELOG.md) 的 Breaking 迁移说明。
- 承诺稳定的范围、`#[non_exhaustive]` 枚举与必须 `..Default` 结尾的构造规则见 [ecosystem-and-versioning.md](./ecosystem-and-versioning.md)。

### 11. 参考

- 官方页面：<https://cpui.io/zh-cn/guides/distribution/>、<https://cpui.io/zh-cn/guides/performance/>
- 移动参考工程：仓库 `tools/mobile-gallery/ios`、`tools/mobile-gallery/android`
