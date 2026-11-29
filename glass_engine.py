"""
Windows 11 DWM Compositor, Official Icon Loader & High-DPI Visual Chart Renderer (V2.2)
Provides:
1. 64-bit safe ctypes DWM styling for all 10 themes + official Win32 Taskbar/Titlebar Icon binding
2. Asset resolver (PyInstaller frozen & dev compatible) for transparent official app icon PNG/ICO
3. Supersampled PIL visual components matching the Anthracite + Indigo/Purple/Blue UI design:
   - Hero Welcome Silk-Wave Banner (`get_hero_banner`)
   - Smooth Ring Donut Storage Chart (`get_donut_chart`)
   - Smooth Glowing Area/Curve Storage Chart (`get_area_sparkline`)
   - Colorful Rounded Folder Tiles (`get_folder_tile_icon`)
   - Glowing AI Tools Folder & Wand Artwork (`get_ai_tools_art`)
   - High-contrast Icon Orbs (`get_glass_orb`)
"""

import os
import sys
import math
import ctypes
from ctypes import wintypes
import tkinter as tk
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import customtkinter as ctk
from theme import FluentTheme


def resolve_asset_path(*parts) -> str:
    """Hem normal çalışma hem PyInstaller frozen modda asset/ikon dosyalarının yolunu çözer."""
    candidates = []
    if getattr(sys, 'frozen', False):
        meipass = getattr(sys, '_MEIPASS', None)
        if meipass:
            candidates.append(os.path.join(meipass, *parts))
        candidates.append(os.path.join(os.path.dirname(sys.executable), *parts))
        candidates.append(os.path.join(os.path.dirname(sys.executable), '_internal', *parts))
    base_dir = os.path.dirname(os.path.abspath(__file__))
    candidates.append(os.path.join(base_dir, *parts))
    for p in candidates:
        if os.path.exists(p):
            return p
    return candidates[-1]


class ACCENT_POLICY(ctypes.Structure):
    _fields_ = [
        ("AccentState", ctypes.c_int),
        ("AccentFlags", ctypes.c_int),
        ("GradientColor", ctypes.c_uint),
        ("AnimationId", ctypes.c_int),
    ]


class WINDOWCOMPOSITIONATTRIBDATA(ctypes.Structure):
    _fields_ = [
        ("Attribute", ctypes.c_int),
        ("Data", ctypes.POINTER(ACCENT_POLICY)),
        ("SizeOfData", ctypes.c_size_t),
    ]


_user32 = ctypes.windll.user32
_dwmapi = ctypes.windll.dwmapi
_shell32 = ctypes.windll.shell32

try:
    _user32.GetParent.argtypes = [wintypes.HWND]
    _user32.GetParent.restype = wintypes.HWND
    _dwmapi.DwmSetWindowAttribute.argtypes = [
        wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD
    ]
    _dwmapi.DwmSetWindowAttribute.restype = ctypes.c_long
    _user32.LoadImageW.argtypes = [
        wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
        ctypes.c_int, ctypes.c_int, wintypes.UINT
    ]
    _user32.LoadImageW.restype = wintypes.HANDLE
    _user32.SendMessageW.argtypes = [
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
    ]
    _user32.SendMessageW.restype = ctypes.c_ssize_t
except Exception:
    pass


