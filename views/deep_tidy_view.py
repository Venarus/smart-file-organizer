"""
Deep Tidy View — Recursive Folder Organizer UI (V2.2)
Lets the user pick or right-click ANY folder and tidy everything inside it:
- Mode toggle: In-Place (inside chosen folder, default) vs To Desktop/Folders
- Grouping toggle: By Category / By Date / Hybrid (Category + Year)
- Smart project protection (.git, package.json, etc.) & empty subfolder cleanup
- Instant Dry-Run Preview + Animated Execution Progress + 1-Click Full Batch Undo
"""

import os
import threading
from tkinter import filedialog
import customtkinter as ctk
from theme import FluentTheme
from glass_engine import GlassArtEngine
from deep_tidy import DeepTidyEngine
from animation import FluidAnimator, UIBridge
from config import DEFAULT_DOWNLOADS, DEFAULT_DOCUMENTS, DEFAULT_PICTURES, DEFAULT_VIDEOS


class DeepTidyView(ctk.CTkFrame):
    def __init__(self, master, app_controller):
        super().__init__(master, fg_color="transparent")
        self.app = app_controller
        self.theme_mode = self.app.theme_mode

        self.selected_folder = ""
        self.mode = "in_place"          # 'in_place' | 'to_folders'
        self.grouping = "category"      # 'category' | 'date' | 'hybrid'
        self.current_plan = None
        self.last_batch_id = None
        self.last_batch_root = None
        self._is_busy = False

        self._build_ui()

    def update_theme(self, theme_mode):
        self.theme_mode = theme_mode
        for w in self.winfo_children():
            w.destroy()
        self._build_ui()
        if self.selected_folder and os.path.isdir(self.selected_folder):
            self.path_entry.delete(0, "end")
            self.path_entry.insert(0, self.selected_folder)
            if self.current_plan:
                self._render_plan(self.current_plan)

    def open_folder_for_tidy(self, folder_path: str):
        """Sağ-tık menüsünden veya başka bir sayfadan gelen klasörü hemen önizlemeye alır."""
        if not folder_path or not os.path.isdir(folder_path):
            return
        self.selected_folder = os.path.normpath(folder_path)
        try:
            self.path_entry.delete(0, "end")
            self.path_entry.insert(0, self.selected_folder)
        except Exception:
            pass
        self._run_preview_async()

    def _build_ui(self):
        c = lambda tok: FluentTheme.c(tok, self.theme_mode)
        f = FluentTheme.font

        # 1. Üst Başlık Kartı
        header_card = ctk.CTkFrame(
            self, fg_color=c('bg_card'), corner_radius=14,
            border_width=1, border_color=c('border')
        )
        header_card.pack(fill="x", padx=12, pady=(6, 10))

        h_inner = ctk.CTkFrame(header_card, fg_color="transparent")
        h_inner.pack(fill="x", padx=18, pady=14)

        orb = GlassArtEngine.get_glass_orb(40, c('accent'), self.theme_mode)
        ctk.CTkLabel(
            h_inner, text="🧹", image=orb, compound="center",
            font=f(18), width=40, height=40
        ).pack(side="left", padx=(0, 12))

        title_col = ctk.CTkFrame(h_inner, fg_color="transparent")
        title_col.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            title_col,
            text="Derli Toplu Yap (Deep Tidy)",
            font=f(21, "bold", "Segoe UI Variable Display"),
            text_color=c('text_primary')
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_col,
            text="Herhangi bir klasörü ve içindeki tüm alt klasörleri tek tıkla düzenli hale getirin — önce önizleyin, isterseniz tek tıkla geri alın",
            font=f(12),
            text_color=c('text_secondary')
        ).pack(anchor="w", pady=(2, 0))

        self.btn_undo_batch = ctk.CTkButton(
            h_inner,
            text="↩️ Son Düzenlemeyi Geri Al",
            font=f(12, "bold"),
            fg_color=c('warning_bg'),
            hover_color=c('warning'),
            text_color=c('warning'),
            border_width=1,
            border_color=c('warning'),
            height=34,
            corner_radius=8,
            state="normal" if self.last_batch_id else "disabled",
            command=self._undo_last_batch
        )
        self.btn_undo_batch.pack(side="right")

        # 2. Klasör Seçimi & Seçenekler Kartı
        ctrl_card = ctk.CTkFrame(
            self, fg_color=c('bg_card'), corner_radius=14,
            border_width=1, border_color=c('border')
        )
        ctrl_card.pack(fill="x", padx=12, pady=(0, 10))

        ctrl_inner = ctk.CTkFrame(ctrl_card, fg_color="transparent")
        ctrl_inner.pack(fill="x", padx=18, pady=14)

        # Klasör seçme satırı
        row_path = ctk.CTkFrame(ctrl_inner, fg_color="transparent")
        row_path.pack(fill="x", pady=(0, 10))

        self.path_entry = ctk.CTkEntry(
            row_path,
            placeholder_text="📂 Düzenlemek istediğiniz klasörü seçin veya yolunu yapıştırın...",
            font=f(12),
            height=36,
            corner_radius=8,
            fg_color=c('bg_input'),
            border_color=c('border'),
            text_color=c('text_primary')
        )
        self.path_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.path_entry.bind("<Return>", lambda _e: self._on_entry_preview())
        FluidAnimator.bind_input_focus(self.path_entry, self.theme_mode)

        ctk.CTkButton(
            row_path,
            text="📂 Klasör Seç",
            font=f(12, "bold"),
            fg_color=c('bg_card_secondary'),
            hover_color=c('bg_card_hover'),
            text_color=c('text_primary'),
            border_width=1,
            border_color=c('border'),
            width=118,
            height=36,
            corner_radius=8,
            command=self._browse_folder
        ).pack(side="left", padx=(0, 8))

        self.btn_preview = ctk.CTkButton(
            row_path,
            text="🔍 Analiz Et & Önizle",
            font=f(12, "bold"),
            fg_color=c('accent'),
            hover_color=c('accent_hover'),
            text_color="#FFFFFF",
            width=155,
            height=36,
            corner_radius=8,
            command=self._on_entry_preview
        )
        self.btn_preview.pack(side="left")

        # Hızlı klasör çipleri
        quick_row = ctk.CTkFrame(ctrl_inner, fg_color="transparent")
        quick_row.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(
            quick_row, text="Hızlı Seç:", font=f(11, "bold"), text_color=c('text_muted')
        ).pack(side="left", padx=(0, 8))

        for lbl, pth in [
            ("📥 İndirilenler", DEFAULT_DOWNLOADS),
            ("📑 Belgeler", DEFAULT_DOCUMENTS),
            ("🖼️ Resimler", DEFAULT_PICTURES),
            ("🎬 Videolar", DEFAULT_VIDEOS),
        ]:
            ctk.CTkButton(
                quick_row,
                text=lbl,
                font=f(11),
                fg_color=c('bg_card_secondary'),
                hover_color=c('bg_card_hover'),
                text_color=c('text_primary'),
                border_width=1,
                border_color=c('border_subtle'),
                height=26,
                corner_radius=6,
                command=lambda p=pth: self.open_folder_for_tidy(p)
            ).pack(side="left", padx=3)

        # Mod ve Gruplama Satırı
        opts_row = ctk.CTkFrame(ctrl_inner, fg_color="transparent")
        opts_row.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(opts_row, text="Hedef Mod:", font=f(11, "bold"), text_color=c('text_secondary')).pack(side="left", padx=(0, 6))
        self.mode_seg = ctk.CTkSegmentedButton(
            opts_row,
            values=["📁 Klasörün Kendi İçinde", "🗂️ Desktop/Folders'a Topla"],
            font=f(11, "bold"),
            height=30,
            selected_color=c('accent'),
            selected_hover_color=c('accent_hover'),
            unselected_color=c('bg_card_secondary'),
            unselected_hover_color=c('bg_card_hover'),
            command=self._on_mode_change
        )
        self.mode_seg.pack(side="left", padx=(0, 16))
        self.mode_seg.set("📁 Klasörün Kendi İçinde" if self.mode == "in_place" else "🗂️ Desktop/Folders'a Topla")

        ctk.CTkLabel(opts_row, text="Düzenleme Stili:", font=f(11, "bold"), text_color=c('text_secondary')).pack(side="left", padx=(0, 6))
        self.group_seg = ctk.CTkSegmentedButton(
            opts_row,
            values=["🏷️ Türe Göre", "📅 Tarihe Göre", "✨ Karma (Tür+Yıl)"],
            font=f(11, "bold"),
            height=30,
            selected_color=c('accent'),
            selected_hover_color=c('accent_hover'),
            unselected_color=c('bg_card_secondary'),
            unselected_hover_color=c('bg_card_hover'),
            command=self._on_grouping_change
        )
        self.group_seg.pack(side="left")
        grp_lbl_map = {'category': '🏷️ Türe Göre', 'date': '📅 Tarihe Göre', 'hybrid': '✨ Karma (Tür+Yıl)'}
        self.group_seg.set(grp_lbl_map.get(self.grouping, '🏷️ Türe Göre'))

        # Güvenlik Anahtarları Satırı
        sw_row = ctk.CTkFrame(ctrl_inner, fg_color="transparent")
        sw_row.pack(fill="x")

        self.sw_subfolders = ctk.CTkSwitch(
            sw_row, text="Alt klasörlerin tamamını tara", font=f(11),
            progress_color=c('accent'), command=self._repreview_if_ready
        )
        self.sw_subfolders.select()
        self.sw_subfolders.pack(side="left", padx=(0, 16))

        self.sw_protect_projects = ctk.CTkSwitch(
            sw_row, text="Kod & proje klasörlerini koru (.git, package.json vb.)", font=f(11),
            progress_color=c('success'), command=self._repreview_if_ready
        )
        self.sw_protect_projects.select()
        self.sw_protect_projects.pack(side="left", padx=(0, 16))

        self.sw_clean_empty = ctk.CTkSwitch(
            sw_row, text="Boşalan eski klasörleri temizle", font=f(11),
            progress_color=c('accent'), command=self._repreview_if_ready
        )
        self.sw_clean_empty.select()
        self.sw_clean_empty.pack(side="left")

        # 3. Önizleme ve İlerleme Alanı
        self.preview_scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=c('bg_mica'),
            scrollbar_button_color=c('border'),
            scrollbar_button_hover_color=c('accent')
        )
        self.preview_scroll.pack(fill="both", expand=True, padx=12, pady=(0, 8))
        try:
            self.preview_scroll._parent_canvas.configure(yscrollincrement=12)
        except Exception:
            pass

        self._render_empty_state()

        # 4. Alt Uygulama Barı
        bottom_bar = ctk.CTkFrame(
            self, fg_color=c('bg_card'), corner_radius=12,
            border_width=1, border_color=c('border'), height=56
        )
        bottom_bar.pack(fill="x", padx=12, pady=(0, 8))
        bottom_bar.pack_propagate(False)

        b_inner = ctk.CTkFrame(bottom_bar, fg_color="transparent")
        b_inner.pack(fill="both", expand=True, padx=16, pady=10)

        self.lbl_status = ctk.CTkLabel(
            b_inner,
            text="Hazır — Önce bir klasör seçin, hiçbir dosya siz onaylamadan taşınmaz.",
            font=f(12),
            text_color=c('text_secondary'),
            anchor="w"
        )
        self.lbl_status.pack(side="left", fill="x", expand=True)

        self.progress_bar = ctk.CTkProgressBar(
            b_inner, width=160, height=8, corner_radius=4,
            fg_color=c('bg_card_secondary'), progress_color=c('success')
        )
        self.progress_bar.set(0.0)

        self.btn_execute = ctk.CTkButton(
            b_inner,
            text="⚡ Şimdi Derli Toplu Yap",
            font=f(13, "bold"),
            fg_color=c('success'),
            hover_color="#059669",
            text_color="#FFFFFF",
            width=195,
            height=36,
            corner_radius=9,
            state="disabled",
            command=self._execute_current_plan
        )
        self.btn_execute.pack(side="right", padx=(10, 0))

    def _render_empty_state(self):
        c = lambda tok: FluentTheme.c(tok, self.theme_mode)
        f = FluentTheme.font
        for w in self.preview_scroll.winfo_children():
            w.destroy()
        box = ctk.CTkFrame(
            self.preview_scroll, fg_color=c('bg_card'), corner_radius=12,
            border_width=1, border_color=c('border')
        )
        box.pack(fill="x", pady=16, padx=6)
        ctk.CTkLabel(
            box,
            text="🧹\n\nBir klasör seçin veya sağ-tık menüsünden 'Bu Klasörü Derli Toplu Yap' seçeneğine tıklayın.\n\n• Alt klasörlerdeki tüm dağınık dosyalar saniyeler içinde kategorilere ayrılır\n• Kod projeleri (.git, package.json, requirements.txt vb.) otomatik korunur\n• İşlem sonunda tek tıkla komple geri alabilirsiniz (Batch Undo)",
            font=f(12),
            text_color=c('text_secondary'),
            justify="center"
        ).pack(pady=34, padx=24)

    def _browse_folder(self):
        folder = filedialog.askdirectory(title="Derli Toplu Yapılacak Klasörü Seçin")
        if folder:
            self.open_folder_for_tidy(folder)

    def _on_entry_preview(self):
        p = self.path_entry.get().strip().strip('"')
        if not p or not os.path.isdir(p):
            FluidAnimator.show_toast(
                self.app, "Geçersiz Klasör", "Lütfen var olan bir klasör seçin.",
                theme_mode=self.theme_mode, level='warning'
            )
            return
        self.selected_folder = os.path.normpath(p)
        self._run_preview_async()

    def _on_mode_change(self, val):
        self.mode = "to_folders" if "Folders" in val else "in_place"
        self._repreview_if_ready()

    def _on_grouping_change(self, val):
        if "Tarih" in val:
            self.grouping = "date"
        elif "Karma" in val:
            self.grouping = "hybrid"
        else:
            self.grouping = "category"
        self._repreview_if_ready()

    def _repreview_if_ready(self):
        if self.selected_folder and os.path.isdir(self.selected_folder) and not self._is_busy:
            self._run_preview_async()

    def _run_preview_async(self):
        if self._is_busy or not self.selected_folder:
            return
        self._is_busy = True
        c = lambda tok: FluentTheme.c(tok, self.theme_mode)
        self.btn_execute.configure(state="disabled")
        self.btn_preview.configure(state="disabled", text="⏳ Analiz Ediliyor...")
        self.lbl_status.configure(text="Klasör ve tüm alt klasörler taranıyor (Dry-Run)...", text_color=c('accent_light'))

        for w in self.preview_scroll.winfo_children():
            w.destroy()
        FluidAnimator.create_skeleton(self.preview_scroll, rows=4, row_height=48, theme_mode=self.theme_mode)

        inc_sub = bool(self.sw_subfolders.get())
        prot_proj = bool(self.sw_protect_projects.get())
        rem_empty = bool(self.sw_clean_empty.get())
        target_root = self.app.cfg.get('target', '')

        def _worker():
            plan = DeepTidyEngine.plan_tidy(
                root_folder=self.selected_folder,
                mode=self.mode,
                grouping=self.grouping,
                target_folders_root=target_root,
                include_subfolders=inc_sub,
                protect_projects=prot_proj,
                remove_empty_dirs=rem_empty
            )
            UIBridge.post(lambda: self._on_preview_done(plan))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_preview_done(self, plan):
        self._is_busy = False
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return

        c = lambda tok: FluentTheme.c(tok, self.theme_mode)
        self.btn_preview.configure(state="normal", text="🔍 Analiz Et & Önizle")
        self.current_plan = plan

        if not plan.get('valid'):
            self.lbl_status.configure(text=plan.get('error', 'Analiz hatası'), text_color=c('danger'))
            self._render_empty_state()
            return

        self._render_plan(plan)

    def _render_plan(self, plan):
        c = lambda tok: FluentTheme.c(tok, self.theme_mode)
        f = FluentTheme.font

        for w in self.preview_scroll.winfo_children():
            w.destroy()

        total_files = plan['total_files']
        proj_cnt = len(plan['protected_projects'])
        tidy_cnt = plan['already_tidy_count']

        # 1. Özet İstatistik Satırı
        stats_row = ctk.CTkFrame(self.preview_scroll, fg_color="transparent")
        stats_row.pack(fill="x", pady=(2, 10))
        stats_row.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="tidy_stat")

        stat_defs = [
            ("📦 Taşınacak Dosya", f"{total_files:,}".replace(',', '.'), c('accent_light')),
            ("💾 Toplam Boyut", plan['total_size_human'], c('success')),
            ("🛡️ Korunan Proje", str(proj_cnt), c('warning')),
            ("✅ Zaten Düzenli", f"{tidy_cnt:,}".replace(',', '.'), c('text_secondary')),
        ]
        for idx, (lbl_t, val_t, col_t) in enumerate(stat_defs):
            sc = ctk.CTkFrame(
                stats_row, fg_color=c('bg_card'), corner_radius=10,
                border_width=1, border_color=c('border'), height=66
            )
            sc.grid(row=0, column=idx, sticky="nsew", padx=4)
            sc.pack_propagate(False)
            ctk.CTkLabel(sc, text=lbl_t, font=f(10, "bold"), text_color=c('text_muted')).pack(anchor="w", padx=12, pady=(8, 0))
            ctk.CTkLabel(sc, text=val_t, font=f(18, "bold"), text_color=col_t).pack(anchor="w", padx=12, pady=(2, 6))

        if total_files == 0:
            ok_card = ctk.CTkFrame(
                self.preview_scroll, fg_color=c('bg_card'), corner_radius=12,
                border_width=1, border_color=c('success')
            )
            ok_card.pack(fill="x", pady=8, padx=4)
            ctk.CTkLabel(
                ok_card,
                text=f"✨ Harika! Bu klasör zaten tamamen derli toplu ({tidy_cnt} dosya yerinde, {plan['elapsed_ms']:.0f} ms).",
                font=f(13, "bold"),
                text_color=c('success')
            ).pack(pady=24, padx=20)
            self.btn_execute.configure(state="disabled")
            self.lbl_status.configure(text="Taşınacak dağınık dosya bulunamadı.", text_color=c('success'))
            return

        # 2. Hedef Kategori Dağılımı
        cat_card = ctk.CTkFrame(
            self.preview_scroll, fg_color=c('bg_card'), corner_radius=12,
            border_width=1, border_color=c('border')
        )
        cat_card.pack(fill="x", pady=(0, 10), padx=4)
        cat_in = ctk.CTkFrame(cat_card, fg_color="transparent")
        cat_in.pack(fill="x", padx=16, pady=12)

        ctk.CTkLabel(
            cat_in,
            text=f"📁 Oluşturulacak / Doldurulacak Kategoriler  ({plan['dest_root']})",
            font=f(13, "bold"),
            text_color=c('text_primary')
        ).pack(anchor="w", pady=(0, 8))

        for cat_name, cs in plan['category_summary'].items():
            r = ctk.CTkFrame(cat_in, fg_color=c('bg_card_secondary'), corner_radius=7, height=34)
            r.pack(fill="x", pady=2)
            r.pack_propagate(False)
            ctk.CTkLabel(r, text=f"📂  {cat_name}", font=f(12, "bold"), text_color=c('text_primary')).pack(side="left", padx=12)
            ctk.CTkLabel(
                r,
                text=f"{cs['count']} dosya  •  {cs['size_human']}",
                font=f(11, "bold"),
                text_color=c('accent_light')
            ).pack(side="right", padx=12)

        # 3. Korunan Projeler (Varsa)
        if plan['protected_projects']:
            p_card = ctk.CTkFrame(
                self.preview_scroll, fg_color=c('bg_card'), corner_radius=12,
                border_width=1, border_color=c('warning')
            )
            p_card.pack(fill="x", pady=(0, 10), padx=4)
            p_in = ctk.CTkFrame(p_card, fg_color="transparent")
            p_in.pack(fill="x", padx=16, pady=10)
            proj_names = ", ".join(p['name'] for p in plan['protected_projects'][:8])
            if len(plan['protected_projects']) > 8:
                proj_names += f" (+{len(plan['protected_projects']) - 8})"
            ctk.CTkLabel(
                p_in,
                text=f"🛡️ Korunan Kod/Proje Klasörleri (Dokunulmayacak): {proj_names}",
                font=f(11, "bold"),
                text_color=c('warning'),
                anchor="w",
                wraplength=820
            ).pack(anchor="w")

        # 4. Örnek Taşıma Önizlemesi (İlk 25 dosya)
        sample_card = ctk.CTkFrame(
            self.preview_scroll, fg_color=c('bg_card'), corner_radius=12,
            border_width=1, border_color=c('border')
        )
        sample_card.pack(fill="x", pady=(0, 8), padx=4)
        s_in = ctk.CTkFrame(sample_card, fg_color="transparent")
        s_in.pack(fill="x", padx=16, pady=12)

        ctk.CTkLabel(
            s_in,
            text=f"📋 Taşıma Önizlemesi (İlk {min(25, total_files)} / {total_files} dosya)",
            font=f(12, "bold"),
            text_color=c('text_secondary')
        ).pack(anchor="w", pady=(0, 6))

        for op in plan['operations'][:25]:
            rel_dst = os.path.relpath(op['dst_dir'], plan['dest_root'])
            row = ctk.CTkFrame(s_in, fg_color=c('bg_card_secondary'), corner_radius=6, height=30)
            row.pack(fill="x", pady=1)
            row.pack_propagate(False)
            fname = op['name'] if len(op['name']) <= 38 else op['name'][:35] + "..."
            ctk.CTkLabel(row, text=f"📄 {fname}", font=f(11), text_color=c('text_primary')).pack(side="left", padx=10)
            ctk.CTkLabel(row, text=f"➔  {rel_dst}", font=f(11, "bold"), text_color=c('accent_light')).pack(side="right", padx=10)

        self.btn_execute.configure(state="normal")
        self.lbl_status.configure(
            text=f"Önizleme hazır ({plan['elapsed_ms']:.0f} ms): {total_files} dosya düzenlenmeye hazır.",
            text_color=c('accent_light')
        )

    def _execute_current_plan(self):
        if self._is_busy or not self.current_plan or not self.current_plan.get('operations'):
            return
        self._is_busy = True
        c = lambda tok: FluentTheme.c(tok, self.theme_mode)
        self.btn_execute.configure(state="disabled", text="⏳ Düzenleniyor...")
        self.btn_preview.configure(state="disabled")
        self.progress_bar.pack(side="right", padx=8)
        self.progress_bar.set(0.05)

        plan = self.current_plan

        def _on_progress(done, total, fname):
            ratio = max(0.05, min(1.0, done / float(max(1, total))))
            UIBridge.post(lambda: self._update_progress_ui(ratio, done, total, fname))

        def _worker():
            res = DeepTidyEngine.execute_tidy(plan, progress_callback=_on_progress)
            UIBridge.post(lambda: self._on_execute_done(res))

        threading.Thread(target=_worker, daemon=True).start()

    def _update_progress_ui(self, ratio, done, total, fname):
        try:
            if self.winfo_exists():
                self.progress_bar.set(ratio)
                self.lbl_status.configure(text=f"Taşınıyor ({done}/{total}): {fname[:36]}")
        except Exception:
            pass

    def _on_execute_done(self, res):
        self._is_busy = False
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return

        c = lambda tok: FluentTheme.c(tok, self.theme_mode)
        self.progress_bar.pack_forget()
        self.btn_preview.configure(state="normal")
        self.btn_execute.configure(text="⚡ Şimdi Derli Toplu Yap", state="disabled")

        if res.get('batch_id'):
            self.last_batch_id = res['batch_id']
            self.last_batch_root = res.get('root_folder')
            self.btn_undo_batch.configure(state="normal")

        msg = res.get('message', 'İşlem tamamlandı.')
        self.lbl_status.configure(text=f"✅ {msg}", text_color=c('success') if res.get('success') else c('warning'))
        FluidAnimator.show_toast(
            self.app,
            "Derli Toplu Tamamlandı",
            msg,
            theme_mode=self.theme_mode,
            duration_ms=3600,
            level='success' if res.get('failed_count', 0) == 0 else 'warning'
        )
        # Sonucu tazelemek için hızlı yeniden analiz
        self._run_preview_async()

    def _undo_last_batch(self):
        if self._is_busy or not self.last_batch_id:
            return
        self._is_busy = True
        bid = self.last_batch_id
        broot = self.last_batch_root
        self.btn_undo_batch.configure(state="disabled", text="⏳ Geri Alınıyor...")

        def _worker():
            res = DeepTidyEngine.undo_tidy(bid, root_folder=broot)
            UIBridge.post(lambda: self._on_undo_done(res))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_undo_done(self, res):
        self._is_busy = False
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return

        c = lambda tok: FluentTheme.c(tok, self.theme_mode)
        self.btn_undo_batch.configure(text="↩️ Son Düzenlemeyi Geri Al")
        if res.get('success'):
            self.last_batch_id = None
            self.btn_undo_batch.configure(state="disabled")
            self.lbl_status.configure(text=f"↩️ {res['message']}", text_color=c('warning'))
            FluidAnimator.show_toast(
                self.app, "Toplu İşlem Geri Alındı", res['message'],
                theme_mode=self.theme_mode, level='success'
            )
            if self.selected_folder and os.path.isdir(self.selected_folder):
                self._run_preview_async()
        else:
            self.btn_undo_batch.configure(state="normal")
            FluidAnimator.show_toast(
                self.app, "Geri Alma Hatası", res.get('message', 'Hata'),
                theme_mode=self.theme_mode, level='error'
            )
