# 打包分发与性能质量参考

整理自 CPUI 0.4.3 官方指南「打包与分发」「性能」（2026-12 抓取）。命令与配置以官方页面及所选 cargo-packager 版本实际行为为准。

## 1. 发布构建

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

## 2. cargo-packager 完整配置样例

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

## 3. macOS 签名与公证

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

## 4. Windows 打包与签名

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

## 5. Linux 打包、依赖与 glibc

### 5.1 格式与运行时库

| 库 | 用途 | Debian 包 |
|---|---|---|
| libX11、libX11-xcb、libxcb | X11 窗口 | libx11-6、libx11-xcb1、libxcb1 |
| libxkbcommon、libxkbcommon-x11 | 键盘布局 | libxkbcommon0、libxkbcommon-x11-0 |
| libwayland-client | Wayland 窗口 | libwayland-client0 |
| fc-match（fontconfig） | 查找系统字体 | fontconfig |

- 可执行文件只直接链接 C 运行时；窗口库启动时加载，桌面系统通常已具备。
- 可选依赖（建议下载页说明）：`xdg-desktop-portal`（文件对话框首选）、`zenity`（GNOME 等）/`kdialog`（KDE）兜底；三者皆无时 `ui.file_dialog_outcome` 报告无法显示。
- CJK 文字需要 CJK 字体（如 `fonts-noto-cjk`）。

### 5.2 glibc 基线

- CPUI 支持 glibc 2.28；产物只能运行在 glibc ≥ 构建环境的系统，因此发布构建应在 Debian 10 / AlmaLinux 8 或同类容器进行。
- AppImage 打包其余库但**不含 glibc**，基线要求相同。
- 检查最高引用版本：

```bash
objdump -T target/release/dirsize | grep -o 'GLIBC_[0-9.]*' | sort -uV | tail -1
```

- 官方反例：`rust:latest`（Debian 13，arm64）容器产物要求 glibc 2.39，无法在 Debian 12 / Ubuntu 22.04 启动；其 deb 样例 `dirsize_0.1.0_arm64.deb` 为 2.7 MB，含 `/usr/bin` 程序、`.desktop` 条目与 hicolor 图标。

## 6. iOS 工程要点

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

## 7. Android 工程要点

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

## 8. 发布前清单与许可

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

## 9. 性能测量与优化

### 9.1 官方预算（特定环境，勿外推）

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

### 9.2 大界面成本与优化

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

### 9.3 诊断工具

- `CPUI_TRACE=1`：窗口事件与每帧信息写入 stderr；空闲窗口无输出。
- `ui.profile_frames(true)`：按输入处理/构建/布局/绘制记录各帧耗时；`ui.frame_times()` 返回最近 120 帧；`ui.frame_trace()` 导出 JSON 供外部分析。未开启时不记录也不读时钟。
- 测试中可用 cpui-test 给帧计时（见 [testing 参考](../../testing/references/testing-guide.md)）。

> ⚠️ 待核实：性能页所述基准程序 `cpui-bench` 在仓库中的实际路径（workspace 通配为 `crates/*` 与 `tools/*`，本次未展开 `tools/` 目录）、运行命令与 `CPUI_TRACE` 输出字段均未逐一核对；官方对比数字来自特定开发版提交（CPUI `fb462866`，晚于 0.2.1）与特定 M4 Pro 机型，不可直接当作 0.4.3 的性能承诺。登记 #7，验证途径见 [doc-sources.md](../../../references/doc-sources.md) 第 3 节：抓取 `tools/` 目录树与性能页脚注，本地按 `cargo metadata` 实际包名运行 release 基准并记录自有硬件数据。

## 10. 版本升级

- 0.x 遵循 Cargo 约定：修订号兼容，次版本可能不兼容；升级先读上游 [CHANGELOG](https://github.com/DEEIX-AI/cpui/blob/main/CHANGELOG.md) 的 Breaking 迁移说明。
- 承诺稳定的范围、`#[non_exhaustive]` 枚举与必须 `..Default` 结尾的构造规则见 [ecosystem-and-versioning.md](../../../references/ecosystem-and-versioning.md)。

## 11. 参考

- 官方页面：<https://cpui.io/zh-cn/guides/distribution/>、<https://cpui.io/zh-cn/guides/performance/>
- 移动参考工程：仓库 `tools/mobile-gallery/ios`、`tools/mobile-gallery/android`