class WindowsGlassCompositor:
    DWMWA_USE_IMMERSIVE_DARK_MODE = 20
    DWMWA_WINDOW_CORNER_PREFERENCE = 33
    DWMWA_BORDER_COLOR = 34
    DWMWA_CAPTION_COLOR = 35
    DWMWA_SYSTEMBACKDROP_TYPE = 38

    DWMWCP_ROUND = 2
    DWMSBT_NONE = 1
    DWMSBT_MAINWINDOW = 2

    WCA_ACCENT_POLICY = 19
    ACCENT_DISABLED = 0
    ACCENT_ENABLE_ACRYLICBLURBEHIND = 4

    WM_SETICON = 0x0080
    WM_SETREDRAW = 0x000B
    RDW_INVALIDATE = 0x0001
    RDW_ALLCHILDREN = 0x0080
    RDW_UPDATENOW = 0x0100
    ICON_SMALL = 0
    ICON_BIG = 1
    IMAGE_ICON = 1
    LR_LOADFROMFILE = 0x00000010

    @classmethod
    def begin_batch_paint(cls, root_window):
        """
        Win32 WM_SETREDRAW(FALSE): Toplu widget oluşturma/tema değişimi sırasında
        ara siyah kare ve titremeyi (flicker) tamamen dondurur.
        """
        hwnd = cls.get_hwnd(root_window)
        if hwnd:
            try:
                _user32.SendMessageW(hwnd, cls.WM_SETREDRAW, 0, 0)
            except Exception:
                pass
        return hwnd

    @classmethod
    def end_batch_paint(cls, root_window, hwnd: int = 0):
        """Win32 WM_SETREDRAW(TRUE) + tek seferde atomik yeniden çizim."""
        hwnd = hwnd or cls.get_hwnd(root_window)
        if hwnd:
            try:
                _user32.SendMessageW(hwnd, cls.WM_SETREDRAW, 1, 0)
                _user32.RedrawWindow(
                    hwnd, None, None,
                    cls.RDW_INVALIDATE | cls.RDW_ALLCHILDREN | cls.RDW_UPDATENOW
                )
            except Exception:
                pass

    @classmethod
    def set_app_user_model_id(cls, app_id: str = "Venarus.SmartFileOrganizer.2.2"):
        """Windows 11 görev çubuğunun Python yerine özel uygulama ikonumuzu göstermesini sağlar."""
        try:
            _shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
        except Exception:
            pass

    @classmethod
    def get_hwnd(cls, tk_widget) -> int:
        try:
            wid = tk_widget.winfo_id()
            parent = _user32.GetParent(wid)
            return int(parent) if parent else int(wid)
        except Exception:
            return 0

    @classmethod
    def apply_window_icon(cls, root_window) -> bool:
        """
        Çoklu çözünürlüklü app_icon.ico dosyasını hem Tk pencere başlığına hem de
        Win32 WM_SETICON (ICON_SMALL + ICON_BIG) ile Windows 11 görev çubuğuna bağlar.
        """
        ico_path = resolve_asset_path("app_icon.ico")
        if not os.path.exists(ico_path):
            ico_path = resolve_asset_path("assets", "app_icon.ico")
        if not os.path.exists(ico_path):
            return False

        ok_any = False
        try:
            root_window.iconbitmap(default=ico_path)
            ok_any = True
        except Exception:
            try:
                root_window.iconbitmap(ico_path)
                ok_any = True
            except Exception:
                pass

        hwnd = cls.get_hwnd(root_window)
        if hwnd:
            try:
                h_small = _user32.LoadImageW(None, ico_path, cls.IMAGE_ICON, 32, 32, cls.LR_LOADFROMFILE)
                h_big = _user32.LoadImageW(None, ico_path, cls.IMAGE_ICON, 256, 256, cls.LR_LOADFROMFILE)
                if h_small:
                    _user32.SendMessageW(hwnd, cls.WM_SETICON, cls.ICON_SMALL, h_small)
                    ok_any = True
                if h_big:
                    _user32.SendMessageW(hwnd, cls.WM_SETICON, cls.ICON_BIG, h_big)
                    ok_any = True
            except Exception:
                pass
        return ok_any

    @classmethod
    def apply_glass_window(cls, root_window, theme_mode: str = 'obsidian', glass_opacity: float = 1.0):
        try:
            root_window.attributes("-alpha", 1.0)
        except Exception:
            pass

        hwnd = cls.get_hwnd(root_window)
        if not hwnd:
            return False

        try:
            is_dark = 1 if FluentTheme.is_dark(theme_mode) else 0
            use_glass = FluentTheme.is_glass(theme_mode)

            dark_val = ctypes.c_int(is_dark)
            _dwmapi.DwmSetWindowAttribute(
                hwnd, cls.DWMWA_USE_IMMERSIVE_DARK_MODE,
                ctypes.byref(dark_val), ctypes.sizeof(dark_val)
            )

            round_val = ctypes.c_int(cls.DWMWCP_ROUND)
            _dwmapi.DwmSetWindowAttribute(
                hwnd, cls.DWMWA_WINDOW_CORNER_PREFERENCE,
                ctypes.byref(round_val), ctypes.sizeof(round_val)
            )

            bg_hex = FluentTheme.c('bg_secondary', theme_mode)
            border_hex = FluentTheme.c('border', theme_mode)
            caption_color = ctypes.c_uint(FluentTheme.hex_to_colorref(bg_hex))
            border_color = ctypes.c_uint(FluentTheme.hex_to_colorref(border_hex))

            _dwmapi.DwmSetWindowAttribute(
                hwnd, cls.DWMWA_CAPTION_COLOR,
                ctypes.byref(caption_color), ctypes.sizeof(caption_color)
            )
            _dwmapi.DwmSetWindowAttribute(
                hwnd, cls.DWMWA_BORDER_COLOR,
                ctypes.byref(border_color), ctypes.sizeof(border_color)
            )

            backdrop_val = ctypes.c_int(cls.DWMSBT_MAINWINDOW if use_glass else cls.DWMSBT_NONE)
            _dwmapi.DwmSetWindowAttribute(
                hwnd, cls.DWMWA_SYSTEMBACKDROP_TYPE,
                ctypes.byref(backdrop_val), ctypes.sizeof(backdrop_val)
            )

            policy = ACCENT_POLICY()
            if use_glass:
                alpha_byte = int(max(210, min(250, round(float(glass_opacity) * 245))))
                rgb_part = FluentTheme.hex_to_colorref(FluentTheme.c('bg_primary', theme_mode))
                policy.AccentState = cls.ACCENT_ENABLE_ACRYLICBLURBEHIND
                policy.AccentFlags = 2
                policy.GradientColor = ctypes.c_uint((alpha_byte << 24) | rgb_part)
            else:
                policy.AccentState = cls.ACCENT_DISABLED
                policy.AccentFlags = 0
                policy.GradientColor = ctypes.c_uint(0)
            policy.AnimationId = 0

            data = WINDOWCOMPOSITIONATTRIBDATA()
            data.Attribute = cls.WCA_ACCENT_POLICY
            data.Data = ctypes.pointer(policy)
            data.SizeOfData = ctypes.sizeof(policy)
            _user32.SetWindowCompositionAttribute(wintypes.HWND(hwnd), ctypes.byref(data))
            return True
        except Exception:
            return False


