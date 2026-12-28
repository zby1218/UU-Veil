# 构建与验证

## Linux

Ubuntu 24.04，依赖系统 Python 3、PyGObject、GTK 3、Cairo、librsvg、xrandr、libX11、libXrandr 和 systemd 用户服务。打包需要 dpkg-dev、desktop-file-utils。

```bash
(cd linux && python3 -m unittest -v)
bash scripts/build-deb.sh
dpkg-deb --info dist/*.deb
```

也可在依赖已经满足的 X11 会话执行 `bash linux/install.sh`，仅安装到当前用户并在首次安装时启用自动检测。用 `bash linux/uninstall.sh` 移除用户版。请先恢复显示、退出窗口，不要混用用户版和系统包。移除系统包前先关闭自动检测并恢复显示，然后执行 `sudo apt remove uu-veil`。

- [engine.py](../linux/engine.py) 读取 XRandR 输出、确认默认颜色表，并在黑屏时注册恢复键。异常退出时由 systemd 执行清理。
- [watcher.py](../linux/watcher.py) 每约 150 毫秒检查运行中的 uuyc_server 线程名，使用 XShmCapture 与 rtp_send_contro 判断被控信号。连接断开只重置会话记录。
- [scene.py](../linux/scene.py) 用 Cairo 读取两张设备示意图，由 GTK 帧时钟控制显示器区域的遮幅。窗口通过 Gio 文件事件更新状态。
- [test_watcher.py](../linux/test_watcher.py) 覆盖手动优先、重连、重复信号、检测服务重启和线程识别。
- [test_keys.py](../linux/test_keys.py) 验证双击间隔、按住抑制、按键抖动和 X11 时间戳回绕。

使用 `python3 scripts/smoke-window.py linux` 在桌面上检查 GTK 窗口。该测试在临时目录模拟服务状态，检查重复点击、错误恢复、焦点、自动检测开关与减少动画。它不会主动更改显卡输出。

## Windows

在 Windows x64 安装 .NET Framework 4.8，仓库根目录运行 `./windows/build.ps1`。脚本使用系统 C# 编译器，检查窗口能否启动和退出，然后打包。遮罩使用 [SetWindowDisplayAffinity](https://learn.microsoft.com/windows/win32/api/winuser/nf-winuser-setwindowdisplayaffinity) 请求捕获排除。第三方 GPU 抓屏、独占全屏、系统安全桌面等情形可能与预期不符。

## macOS

在装有 Xcode 工具链与 macOS SDK 的 Mac 上运行 `bash macos/build.sh`。分别构建 arm64 和 x86_64，合并通用二进制，验证临时签名并启动窗口。应用调用 [CGSetDisplayTransferByTable](https://developer.apple.com/documentation/coregraphics/cgsetdisplaytransferbytable%28_%3A_%3A_%3A_%3A_%3A%29) 写入颜色表并读回检查。异常终止无法保证恢复，如显示异常请退出会话或重启。

## 实机验收

先保存工作并准备另一台主控设备。依次检查短时黑屏、本地和远程画面、两次 Home、手动开启后再连接、同一连接中恢复、断开重连、窗口关闭及程序退出。CI 只验证能构建和启动，不能代替实体屏幕和 UU 画面验收。

图标由 `assets/veil.svg` 生成，使用 `python3 scripts/icons.py` 导出。设备图由 `python3 scripts/devices.py` 生成。演示由 414 × 564 的 Linux 应用窗口实录生成，执行 `python3 scripts/demo.py 录屏文件`，需要 Python GI、librsvg、Cairo、Pango、Noto Sans CJK SC 和 FFmpeg。
