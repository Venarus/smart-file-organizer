"""
Smart File Organizer v2.2 — Floating Drag & Drop Smart Zone Overlay (drop_zone.py)
When files or folders are dragged onto the app window, displays a sleek, animated
floating modal giving the user explicit, safe control:
1. ✨ AI ile Akıllı Dağıt (organizes into target Folders)
2. 🧹 Derli Toplu Yap (opens folder in Deep Tidy Dry-Run preview)
3. ⭐ Favorilere Ekle (bookmarks dropped items immediately)
4. Vazgeç (does nothing)
"""

import os
import customtkinter as ctk
from theme import FluentTheme
from animation import FluidAnimator
from tags_manager import TagsFavoritesManager


class SmartDropZoneOverlay:
    _active = None

    @classmethod
    def close(cls):
        if cls._active is not None:
            try:
                if cls._active.winfo_exists():
                    cls._active.destroy()
            except Exception:
                pass
            cls._active = None

    @classmethod
    def show(cls, app_window, paths: list, on_organize=None):
        cls.close()
        valid_paths = [p for p in (paths or []) if p and os.path.exists(p)]
        if not valid_paths or not app_window:
            return

        theme_mode = getattr(app_window, 'theme_mode', 'obsidian')
        c = lambda tok: FluentTheme.c(tok, theme_mode)
        f = FluentTheme.font

        dirs = [p for p in valid_paths if os.path.isdir(p)]
        files = [p for p in valid_paths if os.path.isfile(p)]

        overlay = ctk.CTkFrame(
            app_window,
            fg_color=c('bg_elevated'),
            corner_radius=18,
            border_width=2,
            border_color=c('accent'),
            width=460
        )
        cls._active = overlay

        inner = ctk.CTkFrame(overlay, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=22, pady=20)

        hdr = ctk.CTkFrame(inner, fg_color="transparent")
        hdr.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(
            hdr, text="🎯  Akıllı Bırakma Alanı", font=f(17, "bold"), text_color=c('text_primary')
        ).pack(side="left")

        ctk.CTkButton(
            hdr, text="✕", width=28, height=28, corner_radius=8, font=f(12, "bold"),
            fg_color=c('bg_card'), hover_color=c('bg_card_hover'), text_color=c('text_secondary'),
            command=cls.close
        ).pack(side="right")

        summary_parts = []
        if files:
            summary_parts.append(f"{len(files)} dosya")
        if dirs:
            summary_parts.append(f"{len(dirs)} klasör")
        first_name = os.path.basename(valid_paths[0])
        desc = f"{', '.join(summary_parts)} bırakıldı  •  {first_name}"
        if len(valid_paths) > 1:
            desc += f" (+{len(valid_paths) - 1})"

        ctk.CTkLabel(
            inner, text=desc, font=f(12), text_color=c('text_secondary'), anchor="w"
        ).pack(fill="x", pady=(0, 14))

        def _do_organize():
            cls.close()
            if callable(on_organize):
                on_organize(valid_paths)

        def _do_deep_tidy():
            cls.close()
            target_dir = dirs[0] if dirs else os.path.dirname(valid_paths[0])
            if hasattr(app_window, 'open_deep_tidy'):
                app_window.open_deep_tidy(target_dir)

        def _do_favorite():
            cls.close()
            for p in valid_paths:
                TagsFavoritesManager.set_favorite(p, True)
            FluidAnimator.show_toast(
                app_window,
                "Favorilere Eklendi ⭐",
                f"{len(valid_paths)} öğe sık kullanılanlara kaydedildi.",
                theme_mode=theme_mode, level='success'
            )

        actions = [
            ("✨  AI ile Akıllı Dağıt", "Dosyaları otomatik sınıflandırıp Folders içine yerleştirir", c('accent'), c('accent_hover'), "#FFFFFF", _do_organize),
            ("🧹  Derli Toplu Yap (Önizleme)", "Klasörü bozmadan kuru önizleme planı hazırlar (Tek tık geri alma)", c('bg_card'), c('bg_card_hover'), c('text_primary'), _do_deep_tidy),
            ("⭐  Sık Kullanılanlara Ekle", "Bırakılan dosya/klasörleri Favoriler listenize kaydeder", c('bg_card'), c('bg_card_hover'), c('text_primary'), _do_favorite),
        ]

        for title, sub, bg_c, hov_c, txt_c, cmd in actions:
            btn_card = ctk.CTkButton(
                inner,
                text=f"{title}\n{sub}",
                anchor="w",
                height=54,
                corner_radius=12,
                font=f(12, "bold"),
                fg_color=bg_c,
                hover_color=hov_c,
                text_color=txt_c,
                border_width=1,
                border_color=c('accent') if bg_c == c('accent') else c('border'),
                command=cmd
            )
            btn_card.pack(fill="x", pady=4)

        ctk.CTkButton(
            inner, text="Vazgeç", height=32, corner_radius=8, font=f(11),
            fg_color="transparent", hover_color=c('bg_card_hover'), text_color=c('text_muted'),
            command=cls.close
        ).pack(fill="x", pady=(8, 0))

        overlay.place(relx=0.5, rely=0.5, anchor="center")
        overlay.lift()
        FluidAnimator.fade_in_surface(overlay, c('bg_card'), c('bg_elevated'), duration_ms=160)