class GlassArtEngine:
    """
    Yüksek DPI destekli kurumsal logo, Hero Wave Banner, Donut Disk Grafiği,
    Alan Eğrisi Grafiği ve renkli klasör kart ikonları üreteci.
    """
    _cache = {}
    _pil_cache = {}
    _pil_logo = None

    @classmethod
    def clear_cache(cls):
        cls._cache.clear()

    @classmethod
    def prewarm_async(cls, theme_mode: str = 'obsidian'):
        """Açılışta logo ve temel PIL varlıklarını arka planda önceden ısıtır."""
        import threading
        def _warm():
            try:
                cls.get_app_logo_pil(80)
                cls.get_app_logo_pil(64)
            except Exception:
                pass
        threading.Thread(target=_warm, daemon=True).start()

    @classmethod
    def _put(cls, key, val):
        if len(cls._cache) > 180:
            cls._cache.clear()
        cls._cache[key] = val
        return val

    @classmethod
    def get_app_logo_pil(cls, size: int = 64) -> Image.Image:
        """Resmi şeffaf arka planlı uygulama logosunu PIL.Image olarak döndürür (Sistem Tepsisi vb. için)."""
        if cls._pil_logo is None:
            for rel in [("assets", "app_icon_256.png"), ("assets", "logo.png"), ("assets", "app_icon_source.png")]:
                p = resolve_asset_path(*rel)
                if os.path.exists(p):
                    try:
                        with Image.open(p) as im:
                            cls._pil_logo = im.convert("RGBA").copy()
                        break
                    except Exception:
                        pass
        if cls._pil_logo is not None:
            return cls._pil_logo.resize((size, size), Image.Resampling.LANCZOS)
        # Fallback
        img = Image.new("RGBA", (size, size), (79, 70, 229, 255))
        return img

    @classmethod
    def get_app_logo(cls, size: int = 38) -> ctk.CTkImage:
        """Resmi şeffaf uygulama logosunu yüksek DPI CTkImage olarak döndürür."""
        key = (id(tk._default_root), "app_logo", size)
        if key in cls._cache:
            return cls._cache[key]
        pil = cls.get_app_logo_pil(size * 2)
        ctk_img = ctk.CTkImage(light_image=pil, dark_image=pil, size=(size, size))
        return cls._put(key, ctk_img)

    @classmethod
    def get_hero_banner(cls, width: int = 960, height: int = 112, theme_mode: str = 'obsidian', variant: str = 'wave') -> ctk.CTkImage:
        """Referans tasarımdaki akıcı indigo/mor/mavi ipek dalga (silk wave) karşılama bannerı."""
        tid = FluentTheme.normalize_theme_id(theme_mode)
        key = (id(tk._default_root), "hero", width, height, tid, variant)
        if key in cls._cache:
            return cls._cache[key]

        dark = FluentTheme.is_dark(tid)
        w_low, h_low = max(240, width // 2), max(56, height // 2)
        base_rgb = FluentTheme.hex_to_rgb(FluentTheme.c('bg_card', tid))
        acc1 = FluentTheme.hex_to_rgb(FluentTheme.c('accent', tid))
        acc2 = FluentTheme.hex_to_rgb(FluentTheme.c('accent_violet', tid))
        acc3 = FluentTheme.hex_to_rgb(FluentTheme.c('info', tid))

        img = Image.new("RGBA", (w_low, h_low), (*base_rgb, 255))
        overlay = Image.new("RGBA", (w_low, h_low), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)

        # Sağ-orta bölgeden akan mor/indigo/mavi ışık dalgaları
        a_mul = 1.0 if dark else 0.45
        d.ellipse((w_low * 0.36, -h_low * 0.8, w_low * 0.82, h_low * 1.45), fill=(*acc2, int(135 * a_mul)))
        d.ellipse((w_low * 0.52, -h_low * 0.5, w_low * 0.98, h_low * 1.65), fill=(*acc1, int(145 * a_mul)))
        d.ellipse((w_low * 0.68, h_low * 0.05, w_low * 1.08, h_low * 1.5), fill=(*acc3, int(95 * a_mul)))
        d.ellipse((-w_low * 0.08, h_low * 0.25, w_low * 0.35, h_low * 1.7), fill=(*acc1, int(65 * a_mul)))

        blurred = overlay.filter(ImageFilter.GaussianBlur(radius=16))
        combined = Image.alpha_composite(img, blurred)

        # İpek dalga kurdeleleri (silk ribbons)
        ribbon = Image.new("RGBA", (w_low, h_low), (0, 0, 0, 0))
        rd = ImageDraw.Draw(ribbon)
        for wave_idx, (amp, phase, col, a_val, lw) in enumerate([
            (h_low * 0.28, 0.2, acc2, int(125 * a_mul), 7),
            (h_low * 0.22, 1.4, acc3, int(105 * a_mul), 5),
            (h_low * 0.18, 2.5, (255, 255, 255), int(48 * a_mul), 2),
        ]):
            pts = []
            for x in range(int(w_low * 0.30), w_low + 4, 6):
                t = (x - w_low * 0.30) / max(1.0, w_low * 0.70)
                y = h_low * 0.52 + math.sin(t * math.pi * 2.1 + phase) * amp
                pts.append((x, y))
            if len(pts) > 1:
                rd.line(pts, fill=(*col, a_val), width=lw, joint="curve")
        ribbon_blur = ribbon.filter(ImageFilter.GaussianBlur(radius=3))
        combined = Image.alpha_composite(combined, ribbon_blur)

        full_img = combined.resize((width, height), Image.Resampling.BICUBIC)
        ctk_img = ctk.CTkImage(light_image=full_img, dark_image=full_img, size=(width, height))
        return cls._put(key, ctk_img)

    @classmethod
    def get_donut_chart(
        cls,
        percent: float,
        center_top: str = "%68",
        center_sub: str = "",
        size: int = 112,
        theme_mode: str = 'obsidian',
        bg_token: str = 'bg_card',
        ring_width: int = 11,
        use_cache: bool = True
    ) -> ctk.CTkImage:
        """
        Süper-örneklemeli (2x AA) pürüzsüz gradient Donut Depolama Grafiği.
        Hem sol kenar çubuğundaki 'Depolama Kullanımı' hem Dashboard 'Depolama Durumu' kartında kullanılır.
        """
        tid = FluentTheme.normalize_theme_id(theme_mode)
        pct_clamped = max(0.0, min(100.0, float(percent)))
        pct_key = round(pct_clamped, 1)
        key = (id(tk._default_root), "donut", pct_key, center_top, center_sub, size, tid, bg_token, ring_width)
        if use_cache and key in cls._cache:
            return cls._cache[key]

        scale = 2
        s = size * scale
        pad = 5 * scale
        rw = ring_width * scale

        bg_rgb = FluentTheme.hex_to_rgb(FluentTheme.c(bg_token, tid))
        track_rgb = FluentTheme.hex_to_rgb(FluentTheme.c('border', tid))
        c1 = FluentTheme.hex_to_rgb(FluentTheme.c('info', tid))
        c2 = FluentTheme.hex_to_rgb(FluentTheme.c('accent_violet', tid))
        txt_p = FluentTheme.hex_to_rgb(FluentTheme.c('text_primary', tid))
        txt_m = FluentTheme.hex_to_rgb(FluentTheme.c('text_muted', tid))

        img = Image.new("RGBA", (s, s), (*bg_rgb, 255))
        d = ImageDraw.Draw(img)

        bbox = (pad, pad, s - pad, s - pad)
        # Arka halka (track)
        d.arc(bbox, start=0, end=360, fill=(*track_rgb, 140), width=rw)

        # Gradient dolgulu ilerleme yayı (segmentlerle yumuşak geçiş)
        sweep = max(3.0, 360.0 * (pct_clamped / 100.0))
        segs = max(8, int(sweep / 4.0))
        start_deg = -90.0
        for i in range(segs):
            t = i / max(1, segs - 1)
            r = int(c1[0] + (c2[0] - c1[0]) * t)
            g = int(c1[1] + (c2[1] - c1[1]) * t)
            b = int(c1[2] + (c2[2] - c1[2]) * t)
            a0 = start_deg + (sweep * i / segs)
            a1 = start_deg + (sweep * (i + 1.4) / segs)
            d.arc(bbox, start=a0, end=min(start_deg + sweep, a1), fill=(r, g, b, 255), width=rw)

        # Merkez metinler (yalnızca center_top doluysa çiz — aktif tipografi presetine uyumlu)
        if center_top:
            try:
                f_big = ImageFont.truetype(FluentTheme.get_pil_font_path(bold=True), int(size * 0.205 * scale))
                f_sub = ImageFont.truetype(FluentTheme.get_pil_font_path(bold=False), int(size * 0.112 * scale))
            except Exception:
                try:
                    f_big = ImageFont.truetype("segoeuib.ttf", int(size * 0.21 * scale))
                    f_sub = ImageFont.truetype("segoeui.ttf", int(size * 0.115 * scale))
                except Exception:
                    f_big = ImageFont.load_default()
                    f_sub = ImageFont.load_default()

            cx, cy = s // 2, s // 2
            if center_sub:
                d.text((cx, cy - int(size * 0.08 * scale)), center_top, fill=(*txt_p, 255), font=f_big, anchor="mm")
                d.text((cx, cy + int(size * 0.12 * scale)), center_sub, fill=(*txt_m, 255), font=f_sub, anchor="mm")
            else:
                d.text((cx, cy), center_top, fill=(*txt_p, 255), font=f_big, anchor="mm")

        final = img.resize((size, size), Image.Resampling.LANCZOS)
        ctk_img = ctk.CTkImage(light_image=final, dark_image=final, size=(size, size))
        return cls._put(key, ctk_img) if use_cache else ctk_img

    @classmethod
    def get_area_sparkline(cls, values: list, width: int = 230, height: int = 92, theme_mode: str = 'obsidian') -> ctk.CTkImage:
        """
        Gerçek kategori boyutlarından süper-örneklemeli, mor-indigo parıltılı
        alan/eğri grafiği (referans tasarımdaki Depolama Durumu eğrisi) üretir.
        """
        tid = FluentTheme.normalize_theme_id(theme_mode)
        clean_vals = [max(0.0, float(v)) for v in (values or [])]
        if len(clean_vals) < 4:
            clean_vals = clean_vals + [0.15] * (4 - len(clean_vals))
        sig = tuple(round(v, 2) for v in clean_vals[:10])
        key = (id(tk._default_root), "spark", sig, width, height, tid)
        if key in cls._cache:
            return cls._cache[key]

        scale = 2
        w, h = width * scale, height * scale
        bg_rgb = FluentTheme.hex_to_rgb(FluentTheme.c('bg_card', tid))
        line_rgb = FluentTheme.hex_to_rgb(FluentTheme.c('accent_violet', tid))
        glow_rgb = FluentTheme.hex_to_rgb(FluentTheme.c('accent', tid))
        grid_rgb = FluentTheme.hex_to_rgb(FluentTheme.c('border_subtle', tid))

        img = Image.new("RGBA", (w, h), (*bg_rgb, 255))
        d = ImageDraw.Draw(img)

        # İnce yatay kılavuz çizgileri
        for gy in (int(h * 0.30), int(h * 0.62)):
            d.line([(0, gy), (w, gy)], fill=(*grid_rgb, 120), width=1)

        # Değerleri eğri için soldan sağa yükselen dalgalı forma normalize et (gerçek veriye orantılı)
        vmax = max(clean_vals) or 1.0
        norm = [0.12 + 0.78 * (v / vmax) for v in reversed(clean_vals[:8])]
        n = len(norm)

        # Kosinüs interpolasyonuyla pürüzsüz noktalar üret
        pts = []
        pad_x = 4 * scale
        usable_w = w - 2 * pad_x
        samples = 48
        for s_i in range(samples + 1):
            u = s_i / float(samples) * (n - 1)
            i0 = min(n - 2, int(u))
            frac = u - i0
            mu = (1.0 - math.cos(frac * math.pi)) * 0.5
            val = norm[i0] * (1.0 - mu) + norm[i0 + 1] * mu
            px = pad_x + (s_i / float(samples)) * usable_w
            py = h - (val * (h - 14 * scale) + 6 * scale)
            pts.append((px, py))

        # Alt alan dolgusu (gradient fade)
        fill_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fill_layer)
        poly = [(pts[0][0], h)] + pts + [(pts[-1][0], h)]
        fd.polygon(poly, fill=(*glow_rgb, 68))

        # Yumuşak dikey solma maskesi
        grad = Image.new("L", (1, h))
        for y_i in range(h):
            grad.putpixel((0, y_i), int(235 * (1.0 - (y_i / float(h)) * 0.82)))
        grad = grad.resize((w, h))
        r_ch, g_ch, b_ch, a_ch = fill_layer.split()
        from PIL import ImageChops
        fill_layer = Image.merge("RGBA", (r_ch, g_ch, b_ch, ImageChops.multiply(a_ch, grad)))
        img = Image.alpha_composite(img, fill_layer)

        # Parlayan eğri çizgisi
        glow_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow_layer)
        gd.line(pts, fill=(*line_rgb, 180), width=6, joint="curve")
        glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=4))
        img = Image.alpha_composite(img, glow_layer)

        d2 = ImageDraw.Draw(img)
        d2.line(pts, fill=(*line_rgb, 255), width=4, joint="curve")

        final = img.resize((width, height), Image.Resampling.LANCZOS)
        ctk_img = ctk.CTkImage(light_image=final, dark_image=final, size=(width, height))
        return cls._put(key, ctk_img)

    @classmethod
    def get_folder_tile_icon(cls, color_hex: str, size: int = 44, theme_mode: str = 'obsidian') -> ctk.CTkImage:
        """Referans tasarımdaki 'Hızlı Erişim' için canlı renkli 3D klasör ikonu üretir."""
        tid = FluentTheme.normalize_theme_id(theme_mode)
        key = (id(tk._default_root), "ftile", color_hex, size, tid)
        if key in cls._cache:
            return cls._cache[key]

        scale = 3
        s = size * scale
        r, g, b = FluentTheme.hex_to_rgb(color_hex)
        dark_r, dark_g, dark_b = int(r * 0.68), int(g * 0.68), int(b * 0.68)
        light_r, light_g, light_b = min(255, int(r * 1.22 + 20)), min(255, int(g * 1.22 + 20)), min(255, int(b * 1.22 + 20))

        img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)

        # Arka klasör kulakçığı (tab)
        d.rounded_rectangle((int(s * 0.10), int(s * 0.16), int(s * 0.50), int(s * 0.44)), radius=int(s * 0.08), fill=(dark_r, dark_g, dark_b, 255))
        d.rounded_rectangle((int(s * 0.10), int(s * 0.24), int(s * 0.90), int(s * 0.80)), radius=int(s * 0.12), fill=(dark_r, dark_g, dark_b, 255))
        # Ön klasör kapağı
        d.rounded_rectangle((int(s * 0.10), int(s * 0.34), int(s * 0.90), int(s * 0.84)), radius=int(s * 0.12), fill=(r, g, b, 255))
        # Üst parlaklık çizgisi
        d.line([(int(s * 0.18), int(s * 0.37)), (int(s * 0.82), int(s * 0.37))], fill=(light_r, light_g, light_b, 220), width=max(2, int(s * 0.025)))

        final = img.resize((size, size), Image.Resampling.LANCZOS)
        ctk_img = ctk.CTkImage(light_image=final, dark_image=final, size=(size, size))
        return cls._put(key, ctk_img)

    @classmethod
    def get_ai_tools_art(cls, size: int = 118, theme_mode: str = 'obsidian') -> ctk.CTkImage:
        """Referans tasarımdaki 'AI Araçları' kartının sağ tarafı için parlayan indigo klasör/logo görseli."""
        tid = FluentTheme.normalize_theme_id(theme_mode)
        key = (id(tk._default_root), "ai_art", size, tid)
        if key in cls._cache:
            return cls._cache[key]

        bg_rgb = FluentTheme.hex_to_rgb(FluentTheme.c('bg_card', tid))
        acc = FluentTheme.hex_to_rgb(FluentTheme.c('accent_violet', tid))
        s = size * 2
        canvas = Image.new("RGBA", (s, s), (*bg_rgb, 255))
        glow = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.ellipse((int(s * 0.10), int(s * 0.15), int(s * 0.90), int(s * 0.90)), fill=(*acc, 105))
        glow = glow.filter(ImageFilter.GaussianBlur(radius=18))
        canvas = Image.alpha_composite(canvas, glow)

        logo = cls.get_app_logo_pil(int(s * 0.72))
        off = (s - logo.width) // 2
        canvas.paste(logo, (off, off), logo)

        final = canvas.resize((size, size), Image.Resampling.LANCZOS)
        ctk_img = ctk.CTkImage(light_image=final, dark_image=final, size=(size, size))
        return cls._put(key, ctk_img)

    @classmethod
    def get_glass_orb(cls, size: int = 42, color_hex: str = "#6366F1", theme_mode: str = 'obsidian') -> ctk.CTkImage:
        tid = FluentTheme.normalize_theme_id(theme_mode)
        key = (id(tk._default_root), "orb", size, color_hex, tid)
        if key in cls._cache:
            return cls._cache[key]

        scale = 2
        s = size * scale
        base_r, base_g, base_b = FluentTheme.hex_to_rgb(FluentTheme.c('bg_card_secondary', tid))
        r, g, b = FluentTheme.hex_to_rgb(color_hex)

        img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)

        blended_r = int(base_r * 0.68 + r * 0.32)
        blended_g = int(base_g * 0.68 + g * 0.32)
        blended_b = int(base_b * 0.68 + b * 0.32)

        d.rounded_rectangle(
            (2, 2, s - 3, s - 3),
            radius=int(s * 0.28),
            fill=(blended_r, blended_g, blended_b, 255),
            outline=(r, g, b, 215),
            width=2
        )
        d.line([(int(s * 0.25), 4), (int(s * 0.75), 4)], fill=(255, 255, 255, 115), width=2)

        final_img = img.resize((size, size), Image.Resampling.LANCZOS)
        ctk_img = ctk.CTkImage(light_image=final_img, dark_image=final_img, size=(size, size))
        return cls._put(key, ctk_img)
