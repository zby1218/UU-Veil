让显示器保持通电，在远程操作时隐藏本地画面。连按两次 **Home** 或在远程窗口点击 **恢复显示** 即可取消。

### 这一版有哪些变化

- 现在用显示器和手机示意图说明遮挡范围。手机图像仅作示意，请用自己的设备核对实际画面。
- Linux 窗口支持显示切换进度、恢复键盘焦点和失败重试。右上角的信息按钮列出了三种恢复方式。
- Windows 和 macOS 沿用原生控件，增加设备状态动效。试用期间可提前恢复。
- Linux 增加了打包后的窗口交互测试。后台监测与黑屏引擎保持不变。

### 选择安装包

- **Ubuntu 24.04 · GNOME X11** — 下载 `uu-veil_1.1.0_all.deb`，运行 `sudo apt install ./uu-veil_1.1.0_all.deb` 后重新登录。在 Veil 打开「UU 连入时自动黑屏」。目前支持单显示器和默认颜色表。断开 UU 后仍保持黑屏，已手动开启时不会重复触发。
- **Windows x64 预览版** — 解压 `Veil-Windows-x64.zip` 后启动 Veil.exe。需要 Windows 10 2004 或以上版本和 .NET Framework 4.8。程序未签名。
- **macOS 13+ 通用预览版** — 解压 `Veil-macOS-universal.zip` 后启动 Veil.app，支持 Apple Silicon 和 Intel。采用临时签名，未经公证。

**请先在电脑旁测试。** Linux 版已用手机 UU 连接 NVIDIA 主机验证。Windows 和 macOS 已通过构建与窗口启动检查，尚未实测 UU 采集兼容性。请先用「试用 15 秒」核对本地和手机画面。两个预览版默认手动，日志触发为实验功能。

[使用演示与恢复说明](https://github.com/zby1218/UU-Veil#恢复显示) · [构建与验证](https://github.com/zby1218/UU-Veil/blob/main/docs/BUILD.md) · 下载后可用 SHA256SUMS 核对完整性。
