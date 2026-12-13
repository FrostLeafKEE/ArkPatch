$ErrorActionPreference = 'Stop'
$fx = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319"
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    $options = @('/nologo','/target:winexe','/optimize+','/platform:x64','/codepage:65001','/out:..\ArkPatch.exe','/resource:src\Main.xaml,Main.xaml','/win32manifest:src\ArkLocal.manifest',"/reference:$fx\WPF\PresentationCore.dll","/reference:$fx\WPF\PresentationFramework.dll","/reference:$fx\WPF\WindowsBase.dll","/reference:$fx\System.Web.Extensions.dll","/reference:$fx\System.Xaml.dll")
    if (Test-Path -LiteralPath 'src\ArkLocal.ico') { $options += '/win32icon:src\ArkLocal.ico' }
    & "$fx\csc.exe" @options 'src\Main.cs'
    if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
} finally { Pop-Location }
