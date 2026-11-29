"""
Modern Solid-Surface File & Category Explorer (Folders Gezgini) (V2.1)
Features:
- Switchable Bento Grid (2-column) and Detailed List views with locked card geometry
- In-app Folder & File Browser ("🔎 İçeriği Gör") so users can inspect, open, rename,
  move, copy, or delete individual files inside any category with full right-click context menus
- Glowing Orbs per category + animated storage utilization progress bars
- Windows 11 Pinned Folders Quick-Jump Ribbon
"""

import os
import threading
from datetime import datetime
import customtkinter as ctk
from theme import FluentTheme
from glass_engine import GlassArtEngine
from storage_analyzer import StorageAnalyzer
from animation import FluidAnimator, UIBridge
from notification_center import FluentContextMenu
from file_ops import format_size


class MyFilesView(ctk.CTkFrame):
    def __init__(self, master, app_controller):
        super().__init__(master, fg_color="transparent")
        self.app = app_controller
        self.theme_mode = self.app.theme_mode
        self.view_layout = "grid"  # 'grid' veya 'list'
        self.active_folder_path = None  # None ise ana kategoriler, doluysa klasör içi dosya listesi
        self.stat_labels = {}
        self._is_loading = False
        self._applied_storage_id = None

        self._build_ui()

    def update_theme(self, theme_mode):
        self.theme_mode = theme_mode
        self._applied_storage_id = None
        for widget in self.winfo_children():
            widget.destroy()
        self._build_ui()

    def on_page_show(self):
        if self.active_folder_path:
            return
        target_base = self.app.cfg.get('target', '')
        cached = StorageAnalyzer._cache.get(target_base)
        if cached is not None and id(cached) != self._applied_storage_id:
            self._applied_storage_id = id(cached)
            self._apply_cached_stats(cached.get('category_map', {}))

    def refresh(self):
        if self.active_folder_path:
            self._render_folder_contents(self.active_folder_path)
        else:
            self._refresh_data()

    def _toggle_layout(self, val):
        new_mode = "list" if "Liste" in val else "grid"
        if new_mode != self.view_layout:
            self.view_layout = new_mode
            self.active_folder_path = None
            self._applied_storage_id = None
            for w in self.winfo_children():
                w.destroy()
            self._build_ui()

    def _build_ui(self):
        c = lambda token: FluentTheme.c(token, self.theme_mode)
        f = FluentTheme.font
        self.stat_labels.clear()

        # 1. Üst Başlık Kartı
        header_card = ctk.CTkFrame(
            self,
            fg_color=c('bg_card'),
            corner_radius=14,
            border_width=1,
            border_color=c('border')
        )
        header_card.pack(fill="x", padx=12, pady=(6, 10))
        FluidAnimator.bind_card_hover(header_card, self.theme_mode)

        header = ctk.CTkFrame(header_card, fg_color="transparent")
        header.pack(fill="x", padx=18, pady=14)

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.pack(side="left")

        ctk.CTkLabel(
            title_box,
            text="Folders Gezgini (My Files)",
            font=f(22, "bold", "Segoe UI Variable Display"),
            text_color=c('text_primary')
        ).pack(anchor="w")

        target_base = self.app.cfg.get('target', '')
        cached_info = StorageAnalyzer._cache.get(target_base)
        sub_txt = f"📍 {target_base}"
        if cached_info:
            sub_txt += f"   •   {cached_info.get('total_files', 0):,} Dosya   •   {cached_info.get('total_size_human', '0 B')}".replace(',', '.')

        self.lbl_subtitle = ctk.CTkLabel(
            title_box,
            text=sub_txt,
            font=f(11),
            text_color=c('accent_light')
        )
        self.lbl_subtitle.pack(anchor="w", pady=(2, 0))

        btn_box = ctk.CTkFrame(header, fg_color="transparent")
        btn_box.pack(side="right")

        self.layout_seg = ctk.CTkSegmentedButton(
            btn_box,
            values=["⊞ Bento Grid", "☰ Liste"],
            font=f(11, "bold"),
            height=32,
            selected_color=c('accent'),
            selected_hover_color=c('accent_hover'),
            unselected_color=c('bg_card_secondary'),
            unselected_hover_color=c('bg_card_hover'),
            command=self._toggle_layout
        )
        self.layout_seg.pack(side="left", padx=6)
        self.layout_seg.set("☰ Liste" if self.view_layout == "list" else "⊞ Bento Grid")

        ctk.CTkButton(
            btn_box,
            text="🔄 Yenile",
            font=f(12, "bold"),
            fg_color=c('bg_card_secondary'),
            hover_color=c('bg_card_hover'),
            text_color=c('text_primary'),
            border_width=1,
            border_color=c('border'),
            height=32,
            width=85,
            corner_radius=8,
            command=self.refresh
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            btn_box,
            text="📂 Gezginde Aç",
            font=f(12, "bold"),
            fg_color=c('accent'),
            hover_color=c('accent_hover'),
            text_color="#FFFFFF",
            height=32,
            width=120,
            corner_radius=8,
            command=self.app.open_target_folder
        ).pack(side="left", padx=4)

        # 2. Sabitlenen Klasörler Şeridi
        qa_card = ctk.CTkFrame(
            self,
            fg_color=c('bg_card'),
            corner_radius=12,
            border_width=1,
            border_color=c('border')
        )
        qa_card.pack(fill="x", padx=12, pady=(0, 10))
        FluidAnimator.bind_card_hover(qa_card, self.theme_mode)

        qa_inner = ctk.CTkFrame(qa_card, fg_color="transparent")
        qa_inner.pack(fill="x", padx=16, pady=10)

        ctk.CTkLabel(
            qa_inner,
            text="📌 Sabitlenen Klasörler:",
            font=f(11, "bold"),
            text_color=c('text_secondary')
        ).pack(side="left", padx=(0, 10))

        pinned_routes = [
            ("🖥️ Masaüstü", 'qf_desktop'),
            ("📥 İndirilenler", 'qf_downloads'),
            ("📑 Belgeler", 'qf_documents'),
            ("🖼️ Resimler", 'qf_pictures'),
            ("🎵 Müzikler", 'qf_music'),
            ("🎬 Videolar", 'qf_videos'),
        ]
        for label_text, route_id in pinned_routes:
            ctk.CTkButton(
                qa_inner,
                text=f"{label_text} 📌",
                font=f(11, "bold"),
                fg_color=c('quick_access_bg'),
                hover_color=c('quick_access_hover'),
                text_color=c('text_primary'),
                border_width=1,
                border_color=c('border_subtle'),
                height=28,
                corner_radius=7,
                command=lambda rid=route_id: self.app.navigate_to(rid)
            ).pack(side="left", padx=3)

        # 3. İçerik Tuvali
        self.scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=c('bg_mica'),
            scrollbar_button_color=c('border'),
            scrollbar_button_hover_color=c('accent')
        )
        self.scroll.pack(fill="both", expand=True, padx=12, pady=(0, 6))
        try:
            self.scroll._parent_canvas.configure(yscrollincrement=12)
        except Exception:
            pass

        if self.active_folder_path and os.path.exists(self.active_folder_path):
            self._render_folder_contents(self.active_folder_path)
        else:
            self.active_folder_path = None
            self._render_categories()

    def _render_categories(self):
        c = lambda token: FluentTheme.c(token, self.theme_mode)
        f = FluentTheme.font
        target_base = self.app.cfg.get('target', '')

        FluidAnimator.cancel_chunk_render(self.scroll)
        for w in self.scroll.winfo_children():
            w.destroy()

        if not os.path.exists(target_base):
            ctk.CTkLabel(
                self.scroll,
                text="Hedef Folders klasörü bulunamadı.",
                font=f(14),
                text_color=c('danger')
            ).pack(pady=40)
            return

        category_meta = {
            '01_elektronik': ('⚡', '#38BDF8'),
            '02_oyunlar': ('🎮', '#8B5CF6'),
            '03_yazılım': ('💻', '#10B981'),
            '04_medya': ('🎨', '#F43F5E'),
            '05_belgeler': ('📑', '#0EA5E9'),
            '06_programlar': ('📦', '#F59E0B'),
            '07_kısayollar': ('🔗', '#94A3B8'),
            '08_3d': ('🧊', '#A855F7'),
            '09_yazı': ('🔤', '#EC4899'),
            '10_arşivler': ('🗄️', '#EAB308'),
            '11_teknik': ('📐', '#06B6D4')
        }

        dir_entries = []
        try:
            with os.scandir(target_base) as it:
                for entry in it:
                    if entry.is_dir() and not entry.name.startswith('.'):
                        dir_entries.append((entry.name, entry.path))
            dir_entries.sort(key=lambda x: x[0])
        except Exception:
            dir_entries = []

        is_cached = target_base in StorageAnalyzer._cache
        if is_cached:
            self._applied_storage_id = id(StorageAnalyzer._cache[target_base])
        category_map = StorageAnalyzer._cache[target_base].get('category_map', {}) if is_cached else {}

        if not dir_entries:
            ctk.CTkLabel(
                self.scroll,
                text="✨ Henüz Folders klasöründe bir kategori bulunmuyor.",
                font=f(13),
                text_color=c('text_muted')
            ).pack(pady=40)
        elif self.view_layout == "grid":
            grid_holder = ctk.CTkFrame(self.scroll, fg_color="transparent")
            grid_holder.pack(fill="both", expand=True)
            grid_holder.grid_columnconfigure(0, weight=1, uniform="cat_col")
            grid_holder.grid_columnconfigure(1, weight=1, uniform="cat_col")

            def _render_grid_card(item_pair, idx):
                entry, entry_path = item_pair
                stats = category_map.get(entry, None)
                card = self._create_category_card(grid_holder, entry, entry_path, stats, category_meta, c, f)
                card.grid(row=idx // 2, column=idx % 2, sticky="nsew", padx=5, pady=5)

            FluidAnimator.render_chunked(
                grid_holder,
                dir_entries,
                _render_grid_card,
                initial_batch=4,
                chunk_size=4,
                interval_ms=8
            )
        else:
            def _render_list_card(item_pair, _idx):
                entry, entry_path = item_pair
                stats = category_map.get(entry, None)
                card = self._create_category_card(self.scroll, entry, entry_path, stats, category_meta, c, f)
                card.pack(fill="x", pady=5, padx=4)

            FluidAnimator.render_chunked(
                self.scroll,
                dir_entries,
                _render_list_card,
                initial_batch=5,
                chunk_size=5,
                interval_ms=8
            )

        if not is_cached and not self._is_loading:
            self._is_loading = True
            threading.Thread(target=self._async_load_stats, args=(target_base,), daemon=True).start()

    def _browse_folder(self, folder_path: str):
        if not folder_path or not os.path.exists(folder_path):
            return
        self.active_folder_path = os.path.normpath(folder_path)
        self._render_folder_contents(self.active_folder_path)

    def _back_to_categories(self):
        target_base = os.path.normpath(self.app.cfg.get('target', ''))
        if self.active_folder_path:
            parent = os.path.normpath(os.path.dirname(self.active_folder_path))
            if parent != target_base and parent.startswith(target_base) and os.path.exists(parent):
                self.active_folder_path = parent
                self._render_folder_contents(parent)
                return
        self.active_folder_path = None
        self._render_categories()

    def _render_folder_contents(self, folder_path: str):
        try:
            if not self.scroll.winfo_exists():
                return
        except Exception:
            return

        c = lambda token: FluentTheme.c(token, self.theme_mode)
        f = FluentTheme.font

        FluidAnimator.cancel_chunk_render(self.scroll)
        for w in self.scroll.winfo_children():
            w.destroy()

        nav_bar = ctk.CTkFrame(self.scroll, fg_color=c('bg_card'), corner_radius=10, border_width=1, border_color=c('border'), height=46)
        nav_bar.pack(fill="x", pady=(2, 8))
        nav_bar.pack_propagate(False)

        ctk.CTkButton(
            nav_bar,
            text="⬅ Geri Dön",
            font=f(11, "bold"),
            fg_color=c('bg_card_secondary'),
            hover_color=c('bg_card_hover'),
            text_color=c('accent_light'),
            width=100,
            height=30,
            corner_radius=7,
            command=self._back_to_categories
        ).pack(side="left", padx=10, pady=8)

        ctk.CTkLabel(
            nav_bar,
            text=f"📂  {os.path.basename(folder_path)}   ({folder_path})",
            font=f(12, "bold"),
            text_color=c('text_primary'),
            anchor="w"
        ).pack(side="left", padx=6, fill="x", expand=True)

        ctk.CTkButton(
            nav_bar,
            text="🧹 Derli Toplu Yap",
            font=f(11, "bold"),
            fg_color=c('success'),
            hover_color="#059669",
            text_color="#FFFFFF",
            width=128,
            height=30,
            corner_radius=7,
            command=lambda p=folder_path: self.app.open_deep_tidy(p) if hasattr(self.app, 'open_deep_tidy') else None
        ).pack(side="right", padx=(4, 10), pady=8)

        ctk.CTkButton(
            nav_bar,
            text="📂 Gezginde Aç",
            font=f(11, "bold"),
            fg_color=c('accent'),
            hover_color=c('accent_hover'),
            text_color="#FFFFFF",
            width=110,
            height=30,
            corner_radius=7,
            command=lambda p=folder_path: os.startfile(p) if os.path.exists(p) else None
        ).pack(side="right", padx=(6, 0), pady=8)

        entries = []
        try:
            with os.scandir(folder_path) as it:
                for e in it:
                    if e.name.startswith('.'):
                        continue
                    try:
                        st = e.stat()
                        is_dir = e.is_dir()
                        entries.append((e.name, e.path, is_dir, st.st_size, st.st_mtime))
                    except Exception:
                        pass
            entries.sort(key=lambda x: (0 if x[2] else 1, x[0].lower()))
        except Exception as ex:
            ctk.CTkLabel(self.scroll, text=f"Klasör okunamadı: {ex}", font=f(12), text_color=c('danger')).pack(pady=30)
            return

        if not entries:
            ctk.CTkLabel(
                self.scroll,
                text="Bu klasörde henüz dosya veya alt klasör bulunmuyor.",
                font=f(13),
                text_color=c('text_muted')
            ).pack(pady=40)
            return

        def _render_entry(item_tuple, _idx):
            name, path, is_dir, sz, mtime = item_tuple
            row = ctk.CTkFrame(
                self.scroll,
                fg_color=c('bg_card'),
                corner_radius=10,
                border_width=1,
                border_color=c('border'),
                height=46
            )
            row.pack(fill="x", pady=2)
            row.pack_propagate(False)
            FluidAnimator.bind_card_hover(row, self.theme_mode)

            if is_dir:
                badge_txt, icon_ch, b_fg, b_bg = ("DIR", "📁", c('accent_light'), c('accent_subtle'))
                detail_txt = f"Alt Klasör  •  {datetime.fromtimestamp(mtime).strftime('%d.%m.%Y %H:%M')}"
            else:
                badge_txt, icon_ch, b_fg, b_bg = FluentTheme.file_badge_style(name, self.theme_mode)
                detail_txt = f"{format_size(sz)}  •  {datetime.fromtimestamp(mtime).strftime('%d.%m.%Y %H:%M')}"

            ctk.CTkLabel(
                row,
                text=f"{icon_ch} {badge_txt}",
                font=f(10, "bold"),
                text_color=b_fg,
                fg_color=b_bg,
                corner_radius=6,
                width=54,
                padx=6,
                pady=3
            ).pack(side="left", padx=(12, 10), pady=7)

            ctk.CTkLabel(
                row,
                text=name if len(name) <= 44 else name[:41] + "...",
                font=f(12, "bold"),
                text_color=c('text_primary'),
                anchor="w"
            ).pack(side="left", padx=(0, 12), pady=7)

            ctk.CTkLabel(
                row,
                text=detail_txt,
                font=f(10),
                text_color=c('text_muted'),
                anchor="w"
            ).pack(side="left", pady=7)

            if is_dir:
                ctk.CTkButton(
                    row,
                    text="🔎 İçeriği Gör",
                    font=f(11, "bold"),
                    fg_color=c('accent'),
                    hover_color=c('accent_hover'),
                    text_color="#FFFFFF",
                    width=100,
                    height=28,
                    corner_radius=7,
                    command=lambda p=path: self._browse_folder(p)
                ).pack(side="right", padx=12, pady=7)
                extra_acts = [("🔎  İçeriği Uygulamada Gör", lambda p=path: self._browse_folder(p))]
            else:
                ctk.CTkButton(
                    row,
                    text="📂 Aç",
                    font=f(11, "bold"),
                    fg_color=c('bg_card_secondary'),
                    hover_color=c('bg_card_hover'),
                    text_color=c('text_primary'),
                    border_width=1,
                    border_color=c('border'),
                    width=64,
                    height=28,
                    corner_radius=7,
                    command=lambda p=path: os.startfile(p) if os.path.exists(p) else None
                ).pack(side="right", padx=12, pady=7)
                extra_acts = None

            FluentContextMenu.bind_to_widget(
                row,
                path,
                self.app,
                extra_actions=extra_acts,
                on_refresh=self.refresh
            )

        folder_limit = getattr(self, '_folder_limit', 60)
        visible_entries = entries[:folder_limit]
        remaining = len(entries) - len(visible_entries)

        def _on_folder_done():
            if remaining > 0 and self.scroll.winfo_exists():
                def _load_more_folder():
                    self._folder_limit = folder_limit + 60
                    self._render_folder_contents(folder_path)
                ctk.CTkButton(
                    self.scroll,
                    text=f"Daha Fazla Göster (+{remaining} öğe)",
                    font=f(12, "bold"),
                    fg_color=c('bg_card'),
                    hover_color=c('bg_card_hover'),
                    text_color=c('accent_light'),
                    height=34,
                    corner_radius=8,
                    command=_load_more_folder
                ).pack(pady=10)

        FluidAnimator.render_chunked(
            self.scroll,
            visible_entries,
            _render_entry,
            initial_batch=12,
            chunk_size=14,
            interval_ms=8,
            on_complete=_on_folder_done
        )

    def _async_load_stats(self, target_base):
        try:
            data = StorageAnalyzer.analyze_folder(target_base)
            cmap = data.get('category_map', {})
            UIBridge.post(lambda: self._apply_cached_stats(cmap))
        except Exception:
            pass
        finally:
            self._is_loading = False

    def _apply_cached_stats(self, cmap):
        for cat_name, (lbl, pbar) in self.stat_labels.items():
            if cat_name in cmap:
                try:
                    st = cmap[cat_name]
                    if lbl.winfo_exists():
                        lbl.configure(text=f"{st['count']:,} dosya  •  {st['size_human']} (%{st['percentage']})".replace(',', '.'))
                    if pbar and pbar.winfo_exists():
                        ratio = max(0.03, min(1.0, float(st.get('percentage', 0)) / 100.0))
                        FluidAnimator.animate_progress(pbar, ratio, duration_ms=FluidAnimator.TIMING_COMPLEX)
                except Exception:
                    pass

    def _refresh_data(self):
        StorageAnalyzer.invalidate_cache()
        self._applied_storage_id = None
        for w in self.winfo_children():
            w.destroy()
        self._build_ui()

    def _create_category_card(self, parent, cat_name, cat_path, stats, meta_map, c, f):
        sub_dirs = []
        try:
            with os.scandir(cat_path) as it:
                for entry in it:
                    if entry.is_dir() and not entry.name.startswith('.'):
                        sub_dirs.append(entry.name)
        except Exception:
            sub_dirs = []

        if stats:
            info_text = f"{stats['count']:,} dosya  •  {stats['size_human']} (%{stats['percentage']})".replace(',', '.')
            pct_ratio = max(0.03, min(1.0, float(stats.get('percentage', 0)) / 100.0))
        else:
            info_text = f"Hesaplanıyor...  •  {len(sub_dirs)} alt klasör"
            pct_ratio = 0.04

        cat_icon, orb_col = ('📁', c('accent'))
        lower_cat = cat_name.lower()
        for k, (ic, col) in meta_map.items():
            if lower_cat.startswith(k):
                cat_icon, orb_col = ic, col
                break

        card = ctk.CTkFrame(
            parent,
            fg_color=c('bg_card'),
            corner_radius=13,
            border_width=1,
            border_color=c('border'),
            height=124
        )
        card.pack_propagate(False)
        FluidAnimator.bind_card_hover(card, self.theme_mode)

        top_row = ctk.CTkFrame(card, fg_color="transparent")
        top_row.pack(fill="x", padx=16, pady=(12, 4))

        orb_img = GlassArtEngine.get_glass_orb(38, orb_col, self.theme_mode)
        ctk.CTkLabel(
            top_row,
            text=cat_icon,
            image=orb_img,
            compound="center",
            font=f(17),
            width=38,
            height=38
        ).pack(side="left", padx=(0, 10))

        title_col = ctk.CTkFrame(top_row, fg_color="transparent")
        title_col.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            title_col,
            text=cat_name,
            font=f(14, "bold"),
            text_color=c('text_primary'),
            anchor="w"
        ).pack(anchor="w")

        lbl_info = ctk.CTkLabel(
            title_col,
            text=info_text,
            font=f(11),
            text_color=c('accent_light'),
            anchor="w"
        )
        lbl_info.pack(anchor="w")

        ctk.CTkButton(
            top_row,
            text="📂 Gezgin",
            font=f(11, "bold"),
            fg_color=c('bg_card_secondary'),
            hover_color=c('bg_card_hover'),
            text_color=c('text_primary'),
            border_width=1,
            border_color=c('border'),
            width=72,
            height=28,
            corner_radius=7,
            command=lambda p=cat_path: os.startfile(p) if os.path.exists(p) else None
        ).pack(side="right", padx=(4, 0))

        ctk.CTkButton(
            top_row,
            text="🔎 İçeriği Gör",
            font=f(11, "bold"),
            fg_color=c('accent'),
            hover_color=c('accent_hover'),
            text_color="#FFFFFF",
            width=96,
            height=28,
            corner_radius=7,
            command=lambda p=cat_path: self._browse_folder(p)
        ).pack(side="right", padx=(4, 0))

        pbar = ctk.CTkProgressBar(card, height=5, corner_radius=3, fg_color=c('bg_card_secondary'))
        pbar.pack(fill="x", padx=16, pady=(4, 6))
        pbar.set(pct_ratio)
        pbar.configure(progress_color=orb_col)
        self.stat_labels[cat_name] = (lbl_info, pbar)

        if sub_dirs:
            preview_subs = "  •  ".join(f"📁 {s}" for s in sub_dirs[:4])
            if len(sub_dirs) > 4:
                preview_subs += f"  (+{len(sub_dirs) - 4})"
        else:
            preview_subs = "📁 Doğrudan kategori klasörü (Sağ tık ile yönetin)"

        ctk.CTkLabel(
            card,
            text=preview_subs,
            font=f(10),
            text_color=c('text_secondary'),
            anchor="w"
        ).pack(fill="x", padx=16, pady=(0, 8))

        FluentContextMenu.bind_to_widget(
            card,
            cat_path,
            self.app,
            extra_actions=[("🔎  İçeriği Uygulamada Gör", lambda p=cat_path: self._browse_folder(p))],
            on_refresh=self.refresh
        )
        return card
