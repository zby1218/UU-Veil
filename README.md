<p align="center">
  <img src="docs/veil.gif" width="100%" alt="Veil 控制窗口实录。开启黑屏时显示器示意图变暗，手机示意图保持可见，点击恢复后两者重新同步。">
</p>

<h1 align="center">Veil · UU 黑屏防窥</h1>

<p align="center">
  <a href="https://github.com/zby1218/UU-Veil/releases/latest"><strong>下载最新版本</strong></a>　·　
  <a href="#恢复显示">恢复显示</a>　·　
  <a href="docs/BUILD.md">构建与验证</a>　·　
  <a href="LICENSE">MIT License</a>
</p>

用手机远程操作电脑时，Veil 让本地显示器保持通电、画面变黑。你可以继续在手机上使用桌面。需要回到电脑前时，连按两次 <kbd>Home</kbd> 即可恢复显示。

窗口里的显示器和手机仅用于示意，应用不采集手机画面。Linux 版可在右上角的信息按钮查看恢复方法。

**第一次使用请在电脑旁测试。** 先确认手机画面和点击正常，再检查实体屏幕。不同驱动和远控采集方式会影响结果。Veil 仅遮挡画面，本地键盘和鼠标仍然可用。

## 选择版本

| 系统 | 安装包 | 实现与验证范围 |
| --- | --- | --- |
| Ubuntu 24.04 · X11 | [Debian 包](https://github.com/zby1218/UU-Veil/releases/latest/download/uu-veil_1.1.0_all.deb) | 单显示器，调整 XRandR 颜色表。已在 NVIDIA + GNOME X11 上用手机 UU 实测 |
| Windows 10 2004+ / 11 · x64 | [Windows 预览版](https://github.com/zby1218/UU-Veil/releases/latest/download/Veil-Windows-x64.zip) | Win32 透传遮罩，依赖远控端支持系统捕获排除。尚未验证 UU 实机兼容性 |
| macOS 13+ · Apple Silicon / Intel | [macOS 预览版](https://github.com/zby1218/UU-Veil/releases/latest/download/Veil-macOS-universal.zip) | Core Graphics 颜色表，部分内屏、HDR 模式或外接屏可能不支持。尚未验证 UU 实机兼容性 |

### Linux 快速开始

下载后在安装包所在目录执行以下命令。

```bash
sudo apt install ./uu-veil_1.1.0_all.deb
systemctl --user daemon-reload
uu-veil
```

在应用菜单搜索 **Veil**。打开「UU 连入时自动黑屏」，之后每次登录 X11 桌面都会启动检测。需要提前防窥时，直接点「开启持续黑屏」。

| 你的操作 | 本地显示 |
| --- | --- |
| 第一次连入 UU 桌面 | 检测到采集和发送线程后变黑，可能有短暂延迟 |
| 已经手动黑屏，再连接 UU | 保持黑屏，不重启服务 |
| 关闭 Veil 窗口或断开 UU | 黑屏继续保持，不设倒计时 |
| 连接中手动恢复 | 当前连接不再自动触发，下次新连接重新生效 |

Linux 的自动检测依据 UU Linux 4.48.7.27441 的被控端线程特征，版本更新、会话重建或更换采集后端可能影响识别。当前支持一个启用的显示器和默认颜色表。遇到夜灯、自定义校色、Wayland 或多屏时请先核对兼容性。切换显示模式、注销、重启或服务故障可能使本地画面恢复。请保持显示器通电。

### Windows 和 macOS 预览版

解压后运行 Veil。请先点 **试用 15 秒**，确认本地变黑、手机仍可见、恢复键有效，再开启持续模式。两端均需保持应用运行，退出会尝试恢复本地显示。Windows 包未做 Authenticode 签名，macOS 使用临时签名，未经 Apple 公证。受管理设备可能限制运行。

这两个预览版默认手动控制。可选的实验检测只适用于存在 `connection_log_controlled*.slog` 的 UU 被控日志目录。它只比较文件大小，用新增量估计连接，可能漏报或误报，无法保证 Linux 版的会话去重行为。如果目录结构不符，请继续使用手动模式。

## 恢复显示

| 场景 | 操作 |
| --- | --- |
| 电脑前 | 在 0.6 秒内按两次独立 <kbd>Home</kbd>，两次之间松开 |
| 手机远控 | 在远程桌面打开 Veil，点击 **恢复显示** |
| 备用按键 | <kbd>Ctrl</kbd> + <kbd>Alt</kbd> + <kbd>Shift</kbd> + <kbd>B</kbd>，Mac 使用 Control + Option + Shift + B |
| Linux 终端 | 在同一用户的图形会话执行 `uu-veil --restore` |

Linux 黑屏期间普通 Home 键会被占用。macOS 对按键状态的读取可能受系统权限限制。若远程操作属于敏感内容，建议在连入前手动开启并确认实体屏幕已黑。

## 资源和隐私

Linux 版在窗口关闭后退出 GTK 界面进程。显示器遮幅动画持续约 340 毫秒，结束后停止动画，支持桌面减少动画设置。以下是 Ubuntu 24.04、GNOME X11 的单机观测值，按 Linux PSS 分摊共享内存，实际用量随系统变化。

| 状态 | 进程合计 PSS |
| --- | ---: |
| 仅后台检测 | 约 8 MiB |
| 后台检测 + 持续黑屏 | 约 16 MiB |
| 再打开控制窗口 | 约 45 MiB |

Veil 不发起远程连接，不上传桌面、日志或按键。应用只处理恢复快捷键和本地状态。防窥不替代系统锁屏，任何能操作当前桌面的人均可能恢复显示。

独立开源项目，与网易无隶属关系。遇到问题请在 [Issues](https://github.com/zby1218/UU-Veil/issues) 提供系统、GPU、显示器数量和 UU 版本，请移除设备 ID、验证码及其他个人信息。
