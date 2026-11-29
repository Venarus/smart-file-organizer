"""
Smart File Organizer v2.2 — Hybrid Premium Icon & Full-Color Emoji Engine (icon_engine.py)
Solves Tkinter's legacy GDI monochrome emoji limitation on Windows 11 via:
1. Full-Color Microsoft Fluent Emojis (`IconEngine.emoji` & `IconEngine.orb_emoji`):
   Renders C:\\Windows\\Fonts\\seguiemj.ttf with Pillow `embedded_color=True` (2x AA)
   into true full-color transparent RGBA CTkImage / tk.PhotoImage assets.
2. Crisp Lucide/Fluent Vector UI Icons (`IconEngine.vector`):
   4x supersampled anti-aliased stroke/fill icons tinted dynamically to any theme color
   for sidebar navigation, top bar controls, buttons, and sub-navigation pills.
"""

import os
import math
import tkinter as tk
from PIL import Image, ImageDraw, ImageFont, ImageTk
import customtkinter as ctk
from theme import FluentTheme


def _find_emoji_font() -> str:
    for p in (
        r"C:\Windows\Fonts\seguiemj.ttf",
        os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "seguiemj.ttf"),
    ):
        if os.path.exists(p):
            return p
    return "seguiemj.ttf"


_EMOJI_FONT_PATH = _find_emoji_font()


