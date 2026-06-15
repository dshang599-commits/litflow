$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ShortcutPath = [Environment]::GetFolderPath("Desktop") + "\LitFlow.lnk"
$WScriptShell = New-Object -ComObject WScript.Shell
$Shortcut = $WScriptShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = "$scriptDir\启动文献综述生成器.bat"
$Shortcut.WorkingDirectory = $scriptDir
$Shortcut.Description = "LitFlow - AI 驱动的学术写作助手"
$Shortcut.Save()
Write-Host "桌面快捷方式已创建: $ShortcutPath"
