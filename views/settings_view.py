"""
Settings & 10-Theme Visual Studio (V2.2)
Features:
- Visual 10-theme swatch card picker (9 solid opaque themes + 1 optional Windows 11 Glass theme)
- Live instant theme switching with zero transparency on solid themes
- Animation & Accessibility preferences, Windows Startup, Desktop Baseline Protection,
  and complete Keyboard Shortcuts reference
"""

import tkinter as tk
import customtkinter as ctk
from tkinter import messagebox
from theme import FluentTheme
from glass_engine import GlassArtEngine
from icon_engine import IconEngine
from config import save_config, set_startup, refresh_desktop_baseline
from animation import FluidAnimator


class SettingsView(ctk.CTkFrame):
    def __init__(self, master, app_controller):
        super().__init__(master, fg_color="transparent")
        self.app = app_controller
        self.theme_mode = self.app.theme_mode

        self._build_ui()

    def update_theme(self, theme_mode):
        self.theme_mode = theme_mode
        for widget in self.winfo_children():
            widget.destroy()
        self._build_ui()

    def _build_ui(self):
        c = lambda token: FluentTheme.c(token, self.theme_mode)
        f = FluentTheme.font
        cur_tid = FluentTheme.normalize_theme_id(self.theme_mode)

        # Üst Başlık Kartı
        top_card = ctk.CTkFrame(
            self, fg_color=c('bg_card'), corner_radius=14,
            border_width=1, border_color=c('border')
        )
        top_card.pack(fill="x", padx=12, pady=(6, 10))

        top_inner = ctk.CTkFrame(top_card, fg_color="transparent")
        top_inner.pack(fill="x", padx=18, pady=14)

        orb = IconEngine.orb_emoji("🎨", size=40, color_hex=c('accent'), theme_mode=self.theme_mode)
        ctk.CTkLabel(top_inner, text="", image=orb, width=40, height=40).pack(side="left", padx=(0, 12))

        title_col = ctk.CTkFrame(top_inner, fg_color="transparent")
        title_col.pack(side="left")

        ctk.CTkLabel(
            title_col,
            text="Ayarlar & 10 Temalı Görünüm Stüdyosu",
            font=f(21, "bold", "Segoe UI Variable Display"),
            text_color=c('text_primary')
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_col,
            text="9 tam katı (saydam olmayan) tema + 1 opsiyonel Windows 11 Cam teması, hız ve güvenlik tercihleri",
            font=f(12),
            text_color=c('text_secondary')
        ).pack(anchor="w")

        scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=c('bg_mica'),
            scrollbar_button_color=c('border'),
            scrollbar_button_hover_color=c('accent')
        )
        scroll.pack(fill="both", expand=True, padx=12, pady=(0, 8))
        try:
            scroll._parent_canvas.configure(yscrollincrement=12)
        except Exception:
            pass

        # ======================================================================
        # 1. KART: 10 TEMALI GÖRSEL TEMA GALERİSİ
        # ======================================================================
        theme_card = ctk.CTkFrame(scroll, fg_color=c('bg_card'), corner_radius=14, border_width=1, border_color=c('border'))
        theme_card.pack(fill="x", pady=6, padx=4)

        inner_t = ctk.CTkFrame(theme_card, fg_color="transparent")
        inner_t.pack(fill="x", padx=18, pady=16)

        t_hdr = ctk.CTkFrame(inner_t, fg_color="transparent")
        t_hdr.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(
            t_hdr,
            text="🎨 Arayüz Temaları (Tek Tıkla Anında Değiştir)",
            font=f(15, "bold"),
            text_color=c('text_primary')
        ).pack(side="left")

        active_meta = FluentTheme.get_theme_meta(cur_tid)
        ctk.CTkLabel(
            t_hdr,
            text=f"Aktif: {active_meta['icon']} {active_meta['name']}",
            font=f(11, "bold"),
            text_color=c('accent_light'),
            fg_color=c('accent_bg'),
            corner_radius=6,
            padx=10,
            pady=3
        ).pack(side="right")

        grid_box = ctk.CTkFrame(inner_t, fg_color="transparent")
        grid_box.pack(fill="x")
        grid_box.grid_columnconfigure((0, 1), weight=1, uniform="theme_col")

        for idx, meta in enumerate(FluentTheme.list_themes()):
            tid = meta['id']
            is_sel = (tid == cur_tid)
            sw_bg, sw_card, sw_acc = meta['swatches']
            tile_bg = c('bg_card_active') if is_sel else c('bg_card_secondary')

            card = ctk.CTkFrame(
                grid_box,
                fg_color=tile_bg,
                corner_radius=11,
                border_width=2 if is_sel else 1,
                border_color=c('accent') if is_sel else c('border_subtle'),
                height=72
            )
            card.grid(row=idx // 2, column=idx % 2, sticky="nsew", padx=5, pady=5)
            card.pack_propagate(False)

            row_in = tk.Frame(card, bg=tile_bg)
            row_in.pack(fill="both", expand=True, padx=12, pady=10)

            # 3'lü renk paleti önizleme noktaları (hafif tk.Frame — 30x daha hızlı soğuk açılış!)
            swatch_box = tk.Frame(row_in, bg=tile_bg)
            swatch_box.pack(side="left", padx=(0, 10))
            for sw_hex in (sw_bg, sw_card, sw_acc):
                dot = tk.Frame(swatch_box, width=16, height=16, bg=sw_hex, highlightthickness=1, highlightbackground=c('border'))
                dot.pack_propagate(False)
                dot.pack(side="left", padx=2)

            text_col = tk.Frame(row_in, bg=tile_bg)
            text_col.pack(side="left", fill="both", expand=True)

            name_r = tk.Frame(text_col, bg=tile_bg)
            name_r.pack(anchor="w", fill="x")

            ctk.CTkLabel(
                name_r,
                text=f"{meta['icon']} {meta['name']}",
                font=f(12, "bold"),
                text_color=c('text_primary'),
                fg_color=tile_bg
            ).pack(side="left")

            mode_badge = "Cam" if meta['is_glass'] else ("Açık" if not meta['is_dark'] else "Katı")
            ctk.CTkLabel(
                name_r,
                text=mode_badge,
                font=f(9, "bold"),
                text_color=c('accent_light'),
                fg_color=c('bg_card'),
                corner_radius=4,
                padx=5,
                pady=1
            ).pack(side="left", padx=(6, 0))

            ctk.CTkLabel(
                text_col,
                text=meta['desc'],
                font=f(10),
                text_color=c('text_secondary'),
                fg_color=tile_bg,
                anchor="w"
            ).pack(anchor="w", pady=(2, 0))

            ctk.CTkButton(
                row_in,
                text="✓ Aktif" if is_sel else "Seç",
                width=64,
                height=28,
                corner_radius=7,
                font=f(11, "bold"),
                fg_color=c('accent') if is_sel else c('bg_card'),
                hover_color=c('accent_hover'),
                text_color="#FFFFFF" if is_sel else c('text_primary'),
                border_width=0 if is_sel else 1,
                border_color=c('border'),
                command=lambda t=tid: self.app.change_theme(t)
            ).pack(side="right", padx=(6, 0))

        # Opsiyonel Cam Şeffaflığı Kaydırıcısı (Yalnızca 'glass' temasında aktif)
        row_op = ctk.CTkFrame(inner_t, fg_color="transparent")
        row_op.pack(fill="x", pady=(10, 0))

        cur_op = float(self.app.cfg.get('glass_opacity', 0.95))
        is_glass_now = FluentTheme.is_glass(cur_tid)
        op_txt = (
            f"💎 Windows 11 Cam Çerçeve Opaklığı: %{int(round(cur_op * 100))}"
            if is_glass_now else
            "🛡️ Seçili tema %100 katıdır (Cam efekti için 'Windows 11 Glass' temasını seçebilirsiniz)"
        )
        self.lbl_op_val = ctk.CTkLabel(row_op, text=op_txt, font=f(11, "bold"), text_color=c('accent_light') if is_glass_now else c('text_muted'))
        self.lbl_op_val.pack(side="left")

        if is_glass_now:
            self.op_slider = ctk.CTkSlider(
                row_op, from_=0.85, to=1.00, number_of_steps=15, width=210,
                progress_color=c('accent'), button_color=c('accent_light'),
                button_hover_color=c('accent_hover'), command=self._on_opacity_slider
            )
            self.op_slider.set(cur_op)
            self.op_slider.pack(side="right")

        # ======================================================================
        # 1.5 KART: YAZI TİPİ (TİPOGRAFİ) STÜDYOSU
        # ======================================================================
        font_card = ctk.CTkFrame(scroll, fg_color=c('bg_card'), corner_radius=14, border_width=1, border_color=c('border'))
        font_card.pack(fill="x", pady=6, padx=4)

        inner_f = ctk.CTkFrame(font_card, fg_color="transparent")
        inner_f.pack(fill="x", padx=18, pady=16)

        f_hdr = ctk.CTkFrame(inner_f, fg_color="transparent")
        f_hdr.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(
            f_hdr,
            text="🔤 Yazı Tipi (Tipografi) Seçici",
            font=f(15, "bold"),
            text_color=c('text_primary')
        ).pack(side="left")

        cur_fp = FluentTheme.get_font_preset()
        cur_fmeta = FluentTheme.FONT_PRESETS.get(cur_fp, FluentTheme.FONT_PRESETS['jakarta_inter'])
        ctk.CTkLabel(
            f_hdr,
            text=f"Aktif: {cur_fmeta['name']}",
            font=f(11, "bold"),
            text_color=c('accent_light'),
            fg_color=c('accent_bg'),
            corner_radius=6,
            padx=10,
            pady=3
        ).pack(side="right")

        f_grid = ctk.CTkFrame(inner_f, fg_color="transparent")
        f_grid.pack(fill="x")
        f_grid.grid_columnconfigure((0, 1), weight=1, uniform="font_col")

        for idx, fmeta in enumerate(FluentTheme.list_font_presets()):
            fid = fmeta['id']
            is_fsel = (fid == cur_fp)
            ftile_bg = c('bg_card_active') if is_fsel else c('bg_card_secondary')
            fc = ctk.CTkFrame(
                f_grid,
                fg_color=ftile_bg,
                corner_radius=11,
                border_width=2 if is_fsel else 1,
                border_color=c('accent') if is_fsel else c('border_subtle'),
                height=68
            )
            fc.grid(row=idx // 2, column=idx % 2, sticky="nsew", padx=5, pady=4)
            fc.pack_propagate(False)

            fin = tk.Frame(fc, bg=ftile_bg)
            fin.pack(fill="both", expand=True, padx=12, pady=9)

            ftxt = tk.Frame(fin, bg=ftile_bg)
            ftxt.pack(side="left", fill="both", expand=True)

            fn_r = tk.Frame(ftxt, bg=ftile_bg)
            fn_r.pack(anchor="w", fill="x")

            ctk.CTkLabel(
                fn_r,
                text=fmeta['name'],
                font=f(13, "bold", fmeta['display']),
                text_color=c('text_primary'),
                fg_color=ftile_bg
            ).pack(side="left")

            ctk.CTkLabel(
                fn_r,
                text=fmeta['badge'],
                font=f(9, "bold"),
                text_color=c('accent_light'),
                fg_color=c('bg_card'),
                corner_radius=4,
                padx=5,
                pady=1
            ).pack(side="left", padx=(6, 0))

            ctk.CTkLabel(
                ftxt,
                text="Merhaba! ğşüöçİı  •  12.8K  •  428 GB",
                font=f(10, "normal", fmeta['body']),
                text_color=c('text_secondary'),
                fg_color=ftile_bg,
                anchor="w"
            ).pack(anchor="w", pady=(2, 0))

            ctk.CTkButton(
                fin,
                text="✓ Aktif" if is_fsel else "Seç",
                width=64,
                height=28,
                corner_radius=7,
                font=f(11, "bold"),
                fg_color=c('accent') if is_fsel else c('bg_card'),
                hover_color=c('accent_hover'),
                text_color="#FFFFFF" if is_fsel else c('text_primary'),
                border_width=0 if is_fsel else 1,
                border_color=c('border'),
                command=lambda fp=fid: self.app.change_font_preset(fp)
            ).pack(side="right", padx=(6, 0))

        # ======================================================================
        # 2. KART: ANİMASYON VE HIZ TERCİHLERİ
        # ======================================================================
        motion_card = ctk.CTkFrame(scroll, fg_color=c('bg_card'), corner_radius=14, border_width=1, border_color=c('border'))
        motion_card.pack(fill="x", pady=6, padx=4)

        inner_m = ctk.CTkFrame(motion_card, fg_color="transparent")
        inner_m.pack(fill="x", padx=18, pady=16)

        ctk.CTkLabel(inner_m, text="⚡ Animasyon ve Hız Tercihleri", font=f(15, "bold"), text_color=c('text_primary')).pack(anchor="w", pady=(0, 8))

        row_anim = ctk.CTkFrame(inner_m, fg_color="transparent")
        row_anim.pack(fill="x", pady=4)

        anim_text_box = ctk.CTkFrame(row_anim, fg_color="transparent")
        anim_text_box.pack(side="left")
        ctk.CTkLabel(anim_text_box, text="Arayüz Animasyon Düzeyi", font=f(13, "bold"), text_color=c('text_primary')).pack(anchor="w")
        ctk.CTkLabel(anim_text_box, text="Maksimum hız için 'Azaltılmış' veya 'Devre Dışı' seçeneğini kullanabilirsiniz.", font=f(11), text_color=c('text_secondary')).pack(anchor="w")

        self.anim_menu = ctk.CTkOptionMenu(
            row_anim,
            values=["Tam Animasyonlar (Full)", "Azaltılmış Animasyonlar (Reduced)", "Devre Dışı (Disabled)"],
            width=235, height=32, corner_radius=8,
            fg_color=c('bg_card_secondary'), button_color=c('accent'),
            button_hover_color=c('accent_hover'), text_color=c('text_primary'),
            command=self._on_animation_mode_change
        )
        self.anim_menu.pack(side="right")

        cur_anim = self.app.cfg.get('animation_mode', 'full')
        if cur_anim == 'reduced':
            self.anim_menu.set("Azaltılmış Animasyonlar (Reduced)")
        elif cur_anim == 'disabled':
            self.anim_menu.set("Devre Dışı (Disabled)")
        else:
            self.anim_menu.set("Tam Animasyonlar (Full)")

        self.sw_sys_motion = ctk.CTkSwitch(
            inner_m, text="Windows 'Azaltılmış Hareket' (Accessibility) ayarını otomatik izle",
            font=f(12), progress_color=c('accent'), command=self._on_sys_motion_toggle
        )
        self.sw_sys_motion.pack(anchor="w", pady=(8, 2))
        if self.app.cfg.get('respect_system_motion', True):
            self.sw_sys_motion.select()

        # ======================================================================
        # 3. KART: SİSTEM VE OTOMASYON
        # ======================================================================
        sys_card = ctk.CTkFrame(scroll, fg_color=c('bg_card'), corner_radius=14, border_width=1, border_color=c('border'))
        sys_card.pack(fill="x", pady=6, padx=4)

        inner_s = ctk.CTkFrame(sys_card, fg_color="transparent")
        inner_s.pack(fill="x", padx=18, pady=16)

        ctk.CTkLabel(inner_s, text="🚀 Sistem Entegrasyonu ve Otomasyon Davranışı", font=f(15, "bold"), text_color=c('text_primary')).pack(anchor="w", pady=(0, 8))

        self.sw_startup = ctk.CTkSwitch(inner_s, text="Windows Başlangıcında Otomatik Çalıştır (Arka Planda)", font=f(13), progress_color=c('accent'), command=self._on_startup_toggle)
        self.sw_startup.pack(anchor="w", pady=5)
        if self.app.cfg.get('run_on_startup', False):
            self.sw_startup.select()

        self.sw_notif = ctk.CTkSwitch(inner_s, text="Uygulama İçi Akıllı Bildirimleri (Toast) Göster", font=f(13), progress_color=c('accent'), command=self._on_notif_toggle)
        self.sw_notif.pack(anchor="w", pady=5)
        if self.app.cfg.get('notifications', True):
            self.sw_notif.select()

        self.sw_new_cat = ctk.CTkSwitch(inner_s, text="AI Motorunun Alt Klasörleri Otomatik Oluşturmasına İzin Ver", font=f(13), progress_color=c('accent'), command=self._on_new_cat_toggle)
        self.sw_new_cat.pack(anchor="w", pady=5)
        if self.app.cfg.get('allow_new_categories', True):
            self.sw_new_cat.select()

        # ======================================================================
        # 4. KART: MASAÜSTÜ KORUMA KALKANI
        # ======================================================================
        base_card = ctk.CTkFrame(scroll, fg_color=c('bg_card'), corner_radius=14, border_width=1, border_color=c('border'))
        base_card.pack(fill="x", pady=6, padx=4)

        inner_b = ctk.CTkFrame(base_card, fg_color="transparent")
        inner_b.pack(fill="x", padx=18, pady=16)

        left_b = ctk.CTkFrame(inner_b, fg_color="transparent")
        left_b.pack(side="left")

        ctk.CTkLabel(left_b, text="🛡️ Masaüstü Koruma Kalkanını Güncelle", font=f(14, "bold"), text_color=c('text_primary')).pack(anchor="w")

        baseline_cnt = len(self.app.cfg.get('desktop_baseline', []))
        self.lbl_base_info = ctk.CTkLabel(
            left_b,
            text=f"Şu an masaüstünüzdeki {baseline_cnt} mevcut dosya/klasör taşınmaya karşı kilitlidir.",
            font=f(12), text_color=c('text_secondary')
        )
        self.lbl_base_info.pack(anchor="w")

        ctk.CTkButton(
            inner_b, text="Şu Anki Masaüstünü Koru", font=f(12, "bold"),
            fg_color=c('accent'), hover_color=c('accent_hover'), text_color="#FFFFFF",
            height=34, corner_radius=8, command=self._refresh_baseline
        ).pack(side="right")

        # ======================================================================
        # 5. KART: KLAVYE KISAYOLLARI
        # ======================================================================
        kb_card = ctk.CTkFrame(scroll, fg_color=c('bg_card'), corner_radius=14, border_width=1, border_color=c('border'))
        kb_card.pack(fill="x", pady=6, padx=4)

        inner_kb = ctk.CTkFrame(kb_card, fg_color="transparent")
        inner_kb.pack(fill="x", padx=18, pady=14)

        ctk.CTkLabel(inner_kb, text="⌨️ Klavye Kısayolları ve Hızlı Etkileşim", font=f(14, "bold"), text_color=c('text_primary')).pack(anchor="w", pady=(0, 8))

        shortcuts = [
            ("Çift Tık", "Herhangi bir dosya veya klasör satırını doğrudan açar"),
            ("Ctrl + Tık", "Birden fazla dosya/klasör seçerek altta Toplu İşlem Çubuğunu açar"),
            ("F2", "Seçili dosya veya klasörü anında yeniden adlandırır"),
            ("Delete", "Seçili öğeleri güvenli şekilde Geri Dönüşüm Kutusu'na taşır"),
            ("Shift + Del", "Seçili öğeler için onaylı Kalıcı Silme penceresini açar"),
            ("Ctrl + Z", "Son yapılan organizasyonu veya Derli Toplu işlemini tek tıkla geri alır"),
            ("Ctrl + K", "Hızlı Komut Paletini (Command Palette) açar / kapatır"),
            ("Ctrl + F", "Üst bardaki genel arama kutusuna odaklanır"),
            ("F5", "Aktif sayfanın verilerini ve önbelleğini anında yeniler"),
            ("Sağ Tık", "Dosya/klasör üzerinde tam bağlam menüsünü ve 'Derli Toplu Yap'ı açar")
        ]
        for key_combo, desc in shortcuts:
            r = ctk.CTkFrame(inner_kb, fg_color="transparent")
            r.pack(fill="x", pady=2)
            ctk.CTkLabel(
                r, text=key_combo, font=f(11, "bold"), text_color=c('accent_light'),
                fg_color=c('bg_card_secondary'), corner_radius=5, width=96, padx=6, pady=2
            ).pack(side="left", padx=(0, 10))
            ctk.CTkLabel(r, text=desc, font=f(12), text_color=c('text_secondary')).pack(side="left")

    def _on_opacity_slider(self, val):
        pct = int(round(float(val) * 100))
        self.lbl_op_val.configure(text=f"💎 Windows 11 Cam Çerçeve Opaklığı: %{pct}")
        self.app.set_glass_opacity(val)

    def _on_animation_mode_change(self, val):
        if "Azaltılmış" in val:
            mode = 'reduced'
        elif "Devre Dışı" in val:
            mode = 'disabled'
        else:
            mode = 'full'
        self.app.cfg['animation_mode'] = mode
        save_config(self.app.cfg)
        FluidAnimator.set_animation_mode(mode)
        FluidAnimator.show_toast(
            self.app, "Animasyon Tercihi Güncellendi", f"Etkin mod: {val}",
            theme_mode=self.theme_mode, duration_ms=2200, level='success'
        )

    def _on_sys_motion_toggle(self):
        self.app.cfg['respect_system_motion'] = bool(self.sw_sys_motion.get())
        save_config(self.app.cfg)
        FluidAnimator.set_animation_mode(None)

    def _on_startup_toggle(self):
        en = bool(self.sw_startup.get())
        if set_startup(en):
            self.app.cfg['run_on_startup'] = en
            save_config(self.app.cfg)

    def _on_notif_toggle(self):
        self.app.cfg['notifications'] = bool(self.sw_notif.get())
        save_config(self.app.cfg)

    def _on_new_cat_toggle(self):
        self.app.cfg['allow_new_categories'] = bool(self.sw_new_cat.get())
        save_config(self.app.cfg)

    def _refresh_baseline(self):
        cnt = refresh_desktop_baseline(self.app.cfg)
        self.lbl_base_info.configure(text=f"Şu an masaüstünüzdeki {cnt} mevcut dosya/klasör taşınmaya karşı kilitlidir.")
        messagebox.showinfo("Güncellendi", f"Masaüstünüzdeki mevcut {cnt} öğe koruma listesine kaydedildi.")
