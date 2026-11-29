import os
import sys
import copy
import json
import ctypes
import winreg

APP_NAME = "FolderOrganizerApp"
APP_VERSION = "2.2.0"

# Uygulama çalışma dizini (PyInstaller EXE veya Script uyumlu)
if getattr(sys, 'frozen', False):
    APP_DIR = os.path.dirname(sys.executable)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))


_verified_dirs = set()


def get_data_dir() -> str:
    """
    Veri/önbellek dizinini sıfır tekrarlı disk çağrısı ile döndürür.
    """
    env_dir = os.environ.get("SFO_DATA_DIR", "").strip()
    if env_dir:
        if env_dir not in _verified_dirs:
            os.makedirs(env_dir, exist_ok=True)
            _verified_dirs.add(env_dir)
        return env_dir
    if APP_DIR in _verified_dirs or os.access(APP_DIR, os.W_OK):
        _verified_dirs.add(APP_DIR)
        return APP_DIR
    fallback = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "SmartFileOrganizer")
    if fallback not in _verified_dirs:
        os.makedirs(fallback, exist_ok=True)
        _verified_dirs.add(fallback)
    return fallback


def get_cache_dir() -> str:
    """SQLite indeksi ve WebP küçük resim önbelleği için hızlı yerel önbellek dizini."""
    env_dir = os.environ.get("SFO_DATA_DIR", "").strip()
    if env_dir:
        cdir = os.path.join(env_dir, "cache")
    else:
        cdir = os.path.join(
            os.environ.get("LOCALAPPDATA", APP_DIR),
            "SmartFileOrganizer",
            "cache"
        )
    if cdir not in _verified_dirs:
        os.makedirs(cdir, exist_ok=True)
        _verified_dirs.add(cdir)
    return cdir


def get_config_file() -> str:
    return os.path.join(get_data_dir(), "config.json")


CONFIG_FILE = os.path.join(APP_DIR, "config.json")

# Kullanıcı klasörleri (Windows 11 Hızlı Erişim / Sabitlenen Klasörler)
USER_HOME = os.environ.get("SFO_USER_HOME", "").strip() or os.path.expanduser('~')
DEFAULT_DESKTOP = os.path.join(USER_HOME, 'Desktop')
DEFAULT_DOWNLOADS = os.path.join(USER_HOME, 'Downloads')
DEFAULT_DOCUMENTS = os.path.join(USER_HOME, 'Documents')
DEFAULT_PICTURES = os.path.join(USER_HOME, 'Pictures')
DEFAULT_MUSIC = os.path.join(USER_HOME, 'Music')
DEFAULT_VIDEOS = os.path.join(USER_HOME, 'Videos')
DEFAULT_TARGET = os.path.join(DEFAULT_DESKTOP, 'Folders')

# Tüm Windows 11 Sabitlenen (Pinned) Klasörler
PINNED_USER_FOLDERS = [
    DEFAULT_DESKTOP,
    DEFAULT_DOWNLOADS,
    DEFAULT_DOCUMENTS,
    DEFAULT_PICTURES,
    DEFAULT_MUSIC,
    DEFAULT_VIDEOS,
]

DEFAULT_CONFIG = {
    'sources': [
        DEFAULT_DESKTOP,
        DEFAULT_DOWNLOADS,
        DEFAULT_DOCUMENTS,
        DEFAULT_PICTURES,
        DEFAULT_MUSIC,
        DEFAULT_VIDEOS
    ],
    'target': DEFAULT_TARGET,
    'auto_watch': True,
    'run_on_startup': False,
    'check_interval': 4,
    'theme': 'obsidian',              # 10 tema: obsidian, nordic, emerald, cyber, sunset, dracula, oled, paper, sand, glass
    'font_preset': 'jakarta_inter',   # Tipografi: jakarta_inter (Varsayılan), segoe, rubik, bahnschrift, noto
    'glass_opacity': 0.95,            # Yalnızca 'glass' temasında kullanılır
    'animation_mode': 'full',         # 'full', 'reduced', 'disabled'
    'respect_system_motion': True,    # Windows erişilebilirlik azaltılmış hareket ayarını izle
    'notifications': True,
    'sound_effects': False,
    'deep_content_analysis': True,
    'protect_existing_desktop': True, # Masaüstündeki önceden var olan dosyaları koru
    'desktop_baseline': [],           # Korunan masaüstü öğelerinin listesi
    'baseline_initialized': False,
    'allow_new_categories': True,     # Gerektiğinde yeni kategori/alt kategori oluştur
    'favorites': [],                  # Kullanıcının favori dosya/klasör yolları
    'custom_rules': []                # Kullanıcının özel anahtar kelime -> kategori kuralları
}

