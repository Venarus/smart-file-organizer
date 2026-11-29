$WshShell = New-Object -ComObject WScript.Shell
$DesktopPath = [System.Environment]::GetFolderPath('Desktop')
$AppDir = $PSScriptRoot
$IconPath = Join-Path $AppDir "app_icon.ico"
$ShortcutPath = Join-Path $DesktopPath "Smart File Organizer.lnk"

$PythonwPath = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source
if (-not $PythonwPath) { $PythonwPath = "C:\Program Files\Python315\pythonw.exe" }

$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = $PythonwPath
$Shortcut.Arguments = "`"$AppDir\app.py`""
$Shortcut.WorkingDirectory = $AppDir
$Shortcut.IconLocation = "$IconPath,0"
$Shortcut.Description = "Smart File Organizer v2.2.0 - Akıllı Dosya Yöneticisi"
$Shortcut.Save()

Write-Host "Kısayol oluşturuldu: $ShortcutPath"
