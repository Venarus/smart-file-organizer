"""
Smart File Organizer v2.2 — Quick Look Preview Drawer (quick_look.py)
Press Space on any selected file (or click '👁️ Hızlı Önizleme' in context menu)
to smoothly slide open a right-side Fluent preview panel with:
- High-DPI image/video thumbnail preview
- Clean text/code snippet preview for source/config/doc text files
- File metadata (size, modified date, path, AI category)
- 1-click Star (⭐) and Color Tag (🏷️) toggles
- Quick actions: Open, Show in Explorer, Copy, Move to Recycle Bin
"""

import os
import threading
from datetime import datetime
import customtkinter as ctk
from PIL import Image
from theme import FluentTheme
from icon_engine import IconEngine
from animation import FluidAnimator, Easing, UIBridge
from storage_analyzer import StorageAnalyzer
from thumbnail_engine import ThumbnailEngine
from tags_manager import TagsFavoritesManager
from file_ops import FileOperationManager

TEXT_PREVIEW_EXTS = {
    '.txt', '.md', '.py', '.js', '.ts', '.tsx', '.jsx', '.json', '.yaml', '.yml',
    '.xml', '.html', '.css', '.scss', '.sql', '.csv', '.log', '.ini', '.cfg',
    '.toml', '.bat', '.ps1', '.sh', '.c', '.cpp', '.h', '.java', '.cs', '.go', '.rs'
}
IMAGE_PREVIEW_EXTS = {'.png', '.jpg', '.jpeg', '.webp', '.bmp', '.gif', '.ico'}