_cached_cfg = None
_cached_sys_reduced = None


def get_desktop_snapshot():
    """Masaüstünde şu an bulunan dosya ve klasörlerin isim listesini alır."""
    try:
        if os.path.exists(DEFAULT_DESKTOP):
            return os.listdir(DEFAULT_DESKTOP)
    except Exception:
        pass
    return []


def get_system_reduced_motion(force_refresh: bool = False) -> bool:
    """
    Windows işletim sisteminin 'Animasyon efektlerini göster' (SPI_GETCLIENTAREAANIMATION = 0x1042)
    erişilebilirlik ayarını bellekten önbellekli olarak kontrol eder.
    """
    global _cached_sys_reduced
    if _cached_sys_reduced is not None and not force_refresh:
        return _cached_sys_reduced
    result = False
    try:
        SPI_GETCLIENTAREAANIMATION = 0x1042
        enabled = ctypes.c_int(1)
        res = ctypes.windll.user32.SystemParametersInfoW(
            SPI_GETCLIENTAREAANIMATION, 0, ctypes.byref(enabled), 0
        )
        if res != 0:
            result = not bool(enabled.value)
    except Exception:
        pass
    _cached_sys_reduced = result
    return result


def get_effective_animation_mode(cfg=None) -> str:
    """
    Kullanıcı tercihi ve Windows erişilebilirlik ayarlarına göre
    etkin animasyon modunu ('full', 'reduced', 'disabled') disk I/O yapmadan döndürür.
    """
    if cfg is None:
        cfg = _cached_cfg if _cached_cfg is not None else load_config()
    mode = cfg.get('animation_mode', 'full')
    if mode not in ('full', 'reduced', 'disabled'):
        mode = 'full'

    if mode == 'disabled':
        return 'disabled'

    if cfg.get('respect_system_motion', True) and get_system_reduced_motion():
        return 'reduced'

    return mode


def load_config():
    global _cached_cfg
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    cfg_path = get_config_file()
    if os.path.exists(cfg_path):
        try:
            with open(cfg_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, dict):
                    cfg.update(data)
        except Exception:
            pass

    # Eski 'dark'/'light' temalarını yeni 10-tema sistemine uyumlu tut
    if cfg.get('theme') == 'dark':
        cfg['theme'] = 'obsidian'
    elif cfg.get('theme') == 'light':
        cfg['theme'] = 'paper'

    # Masaüstü koruma listesi henüz oluşturulmadıysa mevcut masaüstünü kaydet
    if not cfg.get('baseline_initialized', False):
        cfg['desktop_baseline'] = get_desktop_snapshot()
        cfg['baseline_initialized'] = True
        save_config(cfg)

    _cached_cfg = cfg
    return cfg


def save_config(cfg):
    """Yapılandırmayı atomik yazımla (*.tmp + os.replace) güvenle diske kaydeder."""
    global _cached_cfg
    _cached_cfg = cfg
    cfg_path = get_config_file()
    tmp_path = cfg_path + ".tmp"
    try:
        with open(tmp_path, 'w', encoding='utf-8') as f:
            json.dump(cfg, f, indent=4, ensure_ascii=False)
        os.replace(tmp_path, cfg_path)
    except Exception as e:
        print(f"Yapılandırma kaydetme hatası: {e}")
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception:
            pass


def refresh_desktop_baseline(cfg):
    """Mevcut masaüstü durumunu güvenli taban çizgisi olarak yeniler."""
    cfg['desktop_baseline'] = get_desktop_snapshot()
    cfg['baseline_initialized'] = True
    save_config(cfg)
    return len(cfg['desktop_baseline'])


def set_startup(enable=True):
    """Windows başlangıcında (Registry Run) çalışmayı açar veya kapatır."""
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        if getattr(sys, 'frozen', False):
            cmd = f'"{sys.executable}" --minimized'
        else:
            pythonw = sys.executable.replace("python.exe", "pythonw.exe")
            if not os.path.exists(pythonw):
                pythonw = sys.executable
            main_script = os.path.join(APP_DIR, "main.py")
            cmd = f'"{pythonw}" "{main_script}" --minimized'

        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE)
        if enable:
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError:
                pass
        winreg.CloseKey(key)
        return True
    except Exception as e:
        print(f"Başlangıç ayarı hatası: {e}")
        return False
