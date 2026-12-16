# ArkPatch v2.0.1 · Windows x64 预览版

**下载 ArkPatch-v2.0.1-win-x64.zip**，完整解压后双击 **ArkPatch.exe**。保留同目录的 runtime 和 v2 文件夹。Windows 需要 .NET Framework 4.8，便携版已包含 Python 3.13.17 和对应的许可文件。

## 本版更新

- 修复 Steam 在分批下载和重试时反复切到前台的问题。下载期间可以将客户端最小化到托盘。
- 新增免安装便携包、中文使用说明和 SHA-256 校验文件。GitHub 自动生成的 Source code 压缩包供开发者使用。

## 第一次使用

在 Steam 中登录拥有《方舟：生存飞升》的账号，等客户端取得更新清单，保持游戏更新暂停。退出所有游戏，在 ArkPatch 中点击“计算更新方案”，核对版本、磁盘用量和备份位置。写入和校验期间请保持 Steam 关闭。

仅支持 Steam 公开分支中符合条件的增量更新。新增或删除游戏文件、清单缺失或已开始暂存时，程序可能无法处理。原地更新会修改游戏文件和 Steam 安装记录。请提前独立备份重要存档，中断后可能需要重新下载游戏。

## 校验下载文件

在下载目录用 PowerShell 执行下列命令，将输出的 SHA-256 与同页的 SHA256SUMS.txt 比对。

```powershell
Get-FileHash -Algorithm SHA256 .\ArkPatch-v2.0.1-win-x64.zip
```

[使用说明](https://github.com/weq060601-coder/ArkPatch/blob/v2.0.1/使用说明.txt) · [反馈问题](https://github.com/weq060601-coder/ArkPatch/issues)
