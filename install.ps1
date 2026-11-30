& {
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'

    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    } catch {}

    $Repo = 'Venarus/smart-file-organizer'
    $InstallDir = Join-Path $env:LOCALAPPDATA 'Programs\SmartFileOrganizer'
    $FallbackUrl = "https://github.com/$Repo/releases/latest/download/SmartFileOrganizer-v2.2.0-Windows-x64.zip"
    $ZipUrl = $FallbackUrl
    $TmpZip = Join-Path $env:TEMP ('SmartFileOrganizer-' + [Guid]::NewGuid().ToString('N') + '.zip')

    Write-Host ''
    Write-Host '=====================================================' -ForegroundColor Cyan
    Write-Host '   Smart File Organizer v2.2.0 - Hizli Kurulum' -ForegroundColor White
    Write-Host '=====================================================' -ForegroundColor Cyan
    Write-Host ''

    try {
        Get-Process -Name 'SmartFileOrganizer' -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
        Start-Sleep -Milliseconds 400

        Write-Host '[1/4] En guncel surum GitHub uzerinden kontrol ediliyor...' -ForegroundColor Yellow
        try {
            $rel = Invoke-RestMethod -Uri "https://api.github.com/repos/$Repo/releases/latest" -Headers @{ 'User-Agent' = 'SmartFileOrganizer-Installer' } -TimeoutSec 15
            if ($rel -and $rel.assets) {
                $asset = $rel.assets | Where-Object { $_.name -like '*Windows-x64.zip' } | Select-Object -First 1
                if ($asset -and $asset.browser_download_url) {
                    $ZipUrl = $asset.browser_download_url
                }
            }
        } catch {
            $ZipUrl = $FallbackUrl
        }

        Write-Host '[2/4] Paket indiriliyor (yaklasik 26 MB)...' -ForegroundColor Yellow
        $downloaded = $false
        try {
            $wc = New-Object System.Net.WebClient
            $wc.Headers.Add('User-Agent', 'SmartFileOrganizer-Installer')
            $wc.DownloadFile($ZipUrl, $TmpZip)
            $wc.Dispose()
            $downloaded = (Test-Path $TmpZip) -and ((Get-Item $TmpZip).Length -gt 1000000)
        } catch {
            $downloaded = $false
        }

        if (-not $downloaded) {
            Invoke-WebRequest -Uri $ZipUrl -OutFile $TmpZip -UseBasicParsing -TimeoutSec 120
        }

        if (-not (Test-Path $TmpZip) -or ((Get-Item $TmpZip).Length -lt 1000000)) {
            throw 'Indirilen paket gecersiz veya eksik. Internet baglantinizi kontrol edin.'
        }

        try { Unblock-File -Path $TmpZip -ErrorAction SilentlyContinue } catch {}

        Write-Host "[3/4] Dosyalar kuruluyor: $InstallDir" -ForegroundColor Yellow
        if (Test-Path $InstallDir) {
            try {
                Remove-Item -Path $InstallDir -Recurse -Force -ErrorAction Stop
            } catch {
                Start-Sleep -Seconds 1
                Remove-Item -Path $InstallDir -Recurse -Force -ErrorAction SilentlyContinue
            }
        }
        New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null

        $extracted = $false
        try {
            Add-Type -AssemblyName System.IO.Compression.FileSystem -ErrorAction Stop
            [System.IO.Compression.ZipFile]::ExtractToDirectory($TmpZip, $InstallDir)
            $extracted = $true
        } catch {
            $extracted = $false
        }

        if (-not $extracted) {
            Expand-Archive -Path $TmpZip -DestinationPath $InstallDir -Force
        }

        try {
            Get-ChildItem -Path $InstallDir -Recurse -File -ErrorAction SilentlyContinue | Unblock-File -ErrorAction SilentlyContinue
        } catch {}

        $ExePath = Join-Path $InstallDir 'SmartFileOrganizer.exe'
        if (-not (Test-Path $ExePath)) {
            $foundExe = Get-ChildItem -Path $InstallDir -Recurse -Filter 'SmartFileOrganizer.exe' -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($foundExe) {
                $ExePath = $foundExe.FullName
                $InstallDir = Split-Path -Parent $ExePath
            } else {
                throw 'SmartFileOrganizer.exe kurulum klasorunde bulunamadi.'
            }
        }

        Write-Host '[4/4] Masaustu ve Baslat Menusu kisayollari olusturuluyor...' -ForegroundColor Yellow
        $IconPath = Join-Path $InstallDir '_internal\app_icon.ico'
        if (-not (Test-Path $IconPath)) { $IconPath = $ExePath }

        $WshShell = New-Object -ComObject WScript.Shell
        $DesktopDir = [System.Environment]::GetFolderPath('Desktop')
        $ProgramsDir = [System.Environment]::GetFolderPath('Programs')
        $Shortcuts = @()
        if ($DesktopDir) { $Shortcuts += (Join-Path $DesktopDir 'Smart File Organizer.lnk') }
        if ($ProgramsDir) { $Shortcuts += (Join-Path $ProgramsDir 'Smart File Organizer.lnk') }

        foreach ($lnkPath in $Shortcuts) {
            try {
                $sc = $WshShell.CreateShortcut($lnkPath)
                $sc.TargetPath = $ExePath
                $sc.WorkingDirectory = $InstallDir
                $sc.IconLocation = "$IconPath,0"
                $sc.Description = 'Smart File Organizer v2.2.0 - Akilli Dosya Yoneticisi'
                $sc.Save()
            } catch {}
        }

        Write-Host ''
        Write-Host 'Kurulum basariyla tamamlandi!' -ForegroundColor Green
        Write-Host "Konum: $InstallDir" -ForegroundColor Gray
        Write-Host 'Uygulama baslatiliyor...' -ForegroundColor Cyan

        try {
            Start-Process -FilePath $ExePath -WorkingDirectory $InstallDir
        } catch {
            Write-Host ''
            Write-Host 'Uyari: Windows Guvenlik / SmartScreen uygulamayi otomatik baslatmayi engelledi.' -ForegroundColor Yellow
            Write-Host "Masaustundeki 'Smart File Organizer' kisayoluna cift tiklayip 'Ek bilgi -> Yine de calistir' diyerek acabilirsiniz." -ForegroundColor Yellow
        }
    } catch {
        Write-Host ''
        Write-Host "Kurulum hatasi: $($_.Exception.Message)" -ForegroundColor Red
        Write-Host "Alternatif olarak ZIP paketini indirip Kurulum.bat dosyasini calistirabilirsiniz:" -ForegroundColor Yellow
        Write-Host "https://github.com/$Repo/releases/latest" -ForegroundColor Cyan
    } finally {
        if (Test-Path $TmpZip) {
            Remove-Item -Path $TmpZip -Force -ErrorAction SilentlyContinue
        }
    }
}
