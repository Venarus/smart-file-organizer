import os
import sys
import subprocess

desktop = os.path.join(os.path.expanduser('~'), 'Desktop')
app_dir = os.path.dirname(os.path.abspath(__file__))
icon_path = os.path.join(app_dir, 'app_icon.ico')
exe_candidate = os.path.join(app_dir, 'dist', 'SmartFileOrganizer', 'SmartFileOrganizer.exe')

python_exe = sys.executable
pythonw_candidate = python_exe.replace('python.exe', 'pythonw.exe')
pythonw_path = pythonw_candidate if os.path.exists(pythonw_candidate) else python_exe

# 1. Yalnızca eski .lnk kısayol dosyalarını güvenle temizle (kullanıcı dosyalarına asla dokunma)
_OLD_SHORTCUTS = {
    'akıllı klasör düzenleyici.lnk',
    'smart file organizer.lnk',
}
for f in os.listdir(desktop):
    if f.lower() in _OLD_SHORTCUTS:
        full = os.path.join(desktop, f)
        if os.path.isfile(full):
            try:
                os.remove(full)
                print(f"Eski kısayol silindi: {f}")
            except Exception:
                pass

target_path = pythonw_path
arguments = f'"{os.path.join(app_dir, "app.py")}"'
work_dir = app_dir

# 2. PowerShell komutunu UTF-8 BOM ile yazıp çalıştır
ps_content = f"""
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$WshShell = New-Object -ComObject WScript.Shell
$ShortcutPath = "{os.path.join(desktop, 'Smart File Organizer.lnk')}"
$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = "{target_path}"
$Shortcut.Arguments = '{arguments}'
$Shortcut.WorkingDirectory = "{work_dir}"
$Shortcut.IconLocation = "{icon_path},0"
$Shortcut.Description = "Smart File Organizer v2.2.0 - Akıllı Dosya Yöneticisi"
$Shortcut.Save()
Write-Host "BASARILI"
"""

ps_path = os.path.join(app_dir, 'run_create_sc.ps1')
with open(ps_path, 'w', encoding='utf-8-sig') as f:
    f.write(ps_content)

try:
    res = subprocess.run(['powershell', '-ExecutionPolicy', 'Bypass', '-File', ps_path], capture_output=True, text=True)
    print("PowerShell çıktısı:", res.stdout.strip())
    if res.stderr:
        print("PowerShell hatası:", res.stderr.strip())
finally:
    if os.path.exists(ps_path):
        os.remove(ps_path)

# Kontrol et
created_files = [f for f in os.listdir(desktop) if f.lower() in _OLD_SHORTCUTS]
print(f"Masaüstünde oluşturulan kısayol: {created_files}")
