# ArkPatch · 方舟原地更新器

A Windows utility for applying eligible **ARK: Survival Ascended** updates in place. It reuses local game data and requests missing chunks through the signed-in Steam desktop client. The interface is in Simplified Chinese.

当《方舟：生存飞升》只下载一小部分补丁，却要求为巨大的资源文件留出整份临时空间时，ArkPatch 可以先算出哪些旧数据能复用，再按安全的读写顺序在原文件内完成更新。磁盘写入量仍可能远大于下载量。

> [!WARNING]
> **实验性预览版。** 程序会直接改写游戏文件和 Steam 安装记录。请先另存一份重要存档。恢复数据只覆盖本次更新需要的内容，断电、文件损坏或其他程序同时写入仍可能导致重新下载游戏。

![ArkPatch 中文界面，使用模拟版本号、备份计数和磁盘用量](v2/src/preview.png)

## 下载便携版

[下载 ArkPatch v2.0.1 Windows x64 便携版](https://github.com/weq060601-coder/ArkPatch/releases/download/v2.0.1/ArkPatch-v2.0.1-win-x64.zip) · [发布说明与 SHA-256 校验文件](https://github.com/weq060601-coder/ArkPatch/releases/tag/v2.0.1)

将整个 ZIP 解压到本地目录，双击 **ArkPatch.exe**。请保留同目录的 `runtime` 和 `v2` 文件夹。便携版内置 Python 3.13，使用 Windows 的 .NET Framework 4.8。GitHub 自动提供的 Source code 压缩包仅包含源码。

## 适用范围

- Windows x64、Steam 桌面客户端、App ID `2399830` 的公开分支。需要已登录且具备游戏授权的账号。
- 游戏位于单个可识别的本地 Steam 库。工具会从注册表读取客户端目录，并检查 `libraryfolders.vdf`。不支持网络盘或经链接重定向的目录。
- Steam 已获取新旧内容清单，更新处于暂停状态，尚未下载或暂存此次更新的数据。
- 当前只处理已安装内容包中文件集合不变的更新。新增或删除文件、清单缺失、旧文件校验不通过时会停止。Steam 客户端命令和缓存格式变化也可能影响兼容性。

## 从源码运行

安装 Python 3.13 x64 到默认的用户目录或系统目录。构建需要 Windows 自带的 .NET Framework 4.x 编译器和 WPF。Python 端仅使用标准库。

在 PowerShell 中执行以下命令。

```powershell
git clone https://github.com/weq060601-coder/ArkPatch.git
Set-Location ArkPatch
.\v2\src\build.ps1
.\ArkPatch.exe
```

运行时保留仓库根目录中的 `v2` 文件夹和 [使用说明](使用说明.txt)。程序打开后只检查本机记录。首页的公开版版本号来自 Steam 本地缓存，可能落后于服务器。

## 更新流程

**v2.0.1** 修复了分批下载和重试时 Steam 反复切到前台的问题。下载期间可以将 Steam 最小化到托盘，继续使用其他窗口。

1. 在 Steam 里等待版本信息更新，暂停《方舟》的下载。保存进度，退出所有游戏，让 Steam 保持登录。
2. 点击 **计算更新方案**。核对版本、下载量、写入量和分盘空间。若几项用途共用一盘，程序会合并计算空间需求。
3. 确认后，程序备份存档和配置，对比新旧清单，通过已登录的 Steam 请求缺少的数据块。程序不要求输入登录凭据。
4. 下载和旧版校验完成后，程序请求 Steam 正常退出。写入和回读期间保持电脑通电，勿打开 Steam 或游戏。需要暂停时，请等待 **安全暂停** 完成。
5. 所有受影响文件通过整文件 SHA-1 回读校验后，程序才会提交安装记录并尝试重启 Steam。

**中断后**，重新打开同一份 ArkPatch。若提示恢复写入，请保持 Steam 关闭，保留缓存和备份目录。若提示继续下载，请先启动并登录 Steam。遇到校验失败或路径变化时，先保留现场，避免反复尝试写入。

## 构建便携版

在仓库根目录运行 PowerShell 脚本 `.\package.ps1`。脚本校验 [Python 官方嵌入包](https://www.python.org/downloads/release/python-31317/) 的 SHA-256，编译界面，运行离线测试，再解压并检查成品。ZIP 和校验文件位于 `dist`。

## 数据保存在本机

| 用途 | 默认位置 |
| --- | --- |
| 下载缓存 | `%LOCALAPPDATA%\ArkPatch\<任务编号>\patch-cache` |
| 存档副本和恢复材料 | `%LOCALAPPDATA%\ArkPatch\Backups` |
| 运行日志 | `%LOCALAPPDATA%\ArkPatch\logs` |

如需使用单独的备份盘，在首次运行前把环境变量 `ARKPATCH_BACKUPS` 设为 Steam 游戏库之外的本地绝对路径。后续运行保持路径一致。清理下载缓存需单独确认，恢复材料会保留。提交问题时请移除日志中的个人路径，不要附上账号资料、游戏文件、Steam 清单或存档。

## 离线验证

测试使用临时目录和生成的数据，模拟下载、暂停、意外中断、恢复、回滚、异常块和缓存清理。以下命令不会运行 Steam 更新。

```powershell
python -B -E -s -X utf8 .\v2\test_v2.py
python -B -E -s -X utf8 .\v2\test_offline.py
```

[数据块调度](v2/layout.py) · [本地清单解析](v2/steam_manifest.py) · [客户端传输](v2/steam_blocks.py) · [写入和恢复](v2/offline_engine.py) · [桌面界面](v2/src/Main.cs)

## 致谢与授权

感谢 **[Swintec](https://github.com/Swintec)** 的 [steam-inplace-patcher](https://github.com/Swintec/steam-inplace-patcher) 分享原地更新大型 Steam 游戏的思路。该项目启发了 ArkPatch 的数据块复用和写入顺序设计。ArkPatch 使用 Python 和 C# / WPF 实现，下载由本机 Steam 客户端完成。

Inspired by [Swintec/steam-inplace-patcher](https://github.com/Swintec/steam-inplace-patcher). Thank you for sharing the original approach to patching large game files in place.

原项目的 [package.json](https://github.com/Swintec/steam-inplace-patcher/blob/main/package.json) 标注了 [ISC](https://opensource.org/license/isc) 许可。ArkPatch 暂未为自己的代码授予额外许可。

ArkPatch is an independent community project. It is unaffiliated with Valve, Studio Wildcard, or Swintec.
