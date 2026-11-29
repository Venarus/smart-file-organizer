<#
Smart File Organizer v2.2.0 — Tek Satir Otomatik Windows Kurulum Betigi
Kullanim (PowerShell):
    irm https://raw.githubusercontent.com/Venarus/smart-file-organizer/main/install.ps1 | iex
#>

$ErrorActionPreference = "Stop"
$Repo = "Venarus/smart-file-organizer"
$InstallDir = Join-Path $env:LOCALAPPDATA "Programs\SmartFileOrganizer"
$ZipUrl = "https://github.com/$Repo/releases/latest/download/SmartFileOrganizer-v2.2.0-Windows-x64.zip"
$TmpZip = Join-Path $env:TEMP "SmartFileOrganizer-setup.zip"

Write-Host ""
Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host "   Smart File Organizer v2.2.0 - Hizli Kurulum" -ForegroundColor White
Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host ""

# 1. Calisan eski ornek varsa kapat
Get-Process SmartFileOrganizer -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Milliseconds 400

# 2. En guncel paketi indir
Write-Host "[1/4] En guncel surum GitHub uzerinden indiriliyor..." -ForegroundColor Yellow
try {
    $rel = Invoke-RestMethod -Uri "https://api.github.com/repos/$Repo/releases/latest" -Headers @{ "User-Agent" = "SmartFileOrganizer-Installer" }
    $asset = $rel.assets | Where-Object { $_.name -like "*Windows-x64.zip" } | Select-Object -First 1
    if ($asset -and $asset.browser_download_url) {
        $ZipUrl = $asset.browser_download_url
    }
} catch {}

Invoke-WebRequest -Uri $ZipUrl -OutFile $TmpZip -UseBasicParsing

# 3. %LOCALAPPDATA%\Programs\SmartFileOrganizer altina cikar (Yonetici izni gerektirmez)
Write-Host "[2/4] Uygulama dosyalari kuruluyor: $InstallDir" -ForegroundColor Yellow
if (Test-Path $InstallDir) {
    Remove-Item -Recurse -Force $InstallDir -ErrorAction SilentlyContinue
}
New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
Expand-Archive -Path $TmpZip -DestinationPath $InstallDir -Force
Remove-Item -Force $TmpZip -ErrorAction SilentlyContinue

# 4. Masaustu ve Baslat Menusu kisayollarini resmi ikonla olustur
Write-Host "[3/4] Masaustu ve Baslat Menusu kisayollari olusturuluyor..." -ForegroundColor Yellow
$ExePath = Join-Path $InstallDir "SmartFileOrganizer.exe"
$IconPath = Join-Path $InstallDir "_internal\app_icon.ico"
if (-not (Test-Path $IconPath)) { $IconPath = $ExePath }

$WshShell = New-Object -ComObject WScript.Shell
$DesktopLnk = Join-Path ([System.Environment]::GetFolderPath('Desktop')) "Smart File Organizer.lnk"
$StartMenuLnk = Join-Path ([System.Environment]::GetFolderPath('Programs')) "Smart File Organizer.lnk"

foreach ($lnkPath in @($DesktopLnk, $StartMenuLnk)) {
    $sc = $WshShell.CreateShortcut($lnkPath)
    $sc.TargetPath = $ExePath
    $sc.WorkingDirectory = $InstallDir
    $sc.IconLocation = "$IconPath,0"
    $sc.Description = "Smart File Organizer v2.2.0 - Akilli Dosya Yoneticisi"
    $sc.Save()
}

# 5. Uygulamayi baslat
Write-Host "[4/4] Kurulum tamamlandi! Uygulama baslatiliyor..." -ForegroundColor Green
Start-Process -FilePath $ExePath -WorkingDirectory $InstallDir
Write-Host ""
Write-Host "Hazir! Masaustunuzdeki 'Smart File Organizer' kisayolundan her zaman acabilirsiniz." -ForegroundColor Cyan