class IconEngine:
    _pil_emoji_cache = {}   # (char, px) -> PIL.Image RGBA
    _ctk_cache = {}         # (root_id, ...) -> CTkImage
    _tk_cache = {}          # (root_id, ...) -> ImageTk.PhotoImage
    _pil_font_cache = {}    # px -> ImageFont

    @classmethod
    def clear_cache(cls):
        cls._ctk_cache.clear()
        cls._tk_cache.clear()

    @classmethod
    def _put(cls, cache_dict: dict, key, value, limit: int = 320):
        if len(cache_dict) > limit:
            cache_dict.clear()
        cache_dict[key] = value
        return value

    @classmethod
    def _get_emoji_font(cls, px: int):
        f = cls._pil_font_cache.get(px)
        if f is None:
            f = ImageFont.truetype(_EMOJI_FONT_PATH, px)
            cls._pil_font_cache[px] = f
        return f

    # =========================================================================
    # 1. FULL-COLOR WINDOWS 11 FLUENT EMOJI RENDERER (seguiemj.ttf embedded_color)
    # =========================================================================
    @classmethod
    def emoji_pil(cls, char: str, size: int = 24) -> Image.Image:
        """Windows 11 tam renkli Fluent emojisini kırpılmış ve ortalanmış RGBA PIL.Image olarak üretir."""
        key = (char, int(size))
        cached = cls._pil_emoji_cache.get(key)
        if cached is not None:
            return cached

        # 2x süper-örnekleme (en az 48px taban ile keskin COLR/CPAL çizimi)
        render_px = max(48, int(size) * 2)
        canvas_sz = int(render_px * 1.6)
        canvas = Image.new("RGBA", (canvas_sz, canvas_sz), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)

        try:
            font = cls._get_emoji_font(render_px)
            draw.text((canvas_sz // 2, canvas_sz // 2), char, font=font, anchor="mm", embedded_color=True)
        except Exception:
            try:
                font = cls._get_emoji_font(render_px)
                draw.text((render_px // 4, render_px // 4), char, font=font, embedded_color=True)
            except Exception:
                pass

        # Şeffaf kenarları kırp ve kare tuvale orantılı ortala (sıfır kesilme)
        bbox = canvas.getbbox()
        out_s = int(size) * 2
        out = Image.new("RGBA", (out_s, out_s), (0, 0, 0, 0))
        if bbox:
            cropped = canvas.crop(bbox)
            cw, ch = cropped.size
            max_side = max(cw, ch, 1)
            target_inner = int(out_s * 0.90)
            nw = max(1, int(round(cw * target_inner / max_side)))
            nh = max(1, int(round(ch * target_inner / max_side)))
            resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)
            ox = (out_s - nw) // 2
            oy = (out_s - nh) // 2
            out.paste(resized, (ox, oy), resized)

        final = out.resize((int(size), int(size)), Image.Resampling.LANCZOS)
        return cls._put(cls._pil_emoji_cache, key, final, limit=240)

    @classmethod
    def emoji(cls, char: str, size: int = 20, as_tk: bool = False):
        """Tam renkli Windows 11 Fluent emojisini CTkImage veya tk.PhotoImage olarak döndürür."""
        root_id = id(tk._default_root)
        if as_tk:
            key = (root_id, "tk_emj", char, int(size))
            if key in cls._tk_cache:
                return cls._tk_cache[key]
            pil = cls.emoji_pil(char, int(size))
            tk_img = ImageTk.PhotoImage(pil)
            return cls._put(cls._tk_cache, key, tk_img)

        key = (root_id, "emj", char, int(size))
        if key in cls._ctk_cache:
            return cls._ctk_cache[key]
        # Yüksek DPI netliği için 2x PIL üretip size=(size, size) olarak ver
        pil_2x = cls.emoji_pil(char, int(size) * 2)
        ctk_img = ctk.CTkImage(light_image=pil_2x, dark_image=pil_2x, size=(int(size), int(size)))
        return cls._put(cls._ctk_cache, key, ctk_img)

    @classmethod
    def orb_emoji(cls, char: str, size: int = 44, color_hex: str = "#4F46E5", theme_mode: str = "obsidian") -> ctk.CTkImage:
        """Parlayan cam küre (orb) içine gömülü tam renkli Windows 11 Fluent emoji kart ikonu."""
        tid = FluentTheme.normalize_theme_id(theme_mode)
        root_id = id(tk._default_root)
        key = (root_id, "orb_emj", char, int(size), color_hex, tid)
        if key in cls._ctk_cache:
            return cls._ctk_cache[key]

        scale = 2
        s = int(size) * scale
        base_r, base_g, base_b = FluentTheme.hex_to_rgb(FluentTheme.c('bg_card_secondary', tid))
        r, g, b = FluentTheme.hex_to_rgb(color_hex)

        img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)

        br = int(base_r * 0.65 + r * 0.35)
        bg = int(base_g * 0.65 + g * 0.35)
        bb = int(base_b * 0.65 + b * 0.35)

        d.rounded_rectangle(
            (2, 2, s - 3, s - 3),
            radius=int(s * 0.28),
            fill=(br, bg, bb, 255),
            outline=(r, g, b, 220),
            width=2
        )
        d.line([(int(s * 0.24), 4), (int(s * 0.76), 4)], fill=(255, 255, 255, 110), width=2)

        emj_sz = int(s * 0.56)
        emj_pil = cls.emoji_pil(char, emj_sz)
        off = (s - emj_sz) // 2
        img.paste(emj_pil, (off, off), emj_pil)

        ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(int(size), int(size)))
        return cls._put(cls._ctk_cache, key, ctk_img)

    # =========================================================================
    # 2. CRISP LUCIDE / FLUENT VECTOR UI ICONS (4x Supersampled Anti-Aliased)
    # =========================================================================
    @classmethod
    def vector(cls, name: str, size: int = 18, color: str = "#CBD5E1") -> ctk.CTkImage:
        """Referans tasarıma uygun 4x süper-örneklemeli, temaya duyarlı vektör UI ikonu."""
        root_id = id(tk._default_root)
        key = (root_id, "vec", name, int(size), color)
        if key in cls._ctk_cache:
            return cls._ctk_cache[key]

        scale = 2
        s = int(size) * scale
        r, g, b = FluentTheme.hex_to_rgb(color)
        col = (r, g, b, 255)
        soft = (r, g, b, 64)
        lw = max(2, int(round(s * 0.085)))

        img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)

        def pt(fx, fy):
            return (fx * s, fy * s)

        if name == "home":
            # Ev çatısı + gövde
            d.polygon([pt(0.14, 0.48), pt(0.50, 0.16), pt(0.86, 0.48)], outline=col, fill=soft)
            d.line([pt(0.14, 0.48), pt(0.50, 0.16), pt(0.86, 0.48)], fill=col, width=lw, joint="curve")
            d.rounded_rectangle([s * 0.24, s * 0.44, s * 0.76, s * 0.84], radius=s * 0.08, outline=col, fill=soft, width=lw)
            d.line([pt(0.42, 0.84), pt(0.42, 0.62), pt(0.58, 0.62), pt(0.58, 0.84)], fill=col, width=lw)

        elif name == "tidy":
            # Sihirli düzenleyici ızgara + parıltı
            d.rounded_rectangle([s * 0.15, s * 0.15, s * 0.46, s * 0.46], radius=s * 0.08, outline=col, fill=soft, width=lw)
            d.rounded_rectangle([s * 0.54, s * 0.15, s * 0.85, s * 0.46], radius=s * 0.08, outline=col, width=lw)
            d.rounded_rectangle([s * 0.15, s * 0.54, s * 0.46, s * 0.85], radius=s * 0.08, outline=col, width=lw)
            d.rounded_rectangle([s * 0.54, s * 0.54, s * 0.85, s * 0.85], radius=s * 0.08, outline=col, fill=soft, width=lw)

        elif name == "folder":
            d.rounded_rectangle([s * 0.12, s * 0.20, s * 0.46, s * 0.42], radius=s * 0.07, fill=soft, outline=col, width=lw)
            d.rounded_rectangle([s * 0.12, s * 0.30, s * 0.88, s * 0.82], radius=s * 0.10, fill=soft, outline=col, width=lw)

        elif name == "sparkles":
            # 4 köşeli büyük yıldız + küçük parıltı
            big = [
                pt(0.44, 0.12), pt(0.53, 0.38), pt(0.78, 0.46), pt(0.53, 0.54),
                pt(0.44, 0.80), pt(0.35, 0.54), pt(0.10, 0.46), pt(0.35, 0.38)
            ]
            d.polygon(big, fill=col)
            sm = [
                pt(0.79, 0.14), pt(0.83, 0.24), pt(0.92, 0.27), pt(0.83, 0.30),
                pt(0.79, 0.40), pt(0.75, 0.30), pt(0.66, 0.27), pt(0.75, 0.24)
            ]
            d.polygon(sm, fill=col)

        elif name == "cleaner":
            # Minimal temizlik / çöp kutusu
            d.line([pt(0.18, 0.26), pt(0.82, 0.26)], fill=col, width=lw)
            d.line([pt(0.38, 0.16), pt(0.62, 0.16)], fill=col, width=lw)
            d.rounded_rectangle([s * 0.24, s * 0.26, s * 0.76, s * 0.86], radius=s * 0.09, fill=soft, outline=col, width=lw)
            d.line([pt(0.41, 0.42), pt(0.41, 0.72)], fill=col, width=lw)
            d.line([pt(0.59, 0.42), pt(0.59, 0.72)], fill=col, width=lw)

        elif name == "star":
            pts = []
            for i in range(10):
                ang = math.radians(-90 + i * 36)
                rad = 0.39 if i % 2 == 0 else 0.17
                pts.append((s * (0.50 + rad * math.cos(ang)), s * (0.52 + rad * math.sin(ang))))
            d.polygon(pts, fill=soft, outline=col)
            d.line(pts + [pts[0]], fill=col, width=max(2, lw - 1), joint="curve")

        elif name == "settings":
            # Modern dişli çark (gear)
            cx, cy = s * 0.50, s * 0.50
            for i in range(8):
                ang = math.radians(i * 45)
                x1 = cx + math.cos(ang) * s * 0.28
                y1 = cy + math.sin(ang) * s * 0.28
                x2 = cx + math.cos(ang) * s * 0.40
                y2 = cy + math.sin(ang) * s * 0.40
                d.line([(x1, y1), (x2, y2)], fill=col, width=int(lw * 1.35))
            d.ellipse([s * 0.22, s * 0.22, s * 0.78, s * 0.78], fill=soft, outline=col, width=lw)
            d.ellipse([s * 0.38, s * 0.38, s * 0.62, s * 0.62], fill=(0, 0, 0, 0), outline=col, width=lw)

        elif name == "search":
            d.ellipse([s * 0.16, s * 0.16, s * 0.68, s * 0.68], outline=col, width=lw)
            d.line([pt(0.61, 0.61), pt(0.86, 0.86)], fill=col, width=int(lw * 1.15))

        elif name == "bell":
            d.arc([s * 0.22, s * 0.16, s * 0.78, s * 0.72], start=180, end=360, fill=col, width=lw)
            d.line([pt(0.22, 0.44), pt(0.22, 0.68), pt(0.15, 0.74), pt(0.85, 0.74), pt(0.78, 0.68), pt(0.78, 0.44)], fill=col, width=lw)
            d.arc([s * 0.38, s * 0.72, s * 0.62, s * 0.88], start=0, end=180, fill=col, width=lw)

        elif name == "sun":
            d.ellipse([s * 0.30, s * 0.30, s * 0.70, s * 0.70], fill=soft, outline=col, width=lw)
            cx, cy = s * 0.50, s * 0.50
            for i in range(8):
                ang = math.radians(i * 45)
                d.line([
                    (cx + math.cos(ang) * s * 0.29, cy + math.sin(ang) * s * 0.29),
                    (cx + math.cos(ang) * s * 0.42, cy + math.sin(ang) * s * 0.42)
                ], fill=col, width=lw)

        elif name == "moon":
            d.ellipse([s * 0.18, s * 0.18, s * 0.82, s * 0.82], fill=col)
            # Hilal kesimi (şeffaf maske)
            cut = Image.new("RGBA", (s, s), (0, 0, 0, 0))
            cd = ImageDraw.Draw(cut)
            cd.ellipse([s * 0.36, s * 0.10, s * 0.94, s * 0.68], fill=(255, 255, 255, 255))
            r_c, g_c, b_c, a_c = img.split()
            _, _, _, cut_a = cut.split()
            from PIL import ImageChops
            new_a = ImageChops.subtract(a_c, cut_a)
            img = Image.merge("RGBA", (r_c, g_c, b_c, new_a))

        elif name == "bolt":
            pts = [pt(0.56, 0.10), pt(0.20, 0.54), pt(0.48, 0.54), pt(0.42, 0.90), pt(0.80, 0.44), pt(0.52, 0.44)]
            d.polygon(pts, fill=col)

        elif name == "eye":
            d.arc([s * 0.10, s * 0.22, s * 0.90, s * 0.78], start=190, end=350, fill=col, width=lw)
            d.arc([s * 0.10, s * 0.22, s * 0.90, s * 0.78], start=10, end=170, fill=col, width=lw)
            d.ellipse([s * 0.37, s * 0.37, s * 0.63, s * 0.63], fill=soft, outline=col, width=lw)

        elif name == "refresh":
            d.arc([s * 0.16, s * 0.16, s * 0.84, s * 0.84], start=35, end=325, fill=col, width=lw)
            d.polygon([pt(0.82, 0.20), pt(0.86, 0.44), pt(0.64, 0.38)], fill=col)

        elif name == "chart":
            d.rounded_rectangle([s * 0.16, s * 0.52, s * 0.32, s * 0.84], radius=s * 0.04, fill=col)
            d.rounded_rectangle([s * 0.42, s * 0.22, s * 0.58, s * 0.84], radius=s * 0.04, fill=col)
            d.rounded_rectangle([s * 0.68, s * 0.38, s * 0.84, s * 0.84], radius=s * 0.04, fill=col)

        elif name == "shield":
            pts = [pt(0.50, 0.12), pt(0.82, 0.24), pt(0.80, 0.56), pt(0.50, 0.88), pt(0.20, 0.56), pt(0.18, 0.24)]
            d.polygon(pts, fill=soft, outline=col)
            d.line(pts + [pts[0]], fill=col, width=lw, joint="curve")

        elif name == "clock":
            d.ellipse([s * 0.14, s * 0.14, s * 0.86, s * 0.86], fill=soft, outline=col, width=lw)
            d.line([pt(0.50, 0.28), pt(0.50, 0.52), pt(0.68, 0.60)], fill=col, width=lw)

        elif name == "media":
            d.rounded_rectangle([s * 0.12, s * 0.20, s * 0.88, s * 0.80], radius=s * 0.10, fill=soft, outline=col, width=lw)
            d.polygon([pt(0.42, 0.36), pt(0.68, 0.50), pt(0.42, 0.64)], fill=col)

        elif name == "music":
            d.line([pt(0.38, 0.72), pt(0.38, 0.24), pt(0.76, 0.18), pt(0.76, 0.64)], fill=col, width=lw)
            d.ellipse([s * 0.20, s * 0.64, s * 0.42, s * 0.84], fill=col)
            d.ellipse([s * 0.58, s * 0.56, s * 0.80, s * 0.76], fill=col)

        elif name == "doc":
            d.rounded_rectangle([s * 0.20, s * 0.12, s * 0.80, s * 0.88], radius=s * 0.09, fill=soft, outline=col, width=lw)
            d.line([pt(0.34, 0.38), pt(0.66, 0.38)], fill=col, width=lw)
            d.line([pt(0.34, 0.56), pt(0.66, 0.56)], fill=col, width=lw)
            d.line([pt(0.34, 0.72), pt(0.54, 0.72)], fill=col, width=lw)

        elif name == "download":
            d.line([pt(0.50, 0.18), pt(0.50, 0.66)], fill=col, width=lw)
            d.line([pt(0.30, 0.48), pt(0.50, 0.68), pt(0.70, 0.48)], fill=col, width=lw, joint="curve")
            d.line([pt(0.20, 0.82), pt(0.80, 0.82)], fill=col, width=lw)

        elif name == "desktop":
            d.rounded_rectangle([s * 0.12, s * 0.18, s * 0.88, s * 0.68], radius=s * 0.08, fill=soft, outline=col, width=lw)
            d.line([pt(0.50, 0.68), pt(0.50, 0.84)], fill=col, width=lw)
            d.line([pt(0.32, 0.84), pt(0.68, 0.84)], fill=col, width=lw)

        elif name == "image":
            d.rounded_rectangle([s * 0.14, s * 0.18, s * 0.86, s * 0.82], radius=s * 0.09, fill=soft, outline=col, width=lw)
            d.ellipse([s * 0.26, s * 0.30, s * 0.40, s * 0.44], fill=col)
            d.polygon([pt(0.20, 0.78), pt(0.46, 0.48), pt(0.62, 0.64), pt(0.72, 0.54), pt(0.82, 0.78)], fill=col)

        elif name == "copy":
            d.rounded_rectangle([s * 0.32, s * 0.14, s * 0.84, s * 0.68], radius=s * 0.08, outline=col, width=lw)
            d.rounded_rectangle([s * 0.16, s * 0.30, s * 0.68, s * 0.84], radius=s * 0.08, fill=soft, outline=col, width=lw)

        else:
            d.ellipse([s * 0.24, s * 0.24, s * 0.76, s * 0.76], fill=soft, outline=col, width=lw)

        # Yüksek DPI CTkImage (2x iç çözünürlük ile jilet keskinliği, sıfır ek resize maliyeti)
        ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(int(size), int(size)))
        return cls._put(cls._ctk_cache, key, ctk_img)
