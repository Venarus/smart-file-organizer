"""
Redesigned Modern Dashboard (V2.2 — Smooth Animated & Zero-Flicker Edition)
Features:
- AnimatedHeroBanner: Single native tk.Canvas with flowing Indigo/Purple/Blue silk waves
  and crisp direct-painted text — ZERO overlapping transparent CTkFrames, ZERO black boxes!
- <5ms SQLite FastIndex instant seeding (zero "..." / "Hesaplanıyor" freeze on open)
- Smooth Cubic Ease-Out KPI Counter roll-up & Donut Ring sweep animation
- Middle Bento: Live Disk Donut + Category Area Curve; 4 Colorful 3D Folder Cards with icon lift
- Bottom Bento: Real Recent Files (with Quick Look 👁️ & right-click menu) + AI Tools Stack
- Lightweight tk.Frame inner layout wrappers to slash CTkCanvas overhead during scroll/resize
"""

import os
import math
import time
import shutil
import threading
import tkinter as tk
from datetime import datetime
import customtkinter as ctk
from theme import FluentTheme
from glass_engine import GlassArtEngine
from icon_engine import IconEngine
from storage_analyzer import StorageAnalyzer
from fast_index import FastIndex
from security_backup import SecurityBackupEngine
from animation import FluidAnimator, UIBridge
from notification_center import FluentContextMenu
from command_palette import CommandPalette
from quick_look import QuickLookDrawer
from config import DEFAULT_DESKTOP


def _fmt_disk_gb(num_bytes: int) -> str:
    gb = num_bytes / (1024 ** 3)
    if gb >= 1000:
        return f"{gb / 1024.0:.1f} TB"
    return f"{gb:.0f} GB"


