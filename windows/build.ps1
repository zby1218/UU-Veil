$ErrorActionPreference='Stop'
New-Item -ItemType Directory -Force -Path dist | Out-Null
$fx="$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319"
& "$fx\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /codepage:65001 /out:dist\Veil.exe /win32icon:assets\veil.ico /resource:assets\veil.ico,veil.ico /resource:assets\visible.png,visible.png /resource:assets\private.png,private.png /r:System.Drawing.dll /r:System.Windows.Forms.dll /r:System.Xaml.dll "/r:$fx\WPF\PresentationFramework.dll" "/r:$fx\WPF\PresentationCore.dll" "/r:$fx\WPF\WindowsBase.dll" windows\Veil.cs
if ($LASTEXITCODE) { throw "C# compiler failed" }
$p=Start-Process dist\Veil.exe -ArgumentList '--smoke' -PassThru
if (-not $p.WaitForExit(25000)) { $p.Kill(); throw "UI smoke timed out" }
if ($p.ExitCode) {throw "UI smoke failed"}
Compress-Archive -Path dist\Veil.exe,LICENSE,README.md -DestinationPath dist\Veil-Windows-x64.zip