class QuickLookDrawer:
    _active_drawer = None
    _current_path = None

    @classmethod
    def is_open(cls) -> bool:
        try:
            return cls._active_drawer is not None and cls._active_drawer.winfo_exists()
        except Exception:
            return False

    @classmethod
    def close(cls):
        cls._current_path = None
        if cls._active_drawer is not None:
            try:
                if cls._active_drawer.winfo_exists():
                    cls._active_drawer.destroy()
            except Exception:
                pass
            cls._active_drawer = None

    @classmethod
    def toggle(cls, app_window, file_path: str, on_refresh=None):
        if cls.is_open() and cls._current_path and os.path.normcase(cls._current_path) == os.path.normcase(file_path):
            cls.close()
            return
        cls.open(app_window, file_path, on_refresh=on_refresh)

    @classmethod
    def open(cls, app_window, file_path: str, on_refresh=None):
        cls.close()
        if not app_window or not file_path or not os.path.exists(file_path):
            return

        cls._current_path = file_path
        theme_mode = getattr(app_window, 'theme_mode', 'obsidian')
        c = lambda tok: FluentTheme.c(tok, theme_mode)
        f = FluentTheme.font

        drawer = ctk.CTkFrame(
            app_window,
            fg_color=c('bg_elevated'),
            corner_radius=16,
            border_width=1,
            border_color=c('accent'),
            width=370
        )
        cls._active_drawer = drawer

        # Başlık Satırı
        hdr = ctk.CTkFrame(drawer, fg_color="transparent")
        hdr.pack(fill="x", padx=16, pady=(14, 8))

        ctk.CTkLabel(
            hdr, text="  Hızlı Önizleme",
            image=IconEngine.vector('eye', size=16, color=c('accent_light')),
            compound="left",
            font=f(14, "bold"), text_color=c('text_primary')
        ).pack(side="left")

        ctk.CTkButton(
            hdr, text="✕", width=28, height=28, corner_radius=8, font=f(12, "bold"),
            fg_color=c('bg_card'), hover_color=c('bg_card_hover'), text_color=c('text_secondary'),
            command=cls.close
        ).pack(side="right")

        ctk.CTkFrame(drawer, fg_color=c('border'), height=1).pack(fill="x", padx=14)

        body = ctk.CTkScrollableFrame(
            drawer, fg_color="transparent",
            scrollbar_button_color=c('border'), scrollbar_button_hover_color=c('accent')
        )
        body.pack(fill="both", expand=True, padx=10, pady=8)

        fname = os.path.basename(file_path)
        is_dir = os.path.isdir(file_path)
        _, ext = os.path.splitext(fname.lower())
        badge_txt, _, badge_fg, badge_bg = FluentTheme.file_badge_style(fname, theme_mode)

        # Önizleme Alanı
        prev_card = ctk.CTkFrame(
            body, fg_color=c('bg_card'), corner_radius=12,
            border_width=1, border_color=c('border_subtle')
        )
        prev_card.pack(fill="x", padx=4, pady=(2, 10))

        preview_holder = ctk.CTkFrame(prev_card, fg_color="transparent")
        preview_holder.pack(fill="x", padx=12, pady=12)

        if is_dir:
            try:
                item_cnt = len(os.listdir(file_path))
            except Exception:
                item_cnt = 0
            ctk.CTkLabel(
                preview_holder, text=f"📁\nKlasör • {item_cnt} öğe",
                font=f(16, "bold"), text_color=c('accent_light'), justify="center"
            ).pack(pady=18)
        elif ext in IMAGE_PREVIEW_EXTS:
            lbl_img = ctk.CTkLabel(preview_holder, text="Görsel yükleniyor...", font=f(11), text_color=c('text_muted'))
            lbl_img.pack(pady=6)

            def _load_img():
                try:
                    with Image.open(file_path) as im:
                        im = im.convert("RGBA")
                        im.thumbnail((310, 210), Image.Resampling.LANCZOS)
                        res_im = im.copy()

                    def _apply():
                        try:
                            if lbl_img.winfo_exists():
                                ctk_im = ctk.CTkImage(light_image=res_im, dark_image=res_im, size=res_im.size)
                                lbl_img.configure(image=ctk_im, text="")
                                lbl_img._ql_ref = ctk_im
                        except Exception:
                            pass

                    UIBridge.post(_apply)
                except Exception:
                    pass

            threading.Thread(target=_load_img, daemon=True).start()
        elif ext in TEXT_PREVIEW_EXTS:
            snippet = ""
            try:
                with open(file_path, "r", encoding="utf-8", errors="replace") as fp:
                    lines = []
                    for _ in range(28):
                        line = fp.readline()
                        if not line:
                            break
                        lines.append(line.rstrip("\r\n")[:96])
                    snippet = "\n".join(lines) or "(Boş dosya)"
            except Exception as e:
                snippet = f"(Okunamadı: {e})"

            txt_box = ctk.CTkTextbox(
                preview_holder, height=170, corner_radius=8,
                fg_color=c('bg_input'), text_color=c('text_secondary'),
                font=FluentTheme.font(10, "normal", "Consolas"),
                border_width=1, border_color=c('border_subtle')
            )
            txt_box.pack(fill="x")
            txt_box.insert("1.0", snippet)
            txt_box.configure(state="disabled")
        else:
            lbl_thumb = ctk.CTkLabel(
                preview_holder, text=f"{badge_txt}\n{fname[:26]}",
                font=f(14, "bold"), text_color=badge_fg, fg_color=badge_bg,
                corner_radius=10, height=110
            )
            lbl_thumb.pack(fill="x", pady=4)

            def _load_shell():
                try:
                    pil = ThumbnailEngine.extract_pil_thumbnail(file_path, 220, 130, theme_mode=theme_mode)
                    if pil:
                        def _apply():
                            try:
                                if lbl_thumb.winfo_exists():
                                    ci = ctk.CTkImage(light_image=pil, dark_image=pil, size=pil.size)
                                    lbl_thumb.configure(image=ci, text="", fg_color="transparent")
                                    lbl_thumb._ql_ref = ci
                            except Exception:
                                pass
                        UIBridge.post(_apply)
                except Exception:
                    pass

            threading.Thread(target=_load_shell, daemon=True).start()

        # Dosya Adı & Favori Butonu
        name_row = ctk.CTkFrame(body, fg_color="transparent")
        name_row.pack(fill="x", padx=6, pady=(0, 8))

        ctk.CTkLabel(
            name_row, text=fname, font=f(14, "bold"), text_color=c('text_primary'),
            wraplength=255, justify="left", anchor="w"
        ).pack(side="left", fill="x", expand=True)

        is_fav = TagsFavoritesManager.is_favorite(file_path)
        star_on = IconEngine.emoji("⭐", size=18)
        star_off = IconEngine.vector("star", size=16, color=c('text_muted'))
        fav_btn = ctk.CTkButton(
            name_row,
            text="",
            image=star_on if is_fav else star_off,
            width=36, height=32, corner_radius=8,
            fg_color=c('warning_bg') if is_fav else c('bg_card'),
            hover_color=c('bg_card_hover'),
            border_width=1, border_color=c('warning') if is_fav else c('border')
        )

        def _toggle_star():
            now_fav = TagsFavoritesManager.toggle_favorite(file_path)
            fav_btn.configure(
                image=star_on if now_fav else star_off,
                fg_color=c('warning_bg') if now_fav else c('bg_card'),
                border_color=c('warning') if now_fav else c('border')
            )
            FluidAnimator.show_toast(
                app_window,
                "Favoriler Güncellendi",
                f"{fname} {'favorilere eklendi.' if now_fav else 'favorilerden çıkarıldı.'}",
                theme_mode=theme_mode, duration_ms=1800, level='info'
            )
            if callable(on_refresh):
                on_refresh()

        fav_btn.configure(command=_toggle_star)
        fav_btn.pack(side="right", padx=(6, 0))

        # Renkli Etiketler (Tags)
        tag_card = ctk.CTkFrame(body, fg_color=c('bg_card'), corner_radius=12, border_width=1, border_color=c('border_subtle'))
        tag_card.pack(fill="x", padx=4, pady=(0, 10))

        ctk.CTkLabel(
            tag_card, text="🏷️  Renkli Etiketler", font=f(11, "bold"), text_color=c('text_secondary')
        ).pack(anchor="w", padx=12, pady=(10, 6))

        tags_wrap = ctk.CTkFrame(tag_card, fg_color="transparent")
        tags_wrap.pack(fill="x", padx=10, pady=(0, 10))

        tag_defs = TagsFavoritesManager.get_all_tag_defs()
        cur_tags = set(TagsFavoritesManager.get_tags(file_path))

        row_f = None
        for idx, (t_name, t_hex) in enumerate(tag_defs.items()):
            if idx % 3 == 0:
                row_f = ctk.CTkFrame(tags_wrap, fg_color="transparent")
                row_f.pack(fill="x", pady=2)
            active = t_name in cur_tags
            tb = ctk.CTkButton(
                row_f,
                text=f"● {t_name}",
                height=26, corner_radius=13, font=f(10, "bold"),
                fg_color=t_hex if active else c('bg_card_secondary'),
                hover_color=t_hex,
                text_color="#FFFFFF" if active else c('text_secondary'),
                border_width=1, border_color=t_hex if active else c('border_subtle')
            )

            def _make_tag_cmd(btn_ref, tn, th):
                def _do():
                    is_on = TagsFavoritesManager.toggle_tag(file_path, tn)
                    btn_ref.configure(
                        fg_color=th if is_on else c('bg_card_secondary'),
                        text_color="#FFFFFF" if is_on else c('text_secondary'),
                        border_color=th if is_on else c('border_subtle')
                    )
                    if callable(on_refresh):
                        on_refresh()
                return _do

            tb.configure(command=_make_tag_cmd(tb, t_name, t_hex))
            tb.pack(side="left", fill="x", expand=True, padx=2)

        # Dosya Bilgileri (Meta Veri)
        meta_card = ctk.CTkFrame(body, fg_color=c('bg_card'), corner_radius=12, border_width=1, border_color=c('border_subtle'))
        meta_card.pack(fill="x", padx=4, pady=(0, 10))

        try:
            st = os.stat(file_path)
            size_str = "Klasör" if is_dir else StorageAnalyzer.format_bytes(st.st_size)
            mod_str = datetime.fromtimestamp(st.st_mtime).strftime("%d.%m.%Y %H:%M")
        except Exception:
            size_str, mod_str = "-", "-"

        for k_lbl, v_val in [
            ("Tür", "Klasör" if is_dir else (ext.upper() or "Dosya")),
            ("Boyut", size_str),
            ("Değiştirilme", mod_str),
            ("Konum", os.path.dirname(file_path)),
        ]:
            mr = ctk.CTkFrame(meta_card, fg_color="transparent")
            mr.pack(fill="x", padx=12, pady=4)
            ctk.CTkLabel(mr, text=k_lbl, font=f(10, "bold"), text_color=c('text_muted'), width=76, anchor="w").pack(side="left")
            ctk.CTkLabel(mr, text=v_val, font=f(10), text_color=c('text_primary'), anchor="w", wraplength=215, justify="left").pack(side="left", fill="x", expand=True)

        # Alt Hızlı Aksiyonlar
        act_bar = ctk.CTkFrame(drawer, fg_color="transparent")
        act_bar.pack(fill="x", side="bottom", padx=14, pady=(6, 14))

        ctk.CTkButton(
            act_bar, text="📂 Aç", height=34, corner_radius=9, font=f(11, "bold"),
            fg_color=c('accent'), hover_color=c('accent_hover'), text_color="#FFFFFF",
            command=lambda: FileOperationManager.open_item(file_path, app_window)
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))

        ctk.CTkButton(
            act_bar, text="📁 Gezgin", height=34, corner_radius=9, font=f(11, "bold"),
            fg_color=c('bg_card'), hover_color=c('bg_card_hover'), text_color=c('text_primary'),
            border_width=1, border_color=c('border'),
            command=lambda: FileOperationManager.reveal_in_explorer(file_path, app_window)
        ).pack(side="left", fill="x", expand=True, padx=4)

        ctk.CTkButton(
            act_bar, text="♻️", width=40, height=34, corner_radius=9, font=f(13),
            fg_color=c('warning_bg'), hover_color=c('warning'), text_color=c('warning'),
            command=lambda: (cls.close(), FileOperationManager.move_to_recycle_bin([file_path], app_window, on_refresh=on_refresh))
        ).pack(side="right", padx=(4, 0))

        # Sağdan yumuşak kayarak açılma animasyonu (relx 1.05 -> 0.99)
        eff = FluidAnimator.get_duration(190)
        if eff <= 0:
            drawer.place(relx=0.992, rely=0.535, anchor="e", relheight=0.86)
            drawer.lift()
        else:
            steps = 7
            interval = max(14, eff // steps)

            def _slide(i):
                try:
                    if not drawer.winfo_exists():
                        return
                    t = Easing.ease_out(i / float(steps))
                    rx = 1.06 - (0.068 * t)
                    drawer.place(relx=rx, rely=0.535, anchor="e", relheight=0.86)
                    drawer.lift()
                    if i < steps:
                        drawer.after(interval, lambda: _slide(i + 1))
                except Exception:
                    pass

            _slide(1)
