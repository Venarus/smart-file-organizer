"""
Smart File Organizer v2.2 — Favorites & Color Tags View (views/favorites_view.py)
Manage starred files/folders, filter by color tags, create custom tags,
preview with Quick Look, and right-click for full FluentContextMenu.
"""

import os
import customtkinter as ctk
from theme import FluentTheme
from icon_engine import IconEngine
from animation import FluidAnimator
from tags_manager import TagsFavoritesManager
from notification_center import FluentContextMenu
from quick_look import QuickLookDrawer


class FavoritesView(ctk.CTkFrame):
    def __init__(self, master, app_controller):
        super().__init__(master, fg_color="transparent")
        self.app = app_controller
        self.theme_mode = self.app.theme_mode
        self._active_filter = "ALL_FAVS"  # "ALL_FAVS", "ALL_TAGGED", or tag name
        self._rendered_rev = -1
        self._build_ui()

    def update_theme(self, theme_mode):
        self.theme_mode = theme_mode
        self._rendered_rev = -1
        for w in self.winfo_children():
            w.destroy()
        self._build_ui()

    def on_page_show(self):
        cur_rev = TagsFavoritesManager.get_revision()
        if cur_rev != self._rendered_rev:
            self._render_list()

    def apply_tag_filter(self, filter_key: str):
        self._active_filter = filter_key
        self._render_filter_pills()
        self._render_list()

    def _build_ui(self):
        c = lambda tok: FluentTheme.c(tok, self.theme_mode)
        f = FluentTheme.font

        # Üst Başlık
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=12, pady=(8, 10))

        left_h = ctk.CTkFrame(hdr, fg_color="transparent")
        left_h.pack(side="left")

        ctk.CTkLabel(
            left_h, text="  Favoriler & Renkli Etiketler",
            image=IconEngine.emoji("⭐", size=24),
            compound="left",
            font=f(20, "bold", "Segoe UI Variable Display"), text_color=c('text_primary')
        ).pack(anchor="w")
        ctk.CTkLabel(
            left_h, text="Herhangi bir dosyaya sağ tıklayıp ⭐ Favori veya 🏷️ Etiket ekleyebilirsiniz  •  Aramada '#etiket' yazarak anında filtreleyin",
            font=f(11), text_color=c('text_muted')
        ).pack(anchor="w")

        # Yeni Özel Etiket Ekleme Satırı
        add_box = ctk.CTkFrame(hdr, fg_color="transparent")
        add_box.pack(side="right")

        self.ent_new_tag = ctk.CTkEntry(
            add_box, placeholder_text="Yeni etiket adı...", width=150, height=32,
            corner_radius=8, font=f(11), fg_color=c('bg_input'),
            border_color=c('border'), text_color=c('text_primary')
        )
        self.ent_new_tag.pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            add_box, text="+ Etiket Ekle", width=98, height=32, corner_radius=8,
            font=f(11, "bold"), fg_color=c('accent'), hover_color=c('accent_hover'),
            text_color="#FFFFFF", command=self._create_custom_tag
        ).pack(side="left")

        # Filtre Hapları Çubuğu
        self.pills_bar = ctk.CTkFrame(self, fg_color="transparent")
        self.pills_bar.pack(fill="x", padx=12, pady=(0, 10))
        self._render_filter_pills()

        # Liste Alanı
        self.scroll = ctk.CTkScrollableFrame(
            self, fg_color=c('bg_mica'),
            scrollbar_button_color=c('border'), scrollbar_button_hover_color=c('accent')
        )
        self.scroll.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self._render_list()

    def _create_custom_tag(self):
        name = self.ent_new_tag.get().strip()
        if not name:
            return
        palette = ["#6366F1", "#0EA5E9", "#10B981", "#F59E0B", "#EC4899", "#8B5CF6"]
        col = palette[len(TagsFavoritesManager.get_all_tag_defs()) % len(palette)]
        if TagsFavoritesManager.create_tag_def(name, col):
            self.ent_new_tag.delete(0, "end")
            self._render_filter_pills()
            FluidAnimator.show_toast(
                self.app, "Etiket Oluşturuldu 🏷️", f"'{name}' etiketi kullanıma hazır.",
                theme_mode=self.theme_mode, level='success'
            )

    def _render_filter_pills(self):
        c = lambda tok: FluentTheme.c(tok, self.theme_mode)
        f = FluentTheme.font
        for w in self.pills_bar.winfo_children():
            w.destroy()

        pills = [
            ("ALL_FAVS", "⭐ Favorilerim", c('warning')),
            ("ALL_TAGGED", "🏷️ Tüm Etiketliler", c('accent')),
        ]
        for tn, th in TagsFavoritesManager.get_all_tag_defs().items():
            pills.append((tn, f"● {tn}", th))

        for key, lbl, col in pills:
            is_act = (self._active_filter == key)
            ctk.CTkButton(
                self.pills_bar,
                text=lbl,
                height=30,
                corner_radius=15,
                font=f(11, "bold" if is_act else "normal"),
                fg_color=col if is_act else c('bg_card'),
                hover_color=col if is_act else c('bg_card_hover'),
                text_color="#FFFFFF" if is_act else c('text_secondary'),
                border_width=1,
                border_color=col if is_act else c('border'),
                command=lambda k=key: self.apply_tag_filter(k)
            ).pack(side="left", padx=(0, 6), pady=2)

    def _render_list(self):
        c = lambda tok: FluentTheme.c(tok, self.theme_mode)
        f = FluentTheme.font
        self._rendered_rev = TagsFavoritesManager.get_revision()

        for w in self.scroll.winfo_children():
            w.destroy()

        if self._active_filter == "ALL_FAVS":
            items = TagsFavoritesManager.get_favorites(existing_only=True)
        elif self._active_filter == "ALL_TAGGED":
            items = TagsFavoritesManager.get_items_by_tag(None, existing_only=True)
        else:
            items = TagsFavoritesManager.get_items_by_tag(self._active_filter, existing_only=True)

        if not items:
            empty = ctk.CTkFrame(
                self.scroll, fg_color=c('bg_card'), corner_radius=14,
                border_width=1, border_color=c('border')
            )
            empty.pack(fill="x", padx=8, pady=24)
            ctk.CTkLabel(
                empty,
                text="⭐  Henüz bu görünümde öğe yok\n\nDosyalarım, Medya veya Son Dosyalar ekranında herhangi bir dosyaya\nsağ tıklayarak ⭐ Favorilere Ekle veya 🏷️ Etiket Ekle seçebilirsiniz.",
                font=f(12), text_color=c('text_muted'), justify="center"
            ).pack(pady=36)
            return

        tag_defs = TagsFavoritesManager.get_all_tag_defs()

        for it in items:
            p = it["path"]
            fname = it["name"]
            badge_txt, _, badge_fg, badge_bg = FluentTheme.file_badge_style(fname, self.theme_mode)
            if it.get("is_dir"):
                badge_txt, badge_fg, badge_bg = "DIR", c('warning'), c('warning_bg')

            row = ctk.CTkFrame(
                self.scroll, fg_color=c('bg_card'), corner_radius=12,
                border_width=1, border_color=c('border'), height=56
            )
            row.pack(fill="x", padx=6, pady=4)
            row.pack_propagate(False)
            FluidAnimator.bind_card_hover(row, self.theme_mode)

            ctk.CTkLabel(
                row, text=badge_txt, font=f(9, "bold"),
                text_color=badge_fg, fg_color=badge_bg,
                corner_radius=8, width=42, height=34
            ).pack(side="left", padx=(12, 10), pady=10)

            mid = ctk.CTkFrame(row, fg_color="transparent")
            mid.pack(side="left", fill="both", expand=True, pady=7)

            ctk.CTkLabel(mid, text=fname, font=f(12, "bold"), text_color=c('text_primary'), anchor="w").pack(anchor="w")
            ctk.CTkLabel(mid, text=os.path.dirname(p), font=f(10), text_color=c('text_muted'), anchor="w").pack(anchor="w")

            # Etiket rozetleri
            for t_name in it.get("tags", [])[:3]:
                th = tag_defs.get(t_name, c('accent'))
                ctk.CTkLabel(
                    row, text=t_name, font=f(9, "bold"), text_color="#FFFFFF",
                    fg_color=th, corner_radius=8, padx=7, pady=2
                ).pack(side="left", padx=3)

            # Sağ aksiyonlar: Önizle + Yıldız
            ctk.CTkButton(
                row, text="", image=IconEngine.vector('eye', size=15, color=c('text_primary')),
                width=34, height=30, corner_radius=8,
                fg_color=c('bg_card_secondary'), hover_color=c('bg_card_hover'),
                command=lambda fp=p: QuickLookDrawer.toggle(self.app, fp, on_refresh=self._render_list)
            ).pack(side="right", padx=(4, 10))

            is_fav = TagsFavoritesManager.is_favorite(p)
            ctk.CTkButton(
                row, text="",
                image=IconEngine.emoji("⭐", size=16) if is_fav else IconEngine.vector('star', size=15, color=c('text_muted')),
                width=34, height=30, corner_radius=8,
                fg_color=c('warning_bg') if is_fav else c('bg_card_secondary'),
                hover_color=c('bg_card_hover'),
                command=lambda fp=p: (TagsFavoritesManager.toggle_favorite(fp), self._render_list())
            ).pack(side="right", padx=2)

            FluentContextMenu.bind_to_widget(row, p, self.app, on_refresh=self._render_list)