def _fmt_compact_count(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 10_000:
        return f"{n / 1_000:.1f}K"
    return f"{int(round(n)):,}".replace(',', '.')


class AnimatedHeroBanner(tk.Canvas):
    """
    Tek bir yerel tk.Canvas üzerinde çizilen canlı ipek dalgalı (Silk Wave) Hero Banner.
    - Üst üste şeffaf CTkFrame koymadığı için SİYAH KUTU ve GEÇ GELEN YAZI sorununu %100 bitirir!
    - Kaydırma sırasında veya görünmezken animasyonu otomatik duraklatır (düşük CPU).
    """

    def __init__(self, master, app_controller, theme_mode: str, watch_ok: bool, monitored_count: int):
        c = lambda tok: FluentTheme.c(tok, theme_mode)
        super().__init__(
            master,
            height=116,
            bg=c('bg_card'),
            highlightthickness=1,
            highlightbackground=c('border'),
            bd=0
        )
        self.app = app_controller
        self.theme_mode = theme_mode
        self._watch_ok = watch_ok
        self._monitored_count = monitored_count
        self._phase = 0.0
        self._after_id = None
        self._btn_tidy_win = None
        self._btn_quick_win = None
        self._last_w = 0

        f = FluentTheme.font
        self._wave_img = IconEngine.emoji("👋", size=34, as_tk=True)
        self.btn_quick = ctk.CTkButton(
            self,
            text=" Hızlı İşlemler",
            image=IconEngine.vector('sparkles', size=15, color="#FFFFFF"),
            compound="left",
            font=f(12, "bold"),
            fg_color=c('accent'),
            hover_color=c('accent_hover'),
            text_color="#FFFFFF",
            bg_color=c('bg_card'),
            corner_radius=10,
            height=38,
            width=144,
            command=lambda: CommandPalette.toggle(self.app)
        )
        self.btn_tidy = ctk.CTkButton(
            self,
            text=" Derli Toplu Yap",
            image=IconEngine.vector('tidy', size=15, color=c('text_primary')),
            compound="left",
            font=f(12, "bold"),
            fg_color=c('bg_card_secondary'),
            hover_color=c('bg_card_hover'),
            text_color=c('text_primary'),
            bg_color=c('bg_card'),
            border_width=1,
            border_color=c('border'),
            corner_radius=10,
            height=38,
            width=146,
            command=lambda: self.app.navigate_to('deep_tidy')
        )

        self.bind("<Configure>", self._on_resize)
        self.bind("<Destroy>", self._on_destroy)
        self._draw_frame(960, 116)
        self._schedule_tick()

    def _on_destroy(self, _e=None):
        if self._after_id:
            try:
                self.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None

    def _on_resize(self, event):
        w = max(420, int(event.width))
        h = max(100, int(event.height))
        if abs(w - self._last_w) >= 4:
            self._draw_frame(w, h)

    def _draw_frame(self, w: int, h: int):
        self._last_w = w
        c = lambda tok: FluentTheme.c(tok, self.theme_mode)
        dark = FluentTheme.is_dark(self.theme_mode)

        self.delete("wave")
        self.delete("text_layer")

        # Akıcı ipek dalga kurdeleleri (indigo / mor / mavi)
        bg_hex = c('bg_card')
        acc1 = FluentTheme.interpolate_color(bg_hex, c('accent'), 0.42 if dark else 0.18)
        acc2 = FluentTheme.interpolate_color(bg_hex, c('accent_violet'), 0.50 if dark else 0.22)
        acc3 = FluentTheme.interpolate_color(bg_hex, c('info'), 0.38 if dark else 0.16)
        glow_l = FluentTheme.interpolate_color(bg_hex, c('accent'), 0.20 if dark else 0.10)

        # Arka ambient ışık halkaları
        self.create_oval(w * 0.34, -h * 0.65, w * 0.78, h * 1.35, fill=glow_l, outline="", tags="wave")
        self.create_oval(w * 0.56, -h * 0.35, w * 0.96, h * 1.45, fill=acc1, outline="", tags="wave")

        # 3 adet yumuşak hareketli sinüs dalgası
        wave_specs = [
            (0.28, 0.25, h * 0.26, 2.0, acc2, 18),
            (0.32, 1.35, h * 0.20, 2.4, acc3, 10),
            (0.36, 2.55, h * 0.16, 1.8, c('accent_light'), 3),
        ]
        for start_frac, ph_off, amp, freq, col, lw in wave_specs:
            pts = []
            x0 = int(w * start_frac)
            step = max(18, (w - x0) // 24)
            for x in range(x0, w + step, step):
                t = (x - x0) / max(1.0, (w - x0))
                y = h * 0.52 + math.sin(t * math.pi * freq + self._phase + ph_off) * amp
                pts.extend([x, y])
            if len(pts) >= 4:
                self.create_line(pts, fill=col, width=lw, smooth=True, capstyle=tk.ROUND, tags="wave")

        # Sol metin katmanı: Tam renkli Windows 11 Fluent 👋 + Plus Jakarta Sans + Inter!
        disp_fam = FluentTheme.display_font_family()
        body_fam = FluentTheme.body_font_family()
        self.create_image(42, 40, image=self._wave_img, anchor="center", tags="text_layer")
        self.create_text(
            68, 40,
            text="Merhaba!",
            anchor="w",
            fill=c('text_primary'),
            font=(disp_fam, 21, "bold"),
            tags="text_layer"
        )

        # Canlı İzleyici Rozeti
        pill_x = 220
        pill_bg = c('success_bg') if self._watch_ok else c('warning_bg')
        pill_fg = c('success') if self._watch_ok else c('warning')
        pill_txt = "● İzleyici Aktif" if self._watch_ok else "● Duraklatıldı"
        self.create_rectangle(pill_x, 28, pill_x + 114, 50, fill=pill_bg, outline=pill_fg, width=1, tags="text_layer")
        self.create_text(
            pill_x + 57, 39,
            text=pill_txt,
            anchor="center",
            fill=pill_fg,
            font=(body_fam, 9, "bold"),
            tags="text_layer"
        )

        self.create_text(
            26, 80,
            text=f"Dosyalarını daha düzenli bir şekilde yönetmek için hazırsın  •  {self._monitored_count} klasör izleniyor",
            anchor="w",
            fill=c('text_secondary'),
            font=(body_fam, 10),
            tags="text_layer"
        )

        # Sağ butonlar (canvas penceresi olarak konumlandırılır)
        if self._btn_quick_win is None:
            self._btn_quick_win = self.create_window(w - 22, h // 2, anchor="e", window=self.btn_quick)
            self._btn_tidy_win = self.create_window(w - 174, h // 2, anchor="e", window=self.btn_tidy)
        else:
            self.coords(self._btn_quick_win, w - 22, h // 2)
            self.coords(self._btn_tidy_win, w - 174, h // 2)

    def _schedule_tick(self):
        if FluidAnimator.get_animation_mode() != 'full':
            return

        def _tick():
            self._after_id = None
            try:
                if not self.winfo_exists():
                    return
                if self.winfo_viewable() and not FluidAnimator.is_scrolling() and self._last_w > 0:
                    self._phase = (self._phase + 0.085) % (math.pi * 2.0)
                    self._draw_frame(self._last_w, self.winfo_height() or 116)
                self._after_id = self.after(55, _tick)
            except Exception:
                pass

        self._after_id = self.after(90, _tick)


class HomeView(ctk.CTkFrame):
    def __init__(self, master, app_controller):
        super().__init__(master, fg_color="transparent")
        self.app = app_controller
        self.theme_mode = self.app.theme_mode
        self._is_loading_stats = False
        self._is_updating_pending = False
        self._last_pending_ts = 0.0
        self._rendered_ledger_rev = -1
        self._rendered_storage_id = None
        self._prev_files = 0
        self._prev_dirs = 0
        self._prev_organized = 0
        self._prev_pending = 0

        self._build_ui()

    def update_theme(self, theme_mode):
        self.theme_mode = theme_mode
        self._rendered_ledger_rev = -1
        self._rendered_storage_id = None
        for widget in self.winfo_children():
            widget.destroy()
        self._build_ui()

    @staticmethod
    def _get_activity_summary():
        history = SecurityBackupEngine.get_history(limit=1000, active_only=True)
        today_prefix = datetime.now().strftime('%Y-%m-%d')
        today_cnt = sum(1 for tx in history if str(tx.get('timestamp', '')).startswith(today_prefix))
        return {'today': today_cnt, 'total': len(history)}

    def _get_disk_metrics(self) -> dict:
        target = self.app.cfg.get('target', '') or os.path.expanduser('~')
        probe = target if os.path.exists(target) else os.path.expanduser('~')
        try:
            du = shutil.disk_usage(probe)
            pct = (du.used / du.total * 100.0) if du.total > 0 else 0.0
            drive = os.path.splitdrive(os.path.abspath(probe))[0] or "C:"
            return {
                'drive': drive,
                'pct': pct,
                'used_str': _fmt_disk_gb(du.used),
                'free_str': _fmt_disk_gb(du.free),
                'total_str': _fmt_disk_gb(du.total),
            }
        except Exception:
            return {'drive': 'C:', 'pct': 0.0, 'used_str': '0 GB', 'free_str': '0 GB', 'total_str': '0 GB'}

    def _get_instant_seed_storage(self, target_base: str):
        """SQLite FastIndex üzerinden <3 ms içinde anında ilk veriyi getirir (sıfır '...' beklemesi)."""
        cached = StorageAnalyzer._cache.get(target_base)
        if cached is not None:
            return cached
        if target_base and os.path.isdir(target_base):
            try:
                idx_sum = FastIndex.get_storage_summary(target_base)
                if idx_sum and idx_sum.get('total_files', 0) > 0:
                    return idx_sum
            except Exception:
                pass
        return None

    def _count_pending_files(self) -> int:
        sources = self.app.cfg.get('sources', [])
        target = os.path.normcase(os.path.normpath(self.app.cfg.get('target', '')))
        norm_dt = os.path.normcase(os.path.normpath(DEFAULT_DESKTOP))
        baseline = set(self.app.cfg.get('desktop_baseline', []))
        ignored = {'desktop.ini', 'thumbs.db', '.ds_store'}
        pending = 0

        for folder in sources:
            if not os.path.exists(folder):
                continue
            nf = os.path.normcase(os.path.normpath(folder))
            if nf == target or nf.startswith(target + os.sep):
                continue
            is_dt = (nf == norm_dt)
            try:
                with os.scandir(folder) as it:
                    for entry in it:
                        name = entry.name
                        if name.lower() in ignored or name.startswith('.'):
                            continue
                        if is_dt and name in baseline:
                            continue
                        if entry.is_file(follow_symlinks=False):
                            pending += 1
            except Exception:
                pass
        return pending

    def on_page_show(self):
        c = lambda token: FluentTheme.c(token, self.theme_mode)
        cur_rev = SecurityBackupEngine.get_revision()

        if cur_rev != self._rendered_ledger_rev:
            summary = self._get_activity_summary()
            self._prev_organized = summary.get('total', 0)
            if hasattr(self, 'recent_container') and self.recent_container.winfo_exists():
                self._populate_recent_list(c)
            self._rendered_ledger_rev = cur_rev

        target_base = self.app.cfg.get('target', '')
        cached_storage = StorageAnalyzer._cache.get(target_base)
        if cached_storage is not None:
            if id(cached_storage) != self._rendered_storage_id:
                self._apply_storage_stats(cached_storage, animate=True)
        elif not self._is_loading_stats:
            self._is_loading_stats = True
            threading.Thread(target=self._async_load_stats, args=(target_base,), daemon=True).start()

        now = time.perf_counter()
        if not self._is_updating_pending and (now - self._last_pending_ts) > 4.0:
            self._is_updating_pending = True
            self._last_pending_ts = now
            threading.Thread(target=self._async_update_pending, daemon=True).start()

    def _async_update_pending(self):
        try:
            cnt = self._count_pending_files()
            summary = self.app.watcher.get_status_summary()

            def _apply():
                try:
                    if hasattr(self, 'lbl_last_access') and self.lbl_last_access.winfo_exists():
                        self.lbl_last_access.configure(text=summary.get('last_scan', 'Şimdi'))
                    if hasattr(self, 'lbl_pending_badge') and self.lbl_pending_badge.winfo_exists():
                        txt = "Temiz" if cnt == 0 else f"{cnt} yeni"
                        self.lbl_pending_badge.configure(text=txt)
                    self._prev_pending = cnt
                except Exception:
                    pass

            UIBridge.post(_apply)
        finally:
            self._is_updating_pending = False

    def _async_load_stats(self, target_base, force=False):
        try:
            data = StorageAnalyzer.analyze_folder(target_base, force_refresh=force)
            UIBridge.post(lambda: self._apply_storage_stats(data, animate=True))
        except Exception:
            pass
        finally:
            self._is_loading_stats = False

    def _apply_storage_stats(self, data, animate: bool = True):
        if not data:
            return
        self._rendered_storage_id = id(data)
        try:
            if not self.winfo_exists():
                return
            tf = int(data.get('total_files', 0))
            td = int(data.get('total_dirs', 0))
            cats = data.get('categories', [])

            if hasattr(self, 'lbl_total_files') and self.lbl_total_files.winfo_exists():
                if animate and tf != self._prev_files:
                    FluidAnimator.animate_counter(
                        self.lbl_total_files, self._prev_files, tf,
                        duration_ms=340, formatter=_fmt_compact_count
                    )
                else:
                    self.lbl_total_files.configure(text=_fmt_compact_count(tf))
                self._prev_files = tf

            if hasattr(self, 'lbl_total_files_badge') and self.lbl_total_files_badge.winfo_exists():
                self.lbl_total_files_badge.configure(text=f"{len(cats)} kategori")
            if hasattr(self, 'lbl_total_size') and self.lbl_total_size.winfo_exists():
                self.lbl_total_size.configure(text=data.get('total_size_human', '0 B'))

            if hasattr(self, 'lbl_total_dirs') and self.lbl_total_dirs.winfo_exists():
                if animate and td != self._prev_dirs:
                    FluidAnimator.animate_counter(
                        self.lbl_total_dirs, self._prev_dirs, td,
                        duration_ms=340, formatter=_fmt_compact_count
                    )
                else:
                    self.lbl_total_dirs.configure(text=_fmt_compact_count(td))
                self._prev_dirs = td

            if hasattr(self, 'lbl_folders_vol') and self.lbl_folders_vol.winfo_exists():
                self.lbl_folders_vol.configure(text=data.get('total_size_human', '0 B'))

            if hasattr(self, 'lbl_sparkline') and self.lbl_sparkline.winfo_exists():
                cat_vals = [float(x.get('size_bytes', 0)) for x in cats[:8]]
                spark_img = GlassArtEngine.get_area_sparkline(cat_vals, width=215, height=96, theme_mode=self.theme_mode)
                self.lbl_sparkline.configure(image=spark_img)
        except Exception:
            pass

    def _refresh_storage_now(self):
        if self._is_loading_stats:
            return
        self._is_loading_stats = True
        StorageAnalyzer.invalidate_cache()
        disk = self._get_disk_metrics()
        if hasattr(self, 'lbl_main_donut') and self.lbl_main_donut.winfo_exists():
            FluidAnimator.animate_donut(
                self.lbl_main_donut, disk['pct'], center_sub=disk['total_str'],
                size=114, theme_mode=self.theme_mode, bg_token='bg_card', ring_width=11
            )
        target_base = self.app.cfg.get('target', '')
        threading.Thread(target=self._async_load_stats, args=(target_base, True), daemon=True).start()

    def _build_ui(self):
        c = lambda token: FluentTheme.c(token, self.theme_mode)
        f = FluentTheme.font
        mica_bg = c('bg_mica')
        card_bg = c('bg_card')

        self.scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=mica_bg,
            scrollbar_button_color=c('border'),
            scrollbar_button_hover_color=c('accent')
        )
        self.scroll.pack(fill="both", expand=True, padx=8, pady=(2, 6))
        try:
            self.scroll._parent_canvas.configure(yscrollincrement=14)
        except Exception:
            pass

        target_base = self.app.cfg.get('target', '')
        seed_storage = self._get_instant_seed_storage(target_base)
        disk = self._get_disk_metrics()
        watcher_sum = self.app.watcher.get_status_summary()

        # =====================================================================
        # 1. CANLI ANİMASYONLU HERO BANNER (Sıfır siyah kutu — Tek tk.Canvas!)
        # =====================================================================
        self.hero_canvas = AnimatedHeroBanner(
            self.scroll,
            app_controller=self.app,
            theme_mode=self.theme_mode,
            watch_ok=self.app.cfg.get('auto_watch', True),
            monitored_count=watcher_sum['monitored_count']
        )
        self.hero_canvas.pack(fill="x", pady=(4, 12), padx=4)

        # =====================================================================
        # 2. 4'LÜ KPI İSTATİSTİK KARTLARI (Anında SQLite + Ease-Out Sayaç)
        # =====================================================================
        stats_grid = tk.Frame(self.scroll, bg=mica_bg)
        stats_grid.pack(fill="x", pady=(0, 12), padx=2)
        for i in range(4):
            stats_grid.grid_columnconfigure(i, weight=1, uniform="kpi_col")

        init_files = int(seed_storage.get('total_files', 0)) if seed_storage else 0
        init_size = seed_storage.get('total_size_human', '0 B') if seed_storage else 'Taranıyor'
        init_dirs = int(seed_storage.get('total_dirs', 0)) if seed_storage else 0
        init_cats = len(seed_storage.get('categories', [])) if seed_storage else 0

        self.lbl_total_files, self.lbl_total_files_badge = self._create_kpi_card(
            stats_grid, 0, "📁", "#4F46E5", "Toplam Dosya",
            _fmt_compact_count(init_files) if seed_storage else "0",
            f"{init_cats} kategori", c('success'), c, f
        )
        self.lbl_total_size, _ = self._create_kpi_card(
            stats_grid, 1, "💾", "#0EA5E9", "Toplam Boyut",
            init_size, f"{disk['drive']} %{int(round(disk['pct']))}", c('info'), c, f
        )
        self.lbl_total_dirs, _ = self._create_kpi_card(
            stats_grid, 2, "🗂️", "#F59E0B", "Klasörler",
            _fmt_compact_count(init_dirs) if seed_storage else "0",
            f"{watcher_sum['monitored_count']} kaynak", c('warning'), c, f
        )
        self.lbl_last_access, self.lbl_pending_badge = self._create_kpi_card(
            stats_grid, 3, "🕒", "#8B5CF6", "Son Tarama",
            watcher_sum.get('last_scan', 'Şimdi'),
            "Hazır", c('accent_violet_light'), c, f
        )

        self.lbl_organized_files = self.lbl_total_files
        self.lbl_pending_files = self.lbl_pending_badge

        # Açılışta yumuşak sayaç animasyonu
        if seed_storage and init_files > 0:
            self._prev_files = init_files
            self._prev_dirs = init_dirs
            self.after(60, lambda: FluidAnimator.animate_counter(
                self.lbl_total_files, max(0, int(init_files * 0.65)), init_files,
                duration_ms=340, formatter=_fmt_compact_count
            ))

        # =====================================================================
        # 3. ORTA BENTO SATIRI: DEPOLAMA DURUMU (Donut + Eğri) & HIZLI ERİŞİM
        # =====================================================================
        mid_frame = tk.Frame(self.scroll, bg=mica_bg)
        mid_frame.pack(fill="x", pady=(0, 12), padx=2)
        mid_frame.grid_columnconfigure(0, weight=11, uniform="mid_col")
        mid_frame.grid_columnconfigure(1, weight=10, uniform="mid_col")

        # --- SOL: DEPOLAMA DURUMU ---
        storage_card = ctk.CTkFrame(
            mid_frame, fg_color=card_bg, corner_radius=14,
            border_width=1, border_color=c('border'), height=204
        )
        storage_card.grid(row=0, column=0, sticky="nsew", padx=(2, 6))
        storage_card.pack_propagate(False)
        FluidAnimator.bind_card_hover(storage_card, self.theme_mode)

        s_in = tk.Frame(storage_card, bg=card_bg)
        s_in.pack(fill="both", expand=True, padx=18, pady=14)

        s_hdr = tk.Frame(s_in, bg=card_bg)
        s_hdr.pack(fill="x")

        ctk.CTkLabel(
            s_hdr, text="Depolama Durumu", font=f(15, "bold"),
            text_color=c('text_primary'), fg_color=card_bg
        ).pack(side="left")

        ctk.CTkButton(
            s_hdr, text="", image=IconEngine.vector('refresh', size=14, color=c('text_muted')),
            width=28, height=26, corner_radius=6,
            fg_color="transparent", hover_color=c('bg_card_hover'),
            command=self._refresh_storage_now
        ).pack(side="right")

        ctk.CTkLabel(
            s_in, text=f"Disk Kullanımı ({disk['drive']})", font=f(11),
            text_color=c('text_muted'), fg_color=card_bg
        ).pack(anchor="w", pady=(0, 8))

        s_body = tk.Frame(s_in, bg=card_bg)
        s_body.pack(fill="both", expand=True)

        # Animasyonlu Donut Grafiği
        donut_img = GlassArtEngine.get_donut_chart(
            percent=disk['pct'],
            center_top=f"%{int(round(disk['pct']))}",
            center_sub=disk['total_str'],
            size=114,
            theme_mode=self.theme_mode,
            bg_token='bg_card',
            ring_width=11
        )
        self.lbl_main_donut = ctk.CTkLabel(s_body, text="", image=donut_img, width=114, height=114, fg_color=card_bg)
        self.lbl_main_donut.pack(side="left", padx=(0, 14))
        self.after(110, lambda: FluidAnimator.animate_donut(
            self.lbl_main_donut, disk['pct'], center_sub=disk['total_str'],
            size=114, theme_mode=self.theme_mode, bg_token='bg_card', ring_width=11, duration_ms=380
        ))

        legend_col = tk.Frame(s_body, bg=card_bg)
        legend_col.pack(side="left", fill="y", pady=14)

        for dot_col, lbl_t, val_t, is_fvol in [
            (c('accent_violet'), "Kullanılan", disk['used_str'], False),
            (c('text_muted'), "Boş Alan", disk['free_str'], False),
            (c('info'), "Folders", init_size, True),
        ]:
            lr = tk.Frame(legend_col, bg=card_bg)
            lr.pack(anchor="w", pady=4)
            ctk.CTkLabel(lr, text="●", font=f(10), text_color=dot_col, fg_color=card_bg).pack(side="left", padx=(0, 6))
            ctk.CTkLabel(lr, text=lbl_t, font=f(11), text_color=c('text_secondary'), fg_color=card_bg, width=66, anchor="w").pack(side="left")
            v_lbl = ctk.CTkLabel(lr, text=val_t, font=f(11, "bold"), text_color=c('text_primary'), fg_color=card_bg)
            v_lbl.pack(side="left", padx=(4, 0))
            if is_fvol:
                self.lbl_folders_vol = v_lbl

        init_cat_vals = [float(x.get('size_bytes', 0)) for x in (seed_storage.get('categories', [])[:8] if seed_storage else [])]
        spark_img = GlassArtEngine.get_area_sparkline(init_cat_vals, width=215, height=96, theme_mode=self.theme_mode)
        self.lbl_sparkline = ctk.CTkLabel(s_body, text="", image=spark_img, fg_color=card_bg)
        self.lbl_sparkline.pack(side="right", anchor="s", pady=(10, 0))

        # --- SAĞ: HIZLI ERİŞİM (4 Renkli 3D Klasör Kartı + Hover Yükselme) ---
        quick_card = ctk.CTkFrame(
            mid_frame, fg_color=card_bg, corner_radius=14,
            border_width=1, border_color=c('border'), height=204
        )
        quick_card.grid(row=0, column=1, sticky="nsew", padx=(6, 2))
        quick_card.pack_propagate(False)
        FluidAnimator.bind_card_hover(quick_card, self.theme_mode)

        q_in = tk.Frame(quick_card, bg=card_bg)
        q_in.pack(fill="both", expand=True, padx=18, pady=14)

        q_hdr = tk.Frame(q_in, bg=card_bg)
        q_hdr.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(q_hdr, text="Hızlı Erişim", font=f(15, "bold"), text_color=c('text_primary'), fg_color=card_bg).pack(side="left")
        ctk.CTkButton(
            q_hdr, text="Tümünü Gör →", font=f(11, "bold"), fg_color="transparent",
            hover_color=c('bg_card_hover'), text_color=c('accent_light'),
            width=96, height=24, corner_radius=6,
            command=lambda: self.app.navigate_to('files')
        ).pack(side="right")

        tiles_grid = tk.Frame(q_in, bg=card_bg)
        tiles_grid.pack(fill="both", expand=True)
        for col_i in range(4):
            tiles_grid.grid_columnconfigure(col_i, weight=1, uniform="qa_tile")

        quick_tiles = [
            ("Belgeler", "#3B82F6", "qf_documents"),
            ("İndirilenler", "#10B981", "qf_downloads"),
            ("Masaüstü", "#F59E0B", "qf_desktop"),
            ("Resimler", "#8B5CF6", "qf_pictures"),
        ]
        for idx, (t_name, t_col, route_id) in enumerate(quick_tiles):
            tile = ctk.CTkFrame(
                tiles_grid, fg_color=c('bg_card_secondary'), corner_radius=12,
                border_width=1, border_color=c('border_subtle'), height=104
            )
            tile.grid(row=0, column=idx, sticky="nsew", padx=4)
            tile.pack_propagate(False)
            FluidAnimator.bind_card_hover(
                tile, self.theme_mode,
                normal_bg_token='bg_card_secondary', hover_bg_token='bg_card_hover',
                normal_border_token='border_subtle', hover_border_token='border_hover'
            )

            f_ic = GlassArtEngine.get_folder_tile_icon(t_col, size=44, theme_mode=self.theme_mode)
            lbl_ic = ctk.CTkLabel(tile, text="", image=f_ic, width=44, height=44)
            lbl_ic.pack(pady=(16, 6))
            FluidAnimator.bind_icon_lift(tile, lbl_ic, base_pady=(16, 6), lift_pady=(11, 11))

            lbl_tx = ctk.CTkLabel(tile, text=t_name, font=f(11, "bold"), text_color=c('text_primary'))
            lbl_tx.pack()

            for w in (tile, lbl_ic, lbl_tx):
                w.bind("<Button-1>", lambda _e, rid=route_id: self.app.navigate_to(rid))
                try:
                    w.configure(cursor="hand2")
                except Exception:
                    pass

        sub_qa = tk.Frame(q_in, bg=card_bg)
        sub_qa.pack(fill="x", pady=(8, 0))
        for s_icon, s_lbl, s_route in [
            ("music", "Müzikler", "qf_music"),
            ("media", "Videolar", "qf_videos"),
            ("image", "Medya", "media"),
            ("star", "Favoriler", "favorites"),
        ]:
            ctk.CTkButton(
                sub_qa, text=f" {s_lbl}",
                image=IconEngine.vector(s_icon, size=13, color=c('text_secondary')),
                compound="left",
                font=f(10, "bold"), height=26, corner_radius=7,
                fg_color=c('bg_card_secondary'), hover_color=c('bg_card_hover'),
                text_color=c('text_secondary'), border_width=1, border_color=c('border_subtle'),
                command=lambda r=s_route: self.app.navigate_to(r)
            ).pack(side="left", padx=(0, 6))

        # =====================================================================
        # 4. ALT BENTO SATIRI: SON DOSYALAR & AI ARAÇLARI
        # =====================================================================
        bot_frame = tk.Frame(self.scroll, bg=mica_bg)
        bot_frame.pack(fill="x", pady=(0, 8), padx=2)
        bot_frame.grid_columnconfigure(0, weight=11, uniform="bot_col")
        bot_frame.grid_columnconfigure(1, weight=10, uniform="bot_col")

        # --- SOL: SON DOSYALAR ---
        recent_card = ctk.CTkFrame(
            bot_frame, fg_color=card_bg, corner_radius=14,
            border_width=1, border_color=c('border')
        )
        recent_card.grid(row=0, column=0, sticky="nsew", padx=(2, 6))
        FluidAnimator.bind_card_hover(recent_card, self.theme_mode)

        r_in = tk.Frame(recent_card, bg=card_bg)
        r_in.pack(fill="both", expand=True, padx=18, pady=14)

        r_hdr = tk.Frame(r_in, bg=card_bg)
        r_hdr.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(r_hdr, text="Son Dosyalar", font=f(15, "bold"), text_color=c('text_primary'), fg_color=card_bg).pack(side="left")
        ctk.CTkButton(
            r_hdr, text="Tümünü Gör →", font=f(11, "bold"), fg_color="transparent",
            hover_color=c('bg_card_hover'), text_color=c('accent_light'),
            width=96, height=24, corner_radius=6,
            command=lambda: self.app.navigate_to('activity')
        ).pack(side="right")

        self.recent_container = tk.Frame(r_in, bg=card_bg)
        self.recent_container.pack(fill="both", expand=True)
        self._populate_recent_list(c)
        self._rendered_ledger_rev = SecurityBackupEngine.get_revision()

        # --- SAĞ: AI ARAÇLARI ---
        ai_card = ctk.CTkFrame(
            bot_frame, fg_color=card_bg, corner_radius=14,
            border_width=1, border_color=c('border')
        )
        ai_card.grid(row=0, column=1, sticky="nsew", padx=(6, 2))
        FluidAnimator.bind_card_hover(ai_card, self.theme_mode)

        a_in = tk.Frame(ai_card, bg=card_bg)
        a_in.pack(fill="both", expand=True, padx=18, pady=14)

        a_hdr = tk.Frame(a_in, bg=card_bg)
        a_hdr.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(
            a_hdr, text="  AI Araçları",
            image=IconEngine.vector('sparkles', size=17, color=c('accent_light')),
            compound="left",
            font=f(15, "bold"), text_color=c('text_primary'), fg_color=card_bg
        ).pack(side="left")
        ctk.CTkButton(
            a_hdr, text="Tüm Araçlar →", font=f(11, "bold"), fg_color="transparent",
            hover_color=c('bg_card_hover'), text_color=c('accent_light'),
            width=96, height=24, corner_radius=6,
            command=lambda: self.app.navigate_to('ai')
        ).pack(side="right")

        a_body = tk.Frame(a_in, bg=card_bg)
        a_body.pack(fill="both", expand=True)

        a_left = tk.Frame(a_body, bg=card_bg)
        a_left.pack(side="left", fill="both", expand=True, padx=(0, 10))

        self._create_ai_action_tile(
            a_left, "🧠", "#6366F1", "Dosya Analizi",
            "Dosyalarınızı yapay zekâ ile analiz et",
            lambda: self.app.navigate_to('ai'), c, f
        )
        self._create_ai_action_tile(
            a_left, "🧹", "#10B981", "Akıllı Sınıflandırma",
            "Klasörleri otomatik derli toplu ayır",
            lambda: self.app.navigate_to('deep_tidy'), c, f
        )
        self._create_ai_action_tile(
            a_left, "🧽", "#F59E0B", "Akıllı Temizlik Asistanı",
            "Büyük dosya, eski indirme ve kopyaları temizle",
            lambda: self.app.navigate_to('cleaner'), c, f
        )

        ai_art = GlassArtEngine.get_ai_tools_art(size=122, theme_mode=self.theme_mode)
        ctk.CTkLabel(a_body, text="", image=ai_art, width=122, height=122, fg_color=card_bg).pack(side="right", anchor="center", padx=(4, 2))

        # Arka plan doğrulama yüklemeleri
        if StorageAnalyzer._cache.get(target_base):
            self._rendered_storage_id = id(StorageAnalyzer._cache.get(target_base))
        elif not self._is_loading_stats:
            self._is_loading_stats = True
            threading.Thread(target=self._async_load_stats, args=(target_base,), daemon=True).start()

        threading.Thread(target=self._async_update_pending, daemon=True).start()

    def _create_kpi_card(self, parent, col, icon, orb_color, title, value, badge_txt, badge_color, c, f):
        card_bg = c('bg_card')
        card = ctk.CTkFrame(
            parent, fg_color=card_bg, corner_radius=14,
            border_width=1, border_color=c('border'), height=88
        )
        card.grid(row=0, column=col, sticky="nsew", padx=4)
        card.pack_propagate(False)
        FluidAnimator.bind_card_hover(card, self.theme_mode)

        inner = tk.Frame(card, bg=card_bg)
        inner.pack(fill="both", expand=True, padx=14, pady=14)

        orb = IconEngine.orb_emoji(icon, size=44, color_hex=orb_color, theme_mode=self.theme_mode)
        ctk.CTkLabel(inner, text="", image=orb, width=44, height=44, fg_color=card_bg).pack(side="left", padx=(0, 12))

        right = tk.Frame(inner, bg=card_bg)
        right.pack(side="left", fill="both", expand=True)

        ctk.CTkLabel(right, text=title, font=f(11), text_color=c('text_muted'), fg_color=card_bg, anchor="w").pack(anchor="w")

        val_row = tk.Frame(right, bg=card_bg)
        val_row.pack(fill="x", pady=(2, 0))

        val_lbl = ctk.CTkLabel(
            val_row, text=value,
            font=f(20, "bold", "Segoe UI Variable Display"),
            text_color=c('text_primary'),
            fg_color=card_bg
        )
        val_lbl.pack(side="left")

        badge_lbl = ctk.CTkLabel(
            val_row, text=badge_txt, font=f(10, "bold"), text_color=badge_color, fg_color=card_bg
        )
        badge_lbl.pack(side="right", padx=(4, 0))
        return val_lbl, badge_lbl

    def _create_ai_action_tile(self, parent, icon, orb_col, title, subtitle, cmd, c, f):
        tile_bg = c('bg_card_secondary')
        tile = ctk.CTkFrame(
            parent, fg_color=tile_bg, corner_radius=10,
            border_width=1, border_color=c('border_subtle'), height=52
        )
        tile.pack(fill="x", pady=3)
        tile.pack_propagate(False)
        FluidAnimator.bind_card_hover(
            tile, self.theme_mode,
            normal_bg_token='bg_card_secondary', hover_bg_token='bg_card_hover',
            normal_border_token='border_subtle', hover_border_token='border_hover'
        )

        inner = ctk.CTkFrame(tile, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=10, pady=7)

        orb = IconEngine.orb_emoji(icon, size=36, color_hex=orb_col, theme_mode=self.theme_mode)
        ic_lbl = ctk.CTkLabel(inner, text="", image=orb, width=36, height=36)
        ic_lbl.pack(side="left", padx=(0, 10))

        txt_box = ctk.CTkFrame(inner, fg_color="transparent")
        txt_box.pack(side="left", fill="both", expand=True)

        t1 = ctk.CTkLabel(txt_box, text=title, font=f(12, "bold"), text_color=c('text_primary'), anchor="w")
        t1.pack(anchor="w")
        t2 = ctk.CTkLabel(txt_box, text=subtitle, font=f(10), text_color=c('text_muted'), anchor="w")
        t2.pack(anchor="w")

        for w in (tile, inner, ic_lbl, txt_box, t1, t2):
            w.bind("<Button-1>", lambda _e, fn=cmd: fn())
            try:
                w.configure(cursor="hand2")
            except Exception:
                pass

    def _get_recent_items(self) -> list:
        logs = SecurityBackupEngine.get_history(limit=5, active_only=True)
        items = []
        for entry in logs:
            tp = entry.get('target_path', '')
            if tp and os.path.exists(tp):
                items.append({
                    'name': entry.get('file_name') or os.path.basename(tp),
                    'path': tp,
                    'sub': f"{entry.get('category', 'Folders')}  •  {str(entry.get('timestamp', ''))[-8:]}"
                })
        if len(items) >= 4:
            return items[:4]

        seen = {os.path.normcase(x['path']) for x in items}
        fallback = []
        for scan_dir in [self.app.cfg.get('target', ''), DEFAULT_DESKTOP]:
            if not scan_dir or not os.path.isdir(scan_dir):
                continue
            try:
                with os.scandir(scan_dir) as it:
                    for e in it:
                        if e.is_file(follow_symlinks=False) and not e.name.startswith('.'):
                            nc = os.path.normcase(e.path)
                            if nc in seen:
                                continue
                            st = e.stat(follow_symlinks=False)
                            fallback.append((st.st_mtime, e.name, e.path, os.path.basename(scan_dir)))
            except Exception:
                pass
        fallback.sort(reverse=True)
        for mt, nm, pth, parent_nm in fallback:
            if len(items) >= 4:
                break
            items.append({
                'name': nm,
                'path': pth,
                'sub': f"{parent_nm}  •  {datetime.fromtimestamp(mt).strftime('%d.%m %H:%M')}"
            })
        return items

    def _populate_recent_list(self, c):
        f = FluentTheme.font
        card_bg = c('bg_card')
        for w in self.recent_container.winfo_children():
            w.destroy()

        items = self._get_recent_items()
        if not items:
            ctk.CTkLabel(
                self.recent_container,
                text="✨ Henüz son dosya kaydı bulunmuyor.\nYeni dosyalar düzenlendiğinde burada canlı listelenir.",
                font=f(12),
                text_color=c('text_muted'),
                fg_color=card_bg,
                justify="center"
            ).pack(pady=32)
            return

        for item in items:
            fname = item['name']
            badge_txt, _, badge_fg, badge_bg = FluentTheme.file_badge_style(fname, self.theme_mode)

            row = ctk.CTkFrame(
                self.recent_container,
                fg_color=c('bg_card_secondary'),
                corner_radius=10,
                border_width=1,
                border_color=c('border_subtle'),
                height=48
            )
            row.pack(fill="x", pady=3)
            row.pack_propagate(False)
            FluidAnimator.bind_card_hover(
                row, self.theme_mode,
                normal_bg_token='bg_card_secondary', hover_bg_token='bg_card_hover',
                normal_border_token='border_subtle', hover_border_token='border_hover'
            )

            ctk.CTkLabel(
                row, text=badge_txt, font=f(9, "bold"),
                text_color=badge_fg, fg_color=badge_bg,
                corner_radius=7, width=38, height=32
            ).pack(side="left", padx=(10, 10), pady=8)

            txt_col = ctk.CTkFrame(row, fg_color="transparent")
            txt_col.pack(side="left", fill="both", expand=True, pady=6)

            disp_name = fname if len(fname) <= 30 else fname[:27] + "..."
            ctk.CTkLabel(txt_col, text=disp_name, font=f(12, "bold"), text_color=c('text_primary'), anchor="w").pack(anchor="w")
            ctk.CTkLabel(txt_col, text=item['sub'], font=f(10), text_color=c('text_muted'), anchor="w").pack(anchor="w")

            btn_more = ctk.CTkButton(
                row, text="⋯", width=28, height=28, corner_radius=6,
                font=f(14, "bold"), fg_color="transparent",
                hover_color=c('bg_card'), text_color=c('text_muted'),
                command=lambda p=item['path'], r_w=row: self._open_row_menu(r_w, p)
            )
            btn_more.pack(side="right", padx=(2, 8))

            btn_ql = ctk.CTkButton(
                row, text="", image=IconEngine.vector('eye', size=15, color=c('text_secondary')),
                width=28, height=28, corner_radius=6,
                fg_color="transparent",
                hover_color=c('bg_card'),
                command=lambda p=item['path']: QuickLookDrawer.toggle(
                    self.app, p, on_refresh=lambda: self._populate_recent_list(c)
                )
            )
            btn_ql.pack(side="right", padx=2)

            FluentContextMenu.bind_to_widget(
                row, item['path'], self.app,
                on_refresh=lambda: self._populate_recent_list(c),
                normal_bg_token='bg_card_secondary',
                normal_border_token='border_subtle'
            )

    def _open_row_menu(self, anchor_widget, path):
        class _ClickPos:
            def __init__(self, w):
                self.x_root = w.winfo_rootx() + w.winfo_width() - 30
                self.y_root = w.winfo_rooty() + w.winfo_height()
        FluentContextMenu.show(
            _ClickPos(anchor_widget), path, self.app,
            on_refresh=lambda: self._populate_recent_list(lambda t: FluentTheme.c(t, self.theme_mode))
        )
