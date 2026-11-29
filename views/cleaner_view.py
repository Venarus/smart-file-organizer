"""
Smart File Organizer v2.2 — One-Click Smart Cleanup Assistant View (views/cleaner_view.py)
Provides a unified, 100% safe cleanup center:
- 🏋️ Büyük Dosyalar (100 MB+)
- ⏳ Eski İndirmeler (30+ gün)
- 📂 Boş Klasörler
- 📑 Kopya Dosyalar (SHA-256)
All deletions strictly go to Windows Recycle Bin via FileOperationManager.move_to_recycle_bin().
"""

import os
import threading
import customtkinter as ctk
from theme import FluentTheme
from icon_engine import IconEngine
from animation import FluidAnimator, UIBridge
from smart_cleaner import SmartCleanerEngine
from storage_analyzer import StorageAnalyzer
from file_ops import FileOperationManager
from notification_center import FluentContextMenu
from quick_look import QuickLookDrawer


class SmartCleanerView(ctk.CTkFrame):
    def __init__(self, master, app_controller):
        super().__init__(master, fg_color="transparent")
        self.app = app_controller
        self.theme_mode = self.app.theme_mode
        self._is_scanning = False
        self._scan_data = None
        self._active_tab = "large_files"
        self._selected = {}  # path -> size_bytes
        self._build_ui()

    def update_theme(self, theme_mode):
        self.theme_mode = theme_mode
        for w in self.winfo_children():
            w.destroy()
        self._build_ui()

    def on_page_show(self):
        if self._scan_data is None and not self._is_scanning:
            self.start_scan()

    def _build_ui(self):
        c = lambda tok: FluentTheme.c(tok, self.theme_mode)
        f = FluentTheme.font

        # Üst Başlık ve Tarama Kontrolü
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=12, pady=(8, 10))

        left_h = ctk.CTkFrame(hdr, fg_color="transparent")
        left_h.pack(side="left")

        ctk.CTkLabel(
            left_h, text="  Tek Tık Akıllı Temizlik Asistanı",
            image=IconEngine.emoji("🧽", size=24),
            compound="left",
            font=f(20, "bold", "Segoe UI Variable Display"), text_color=c('text_primary')
        ).pack(anchor="w")
        ctk.CTkLabel(
            left_h, text="Büyük dosyaları, eski indirmeleri, boş klasörleri ve kopyaları güvenle Geri Dönüşüm Kutusu'na temizleyin",
            font=f(11), text_color=c('text_muted')
        ).pack(anchor="w")

        right_h = ctk.CTkFrame(hdr, fg_color="transparent")
        right_h.pack(side="right")

        self.btn_scan = ctk.CTkButton(
            right_h, text="🔍 Şimdi Tara", width=124, height=36, corner_radius=10,
            font=f(12, "bold"), fg_color=c('accent'), hover_color=c('accent_hover'),
            text_color="#FFFFFF", command=self.start_scan
        )
        self.btn_scan.pack(side="right")

        # 4 Özet Sekme Kartı
        self.cards_grid = ctk.CTkFrame(self, fg_color="transparent")
        self.cards_grid.pack(fill="x", padx=10, pady=(0, 10))
        for i in range(4):
            self.cards_grid.grid_columnconfigure(i, weight=1, uniform="cl_tab")

        self._tab_cards = {}
        self._tab_counts = {}
        tab_defs = [
            ("large_files", "🏋️ Büyük Dosyalar", "100 MB+", "#4F46E5"),
            ("stale_downloads", "⏳ Eski İndirmeler", "30+ gün", "#0EA5E9"),
            ("empty_dirs", "📂 Boş Klasörler", "Güvenli", "#F59E0B"),
            ("duplicates", "📑 Kopya Dosyalar", "SHA-256", "#8B5CF6"),
        ]
        for idx, (tid, title, sub, col) in enumerate(tab_defs):
            card = ctk.CTkFrame(
                self.cards_grid, fg_color=c('bg_card'), corner_radius=12,
                border_width=2 if tid == self._active_tab else 1,
                border_color=col if tid == self._active_tab else c('border'),
                height=74, cursor="hand2"
            )
            card.grid(row=0, column=idx, sticky="nsew", padx=4)
            card.pack_propagate(False)
            self._tab_cards[tid] = (card, col)

            t1 = ctk.CTkLabel(card, text=title, font=f(12, "bold"), text_color=c('text_primary'))
            t1.pack(anchor="w", padx=14, pady=(12, 2))

            row2 = ctk.CTkFrame(card, fg_color="transparent")
            row2.pack(fill="x", padx=14)
            cnt_lbl = ctk.CTkLabel(row2, text="0 öğe", font=f(14, "bold"), text_color=col)
            cnt_lbl.pack(side="left")
            sub_lbl = ctk.CTkLabel(row2, text=sub, font=f(10), text_color=c('text_muted'))
            sub_lbl.pack(side="right")
            self._tab_counts[tid] = cnt_lbl

            for w in (card, t1, row2, cnt_lbl, sub_lbl):
                w.bind("<Button-1>", lambda _e, t=tid: self._switch_tab(t))

        # Aksiyon ve Seçim Çubuğu
        bar = ctk.CTkFrame(
            self, fg_color=c('bg_card'), corner_radius=12,
            border_width=1, border_color=c('border'), height=48
        )
        bar.pack(fill="x", padx=12, pady=(0, 8))
        bar.pack_propagate(False)

        self.lbl_summary = ctk.CTkLabel(
            bar, text="Tarama başlatmak için 'Şimdi Tara' butonuna tıklayın.",
            font=f(11, "bold"), text_color=c('text_secondary')
        )
        self.lbl_summary.pack(side="left", padx=14)

        self.btn_clean = ctk.CTkButton(
            bar, text="♻️ Seçilileri Geri Dönüşüme Gönder (0)", height=32, corner_radius=8,
            font=f(11, "bold"), fg_color=c('warning_bg'), hover_color=c('warning'),
            text_color=c('warning'), state="disabled", command=self._clean_selected
        )
        self.btn_clean.pack(side="right", padx=10)

        ctk.CTkButton(
            bar, text="Tümünü Seç / Bırak", width=130, height=32, corner_radius=8,
            font=f(11), fg_color=c('bg_card_secondary'), hover_color=c('bg_card_hover'),
            text_color=c('text_primary'), command=self._toggle_select_all
        ).pack(side="right", padx=4)

        # Liste Alanı
        self.scroll = ctk.CTkScrollableFrame(
            self, fg_color=c('bg_mica'),
            scrollbar_button_color=c('border'), scrollbar_button_hover_color=c('accent')
        )
        self.scroll.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        if self._scan_data:
            self._apply_scan_results(self._scan_data)
        else:
            self.start_scan()

    def _switch_tab(self, tab_id: str):
        self._active_tab = tab_id
        c = lambda tok: FluentTheme.c(tok, self.theme_mode)
        for tid, (card, col) in self._tab_cards.items():
            try:
                card.configure(
                    border_width=2 if tid == tab_id else 1,
                    border_color=col if tid == tab_id else c('border')
                )
            except Exception:
                pass
        self._render_active_tab()

    def start_scan(self):
        if self._is_scanning:
            return
        self._is_scanning = True
        self._selected.clear()
        self._update_selection_btn()

        try:
            self.btn_scan.configure(text="⏳ Taranıyor...", state="disabled")
            self.lbl_summary.configure(text="Klasörler güvenli şekilde taranıyor...")
        except Exception:
            pass

        for w in self.scroll.winfo_children():
            w.destroy()
        FluidAnimator.create_skeleton(self.scroll, rows=4, row_height=54, theme_mode=self.theme_mode)

        roots = []
        target = self.app.cfg.get('target', '')
        if target and os.path.isdir(target):
            roots.append(target)
        for src in self.app.cfg.get('sources', []):
            if src and os.path.isdir(src):
                roots.append(src)

        def _worker():
            try:
                res = SmartCleanerEngine.scan(roots=roots, large_mb=100, stale_days=30)
            except Exception:
                res = {
                    "large_files": [], "stale_downloads": [], "empty_dirs": [],
                    "duplicates": [], "scanned_files": 0, "total_reclaim_bytes": 0,
                    "total_reclaim_human": "0 B", "elapsed_ms": 0.0
                }
            UIBridge.post(lambda: self._apply_scan_results(res))

        threading.Thread(target=_worker, daemon=True).start()

    def _apply_scan_results(self, data: dict):
        self._is_scanning = False
        self._scan_data = data
        try:
            if not self.winfo_exists():
                return
            self.btn_scan.configure(text="🔍 Yeniden Tara", state="normal")
            for tid in ("large_files", "stale_downloads", "empty_dirs", "duplicates"):
                cnt = len(data.get(tid, []))
                if tid in self._tab_counts:
                    self._tab_counts[tid].configure(text=f"{cnt} öğe")

            self.lbl_summary.configure(
                text=f"✓ {data.get('scanned_files', 0)} dosya tarandı ({data.get('elapsed_ms', 0)} ms)  •  Toplam Potansiyel Kazanç: {data.get('total_reclaim_human', '0 B')}"
            )
            self._render_active_tab()
        except Exception:
            pass

    def _render_active_tab(self):
        c = lambda tok: FluentTheme.c(tok, self.theme_mode)
        f = FluentTheme.font
        for w in self.scroll.winfo_children():
            w.destroy()

        items = (self._scan_data or {}).get(self._active_tab, [])
        if not items:
            box = ctk.CTkFrame(self.scroll, fg_color=c('bg_card'), corner_radius=14, border_width=1, border_color=c('border'))
            box.pack(fill="x", padx=8, pady=24)
            ctk.CTkLabel(
                box, text="✨  Harika! Bu kategoride temizlenecek öğe bulunamadı.",
                font=f(13, "bold"), text_color=c('success')
            ).pack(pady=34)
            return

        def _render_item(item, _idx):
            p = item["path"]
            sz = item.get("size_bytes", 0)
            row = ctk.CTkFrame(
                self.scroll, fg_color=c('bg_card'), corner_radius=10,
                border_width=1, border_color=c('border'), height=52
            )
            row.pack(fill="x", padx=6, pady=3)
            row.pack_propagate(False)
            FluidAnimator.bind_card_hover(row, self.theme_mode)

            var = ctk.BooleanVar(value=(p in self._selected))

            def _on_chk(path=p, size=sz, v=var):
                if v.get():
                    self._selected[path] = size
                else:
                    self._selected.pop(path, None)
                self._update_selection_btn()

            ctk.CTkCheckBox(
                row, text="", variable=var, width=24, command=_on_chk,
                fg_color=c('accent'), hover_color=c('accent_hover')
            ).pack(side="left", padx=(12, 6))

            mid = ctk.CTkFrame(row, fg_color="transparent")
            mid.pack(side="left", fill="both", expand=True, pady=6)
            ctk.CTkLabel(mid, text=item["name"], font=f(12, "bold"), text_color=c('text_primary'), anchor="w").pack(anchor="w")
            ctk.CTkLabel(mid, text=f"{item.get('parent', '')}  •  {os.path.dirname(p)}", font=f(10), text_color=c('text_muted'), anchor="w").pack(anchor="w")

            ctk.CTkLabel(
                row, text=item.get("size_human", ""), font=f(11, "bold"),
                text_color=c('accent_light'), fg_color=c('accent_subtle'),
                corner_radius=7, padx=8, pady=3
            ).pack(side="right", padx=(6, 10))

            ctk.CTkButton(
                row, text="", image=IconEngine.vector('eye', size=15, color=c('text_primary')),
                width=32, height=28, corner_radius=7,
                fg_color=c('bg_card_secondary'), hover_color=c('bg_card_hover'),
                command=lambda fp=p: QuickLookDrawer.toggle(self.app, fp, on_refresh=self.start_scan)
            ).pack(side="right", padx=2)

            FluentContextMenu.bind_to_widget(row, p, self.app, on_refresh=self.start_scan)

        FluidAnimator.render_chunked(self.scroll, items, _render_item, initial_batch=14, chunk_size=14, interval_ms=8)

    def _toggle_select_all(self):
        items = (self._scan_data or {}).get(self._active_tab, [])
        if not items:
            return
        all_selected = all(it["path"] in self._selected for it in items)
        if all_selected:
            for it in items:
                self._selected.pop(it["path"], None)
        else:
            for it in items:
                self._selected[it["path"]] = it.get("size_bytes", 0)
        self._update_selection_btn()
        self._render_active_tab()

    def _update_selection_btn(self):
        try:
            cnt = len(self._selected)
            total_b = sum(self._selected.values())
            sz_txt = StorageAnalyzer.format_bytes(total_b) if total_b > 0 else ""
            label = f"♻️ Geri Dönüşüme Gönder ({cnt}" + (f" • {sz_txt})" if sz_txt else ")")
            self.btn_clean.configure(
                text=label,
                state="normal" if cnt > 0 else "disabled"
            )
        except Exception:
            pass

    def _clean_selected(self):
        paths = list(self._selected.keys())
        if not paths:
            return
        FileOperationManager.move_to_recycle_bin(
            paths, app=self.app, on_refresh=self.start_scan
        )
