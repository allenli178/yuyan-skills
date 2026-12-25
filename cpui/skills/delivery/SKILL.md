---
name: cpui-delivery
description: >-
  CPUI 应用的打包分发、发布检查与性能调优：cargo-packager 配置与 macOS 签名公证（notarytool/spctl）、Windows NSIS/WiX 与 windows_subsystem、Linux deb/AppImage/Pacman 与 glibc 2.28 基线、iOS Xcode 静态库工程、Android cargo-ndk/Gradle/CpuiActivity、cargo-about 第三方许可、updater 自动更新，以及性能预算、CPUI_TRACE、profile_frames/frame_times、虚拟化与避免每帧分配等优化手段。当用户询问“打包/发布/安装包/dmg/exe/msi/deb/AppImage/签名/公证/上架/iOS/Android/体积优化/性能分析/帧率/CPU 占用/CPUI_TRACE/升级 CPUI 版本”时使用。
version: 1.0.0
author: YuYan
license: MIT (完整条款见仓库根 LICENSE.md)
---

# 打包分发、发布与性能（delivery）

> 所属总技能：[cpui](../../SKILL.md)

## 1. 目标

把 CPUI 应用从 `cargo run` 带到可分发产物（桌面三平台 + 移动两平台），建立发布前检查清单，并在出现性能/体积问题时按官方测量方法定位。CPUI 框架本身不负责打包与自动更新。

## 2. 适用 / 不适用

- 适用：release profile 瘦身、Windows 去控制台、图标准备、cargo-packager 配置、签名公证、Linux 运行时依赖与 glibc 基线、iOS/Android 工程要点、许可清单、性能预算与 trace。
- 不适用：应用内业务逻辑设计；OS 集成 API 细节（见 [windows-desktop](../windows-desktop/SKILL.md)）。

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
- 可选：`Options::skip_taskbar` 等窗口行为见 [windows-desktop](../windows-desktop/SKILL.md)。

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

- 官方预算与测量口径（M4 Pro/24GB/macOS 27/release/2×，2026-12）：空闲帧 p95 0.002ms、典型整帧 0.093ms、十万行列表滚动 0.202ms；空闲内存 28MB（预算 ≤30）、`run` 到窗口出现 52–69ms（≤100）、hello 二进制 2.97MB（≤3.0）。**数字带硬件/版本条件，不可直接当作当前版本基准**；`cpui-bench` 路径与 `CPUI_TRACE` 字段待核实 #7。
- 大型界面原则：只声明可见的（`ui.list`/`table`/`tree` 虚拟化；`ui.scroll` 仅适合几十项；不等高用 `estimated_row_height`，行会移动用 `row_key`）；慢工作移出 `ui`（排序过滤在数据变化时做，超帧任务走线程 + `Waker`）；文字用 `format_args!` 避免每帧 `format!` 分配；图片只解码一次；动画结束停止 `request_repaint`，时钟类用 `request_repaint_after`；阴影省着用（带阴影卡片滚动约 1.7× 成本）。
- 诊断：`CPUI_TRACE=1` 输出窗口事件与每帧到 stderr（空闲无输出）；`ui.profile_frames(true)` 分输入/布局/绘制计时，`ui.frame_times()` 取最近 120 帧，`ui.frame_trace()` 导出 JSON；测试中可用 cpui-test 计时。
- 版本升级：0.x 次版本可能有 Breaking，先读上游 CHANGELOG 的 Added/Changed/Deprecated/Removed/Fixed 与迁移说明，按 [ecosystem-and-versioning.md](../../references/ecosystem-and-versioning.md) 的版本策略执行。

## 5. 常见问题

- **Linux 包在新系统能跑、旧系统报 GLIBC_2.xx not found**：构建机太新，换到 glibc 2.28 基线容器重新打包。
- **Windows 双击 exe 弹黑控制台**：加 `windows_subsystem = "windows"`（仅 release 生效）。
- **macOS 提示已损坏/无法验证开发者**：未签名公证或 dmg 未经浏览器下载；按 4.3 完成公证并用 `spctl` 验证。
- **Android 中文无法组词/返回键直接退出**：Activity 不是 `dev.cpui.CpuiActivity`，按 4.7 修正清单与源码接入。
- **iOS 剪贴板读取弹授权**：系统行为；仅在用户操作时读取，或引导使用系统编辑菜单。
- **界面越用越卡、CPU 不空**：检查是否每帧 `format!`/解码图片/持续 `request_repaint`，用 `CPUI_TRACE` 与 `profile_frames` 定位多余重绘。

## 6. 参考

- 完整配置与命令、性能预算表：[references/packaging-and-quality.md](references/packaging-and-quality.md)
- 官方指南：[打包与分发](https://cpui.io/zh-cn/guides/distribution/)、[性能](https://cpui.io/zh-cn/guides/performance/)、[版本策略](https://cpui.io/zh-cn/guides/versioning/)
