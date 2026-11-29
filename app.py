"""
Smart File Organizer v2.2.0 — Modern Obsidian & Multi-Theme Edition
Windows 11 Fluent Design + SQLite FTS5 Turbo Index + Deep Tidy + AI File Intelligence
Main Application Shell, Glass Compositor Integration, View Cache,
Command Palette, Notification Center, System Tray, and Single-Instance IPC.
"""

import os
import sys
import shutil
import socket
import ctypes
import threading

if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

import customtkinter as ctk
from PIL import Image, ImageDraw
import pystray

try:
    import windnd
    HAS_WINDND = True
except ImportError:
    HAS_WINDND = False

from config import (
    load_config,
    save_config,
    APP_VERSION,
    DEFAULT_DESKTOP,
    DEFAULT_DOWNLOADS,
    DEFAULT_DOCUMENTS,
    DEFAULT_PICTURES,
    DEFAULT_MUSIC,
    DEFAULT_VIDEOS
)
from theme import FluentTheme
from glass_engine import WindowsGlassCompositor, GlassArtEngine
from icon_engine import IconEngine
from watcher import BackgroundWatcher
from organizer import organize_file
from storage_analyzer import StorageAnalyzer
from animation import FluidAnimator, UIBridge
from thumbnail_engine import ThumbnailEngine, AsyncThumbnailLoader
from command_palette import CommandPalette
from notification_center import NotificationCenter, FluentContextMenu
from file_ops import FileOperationManager, SelectionManager
from security_backup import SecurityBackupEngine
from fast_index import FastIndex

# Sayfa Görünümleri (Views)
from views.home_view import HomeView
from views.my_files_view import MyFilesView
from views.ai_intelligence_view import AIIntelligenceView
from views.search_view import SemanticSearchView
from views.smart_org_view import SmartOrgView
from views.automation_view import AutomationView
from views.duplicate_view import DuplicateView
from views.storage_view import StorageView
from views.activity_view import ActivityView
from views.security_view import SecurityBackupView
from views.settings_view import SettingsView
from views.media_view import MediaGalleryView
from views.quick_folder_view import QuickFolderView
from views.deep_tidy_view import DeepTidyView
from views.favorites_view import FavoritesView
from views.cleaner_view import SmartCleanerView
from quick_look import QuickLookDrawer
from drop_zone import SmartDropZoneOverlay

SINGLE_INSTANCE_PORT = 49285

PAGE_TITLES = {
    'home': 'ANA SAYFA',
    'files': 'DOSYALARIM › FOLDERS',
    'media': 'DOSYALARIM › MEDYA GALERİSİ',
    'deep_tidy': 'DÜZENLEYİCİ › DERLİ TOPLU YAP',
    'ai': 'AI & ARAMA › DOSYA ZEKÂSI',
    'search': 'AI & ARAMA › AKILLI ARAMA',
    'smart_org': 'DÜZENLEYİCİ › HIZLI DÜZENLE',
    'automation': 'DÜZENLEYİCİ › OTOMASYON',
    'duplicates': 'TEMİZLİK › KOPYA YÖNETİCİSİ',
    'storage': 'TEMİZLİK & DİSK › DEPOLAMA ANALİZİ',
    'cleaner': 'TEMİZLİK & DİSK › AKILLI TEMİZLİK',
    'favorites': 'FAVORİLER & GEÇMİŞ › FAVORİLER',
    'activity': 'FAVORİLER & GEÇMİŞ › AKTİVİTE',
    'security': 'FAVORİLER & GEÇMİŞ › GÜVENLİK & UNDO',
    'settings': 'AYARLAR & TEMALAR',
    'qf_desktop': 'DOSYALARIM › MASAÜSTÜ 📌',
    'qf_downloads': 'DOSYALARIM › İNDİRİLENLER 📌',
    'qf_documents': 'DOSYALARIM › BELGELER 📌',
    'qf_pictures': 'DOSYALARIM › RESİMLER 📌',
    'qf_music': 'DOSYALARIM › MÜZİKLER 📌',
    'qf_videos': 'DOSYALARIM › VİDEOLAR 📌',
}

# 7 Sade Sol Menü Grubunun Alt Sekme Eşlemesi (Vektör ikonlu, sıfır kaba metin emojisi)
HUB_GROUPS = {
    'deep_tidy': [
        ('deep_tidy', 'Derli Toplu Yap', 'tidy'),
        ('smart_org', 'Hızlı Düzenle', 'sparkles'),
        ('automation', 'Otomasyon', 'bolt'),
    ],
    'files': [
        ('files', 'Folders', 'folder'),
        ('qf_desktop', 'Masaüstü', 'desktop'),
        ('qf_downloads', 'İndirilenler', 'download'),
        ('qf_documents', 'Belgeler', 'doc'),
        ('qf_pictures', 'Resimler', 'image'),
        ('qf_music', 'Müzikler', 'music'),
        ('qf_videos', 'Videolar', 'media'),
        ('media', 'Medya', 'media'),
    ],
    'ai': [
        ('ai', 'AI Dosya Zekâsı', 'sparkles'),
        ('search', 'Akıllı Arama', 'search'),
        ('duplicates', 'Kopya Yönetici', 'copy'),
    ],
    'cleaner': [
        ('cleaner', 'Akıllı Temizlik', 'cleaner'),
        ('storage', 'Depolama Analizi', 'chart'),
        ('duplicates', 'Kopya Yönetici', 'copy'),
    ],
    'favorites': [
        ('favorites', 'Favoriler & Etiketler', 'star'),
        ('security', 'Güvenlik & Undo', 'shield'),
        ('activity', 'Aktivite Geçmişi', 'clock'),
    ],
}

SIDEBAR_ICONS = {
    'home': 'home',
    'deep_tidy': 'tidy',
    'files': 'folder',
    'ai': 'sparkles',
    'cleaner': 'cleaner',
    'favorites': 'star',
    'settings': 'settings',
}

ROUTE_TO_SIDEBAR = {
    'home': 'home',
    'deep_tidy': 'deep_tidy', 'smart_org': 'deep_tidy', 'automation': 'deep_tidy',
    'files': 'files', 'media': 'files',
    'qf_desktop': 'files', 'qf_downloads': 'files', 'qf_documents': 'files',
    'qf_pictures': 'files', 'qf_music': 'files', 'qf_videos': 'files',
    'ai': 'ai', 'search': 'ai',
    'cleaner': 'cleaner', 'storage': 'cleaner', 'duplicates': 'cleaner',
    'favorites': 'favorites', 'security': 'favorites', 'activity': 'favorites',
    'settings': 'settings',
}


def notify_existing_instance() -> bool:
    """Halihazırda arka planda çalışan bir örnek varsa ona 'SHOW_WINDOW' sinyali gönderir."""
    try:
        with socket.create_connection(("127.0.0.1", SINGLE_INSTANCE_PORT), timeout=0.6) as s:
            s.sendall(b"SHOW_WINDOW")
            resp = s.recv(16)
            if resp == b"ACK":
                return True
    except Exception:
        pass
    return False


class SmartFileOrganizerApp(ctk.CTk):
    def __init__(self, start_minimized=False):
        # Windows 11 görev çubuğu kimliğini (AppUserModelID) pencere oluşmadan önce ayarla
        WindowsGlassCompositor.set_app_user_model_id("Venarus.SmartFileOrganizer.2.2")
        super().__init__()
        # Açılışta siyah/yarım çizilmiş pencere titremesini tamamen engellemek için inşa bitene kadar gizle
        try:
            self.withdraw()
        except Exception:
            pass

        # Yapılandırmayı, temayı ve gömülü tipografi fontlarını (Plus Jakarta Sans + Inter) yükle
        FluentTheme.register_bundled_fonts()
        self.cfg = load_config()
        self.theme_mode = self._resolve_theme(self.cfg.get('theme', 'obsidian'))
        FluentTheme.set_font_preset(self.cfg.get('font_preset', 'jakarta_inter'))
        FluentTheme.apply_appearance(self.theme_mode)
        GlassArtEngine.prewarm_async(self.theme_mode)

        # Pencere Ayarları ve Resmi Uygulama İkonu
        self.title(f"Smart File Organizer v{APP_VERSION}")
        self.geometry("1320x820")
        self.minsize(1060, 680)
        self._bulk_bar = None
        self._active_hub_id = None
        self._active_sidebar_id = None
        self._sub_nav_buttons = {}
        self._last_dark_theme = self.theme_mode if not FluentTheme.is_light(self.theme_mode) else 'obsidian'
        self._last_light_theme = self.theme_mode if FluentTheme.is_light(self.theme_mode) else 'paper'
        WindowsGlassCompositor.apply_window_icon(self)

        # Windows 11 DWM Başlık Çubuğu, İkon ve Cam Entegrasyonu
        self._apply_windows_11_dwm()

        # Thread-Safe UI Köprüsünü Başlat
        UIBridge.start(self)

        # Navigasyon ve Görünüm Önbelleği
        self.nav_buttons = {}
        self.nav_indicators = {}
        self.section_frames = {}
        self.section_chevrons = {}
        self.section_collapsed = {}
        self.current_page_id = None
        self.current_view = None
        self._view_cache = {}
        self._pinned_icons = {}

        # Arka Plan İzleyiciyi Başlat
        self.watcher = BackgroundWatcher(
            config_getter=lambda: self.cfg,
            on_event_callback=self.handle_background_events
        )
        self.watcher.start()

        # Tek Örnek (Single Instance) IPC Dinleyicisini Başlat
        self._ipc_server = None
        self._start_single_instance_listener()

        # Ana Cam Düzenini Oluştur
        self._build_layout()
        self._preload_pinned_icons_async()

        # Sürükle-Bırak Desteği
        if HAS_WINDND:
            try:
                windnd.hook_dropfiles(self, func=self._on_global_files_dropped)
            except Exception as e:
                print(f"Sürükle-bırak başlatılamadı: {e}")

        # Klavye Kısayollarını Bağla
        self._bind_shortcuts()

        # Pencere Kapatma Davranışı (Sistem Tepsisine Küçült)
        self.protocol("WM_DELETE_WINDOW", self.hide_to_tray)

        # Sistem Tepsisi İkonu
        self.tray_icon = None
        self._init_tray()

        # İlk Sayfayı Aç ve SQLite FTS5 indeksini açılış yoğunluğu bittikten 2.5 sn sonra arka planda ısıt
        self.navigate_to('home')
        SelectionManager.add_listener(self._on_selection_changed)
        self.after(2500, self._schedule_background_index)

    def _schedule_background_index(self):
        try:
            if not self.winfo_exists():
                return
            if not self.winfo_viewable():
                return
            FastIndex.sync_root_async(self.cfg.get('target', ''), force=False)
        except Exception:
            pass

        # Periyodik Durum Güncelleyici
        self._periodic_status_update()

        t_meta = FluentTheme.get_theme_meta(self.theme_mode)
        NotificationCenter.add(
            title="Smart File Organizer Hazır",
            message=f"v{APP_VERSION} • Tema: {t_meta['name']} • SQLite FTS5 & Deep Tidy aktif.",
            level="info"
        )
        self.update_notification_badge()

        # Pencere çizildikten sonra mainloop içinde tek karede göster (CTk withdraw/deiconify yarışı olmadan)
        if not start_minimized:
            self.after(15, self._reveal_main_window)
        else:
            self.after(120, self.hide_to_tray)

    def _reveal_main_window(self):
        try:
            if not self.winfo_exists():
                return
            self.update_idletasks()
            self.deiconify()
            self.state('normal')
            self._apply_windows_11_dwm()
            self.lift()
            self.focus_force()
            self.after(80, self._apply_windows_11_dwm)
        except Exception:
            pass

    def _bind_shortcuts(self):
        self.bind("<Control-k>", lambda _e: CommandPalette.toggle(self))
        self.bind("<Control-K>", lambda _e: CommandPalette.toggle(self))
        self.bind("<Control-f>", lambda _e: self._focus_global_search())
        self.bind("<Control-F>", lambda _e: self._focus_global_search())
        self.bind("<Control-t>", lambda _e: self.toggle_light_dark())
        self.bind("<Control-T>", lambda _e: self.toggle_light_dark())
        self.bind("<Control-z>", lambda e: self._shortcut_undo(e))
        self.bind("<Control-Z>", lambda e: self._shortcut_undo(e))
        # Ctrl+1..7: 7 sade ana sayfaya anında geçiş
        _quick_routes = ['home', 'deep_tidy', 'files', 'ai', 'cleaner', 'favorites', 'settings']
        for idx, route_id in enumerate(_quick_routes, start=1):
            self.bind(f"<Control-Key-{idx}>", lambda _e, r=route_id: self.navigate_to(r))
        self.bind("<space>", lambda e: self._shortcut_quick_look(e))
        self.bind("<F2>", lambda e: self._shortcut_rename(e))
        self.bind("<Delete>", lambda e: self._shortcut_delete(e, permanent=False))
        self.bind("<Shift-Delete>", lambda e: self._shortcut_delete(e, permanent=True))
        self.bind("<F5>", lambda _e: self._refresh_active_view())
        self.bind("<Escape>", lambda _e: self._close_overlays())
        self.bind("<Up>", lambda _e: FluentContextMenu.navigate_keyboard(-1, self.theme_mode), add="+")
        self.bind("<Down>", lambda _e: FluentContextMenu.navigate_keyboard(1, self.theme_mode), add="+")
        self.bind("<Return>", lambda _e: FluentContextMenu.activate_focused(), add="+")
        self.bind("<Button-1>", lambda e: self._on_global_left_click(e), add="+")
        self.bind("<Button-3>", lambda e: FluentContextMenu.handle_global_right_click(e, self), add="+")
        self.bind_all("<MouseWheel>", lambda _e: FluidAnimator.notify_scroll(), add="+")

    def _shortcut_quick_look(self, _event=None):
        if self._is_typing_in_input():
            return
        if QuickLookDrawer.is_open():
            QuickLookDrawer.close()
            return
        sel = SelectionManager.get_selected()
        if sel:
            QuickLookDrawer.open(self, sel[-1], on_refresh=self._refresh_active_view)

    def _is_typing_in_input(self) -> bool:
        try:
            focused = self.focus_get()
            if focused is None:
                return False
            cls_name = focused.winfo_class().lower()
            return cls_name in ('entry', 'text', 'tentry')
        except Exception:
            return False

    def _shortcut_rename(self, _event=None):
        if self._is_typing_in_input():
            return
        sel = SelectionManager.get_selected()
        if len(sel) == 1:
            FileOperationManager.rename_item_dialog(sel[0], app=self, on_refresh=self._refresh_active_view)

    def _shortcut_delete(self, _event=None, permanent: bool = False):
        if self._is_typing_in_input():
            return
        sel = SelectionManager.get_selected()
        if not sel:
            return
        if permanent:
            FileOperationManager.permanent_delete(sel, app=self, on_refresh=self._refresh_active_view)
        else:
            FileOperationManager.move_to_recycle_bin(sel, app=self, on_refresh=self._refresh_active_view)

    def _shortcut_undo(self, _event=None):
        if self._is_typing_in_input():
            return
        res = SecurityBackupEngine.undo_last()
        lvl = 'success' if res.get('success') else 'info'
        FluidAnimator.show_toast(
            self,
            "Geri Alma (Ctrl+Z)",
            res.get('message', 'İşlem tamamlandı.'),
            theme_mode=self.theme_mode,
            level=lvl
        )
        if res.get('success'):
            self._refresh_active_view()

    def _on_selection_changed(self, selected_paths: list):
        """1 veya daha fazla dosya seçildiğinde altta Toplu İşlem Çubuğunu gösterir."""
        try:
            if not self.winfo_exists() or not hasattr(self, 'right_panel') or not self.right_panel.winfo_exists():
                return
        except Exception:
            return

        if self._bulk_bar is not None:
            try:
                if self._bulk_bar.winfo_exists():
                    self._bulk_bar.destroy()
            except Exception:
                pass
            self._bulk_bar = None

        if not selected_paths:
            return

        c = lambda tok: FluentTheme.c(tok, self.theme_mode)
        f = FluentTheme.font
        cnt = len(selected_paths)

        bar = ctk.CTkFrame(
            self.right_panel,
            fg_color=c('bg_elevated'),
            corner_radius=12,
            border_width=1,
            border_color=c('accent'),
            height=48
        )
        bar.pack_propagate(False)
        self._bulk_bar = bar

        inner = ctk.CTkFrame(bar, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=14, pady=8)

        ctk.CTkLabel(
            inner,
            text=f"☑️  {cnt} öğe seçili",
            font=f(12, "bold"),
            text_color=c('accent_light')
        ).pack(side="left", padx=(0, 12))

        ctk.CTkButton(
            inner, text="📋 Kopyala", width=86, height=30, corner_radius=7, font=f(11, "bold"),
            fg_color=c('bg_card_secondary'), hover_color=c('bg_card_hover'), text_color=c('text_primary'),
            command=lambda p=list(selected_paths): FileOperationManager.copy_items(p, self)
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            inner, text="✂️ Kes", width=70, height=30, corner_radius=7, font=f(11, "bold"),
            fg_color=c('bg_card_secondary'), hover_color=c('bg_card_hover'), text_color=c('text_primary'),
            command=lambda p=list(selected_paths): FileOperationManager.cut_items(p, self)
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            inner, text="📦 Taşı...", width=82, height=30, corner_radius=7, font=f(11, "bold"),
            fg_color=c('bg_card_secondary'), hover_color=c('bg_card_hover'), text_color=c('text_primary'),
            command=lambda p=list(selected_paths): FileOperationManager.move_to_dialog(p, self, on_refresh=self._refresh_active_view)
        ).pack(side="left", padx=3)

        if cnt == 1:
            ctk.CTkButton(
                inner, text="✏️ Adlandır (F2)", width=108, height=30, corner_radius=7, font=f(11, "bold"),
                fg_color=c('bg_card_secondary'), hover_color=c('bg_card_hover'), text_color=c('text_primary'),
                command=lambda p=selected_paths[0]: FileOperationManager.rename_item_dialog(p, self, on_refresh=self._refresh_active_view)
            ).pack(side="left", padx=3)

        ctk.CTkButton(
            inner, text="♻️ Geri Dönüşüm", width=116, height=30, corner_radius=7, font=f(11, "bold"),
            fg_color=c('warning_bg'), hover_color=c('warning'), text_color=c('warning'),
            command=lambda p=list(selected_paths): FileOperationManager.move_to_recycle_bin(p, self, on_refresh=self._refresh_active_view)
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            inner, text="🗑️ Kalıcı Sil", width=96, height=30, corner_radius=7, font=f(11, "bold"),
            fg_color=c('danger_bg'), hover_color=c('danger'), text_color=c('danger'),
            command=lambda p=list(selected_paths): FileOperationManager.permanent_delete(p, self, on_refresh=self._refresh_active_view)
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            inner, text="✕ Temizle", width=78, height=30, corner_radius=7, font=f(11),
            fg_color="transparent", hover_color=c('bg_card_hover'), text_color=c('text_muted'),
            command=lambda: SelectionManager.clear(theme_mode=self.theme_mode)
        ).pack(side="right")

        bar.place(relx=0.5, rely=0.975, anchor="s", relwidth=0.92)
        bar.lift()

    def _focus_global_search(self):
        try:
            if hasattr(self, 'global_search_entry') and self.global_search_entry.winfo_exists():
                self.global_search_entry.focus_set()
        except Exception:
            pass

    def _refresh_active_view(self):
        StorageAnalyzer.invalidate_cache()
        if self.current_view:
            for attr in ('refresh', '_start_async_scan', '_load_folder_async', 'load_files', '_refresh_content', '_refresh_data', 'on_page_show'):
                fn = getattr(self.current_view, attr, None)
                if callable(fn):
                    fn()
                    break
        FluidAnimator.show_toast(
            self,
            "Görünüm Yenilendi",
            "Aktif sayfa verileri ve önbellek güncellendi.",
            theme_mode=self.theme_mode,
            duration_ms=1800,
            level='info'
        )

    def _close_overlays(self):
        from file_ops import FileOperationManager
        CommandPalette.close()
        NotificationCenter.close_flyout()
        FluentContextMenu.close_active()
        FileOperationManager.close_active_modal()
        QuickLookDrawer.close()
        SmartDropZoneOverlay.close()

    def _on_global_left_click(self, event):
        if FluentContextMenu._active_menu is not None:
            try:
                menu = FluentContextMenu._active_menu
                if menu.winfo_exists():
                    mx, my = event.x_root, event.y_root
                    wx, wy = menu.winfo_rootx(), menu.winfo_rooty()
                    ww, wh = menu.winfo_width(), menu.winfo_height()
                    if not (wx <= mx <= wx + ww and wy <= my <= wy + wh):
                        FluentContextMenu.close_active()
            except Exception:
                FluentContextMenu.close_active()

    def _start_single_instance_listener(self):
        def _listen():
            try:
                srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                srv.bind(("127.0.0.1", SINGLE_INSTANCE_PORT))
                srv.listen(5)
                self._ipc_server = srv
                while True:
                    conn, _ = srv.accept()
                    try:
                        data = conn.recv(64)
                        if data == b"SHOW_WINDOW":
                            conn.sendall(b"ACK")
                            UIBridge.post(self.show_window_from_tray)
                    finally:
                        conn.close()
            except Exception:
                pass

        threading.Thread(target=_listen, daemon=True).start()

    def _preload_pinned_icons_async(self):
        folder_map = {
            'qf_desktop': (DEFAULT_DESKTOP, 'Masaüstü 📌'),
            'qf_downloads': (DEFAULT_DOWNLOADS, 'İndirilenler 📌'),
            'qf_documents': (DEFAULT_DOCUMENTS, 'Belgeler 📌'),
            'qf_pictures': (DEFAULT_PICTURES, 'Resimler 📌'),
            'qf_music': (DEFAULT_MUSIC, 'Müzikler 📌'),
            'qf_videos': (DEFAULT_VIDEOS, 'Videolar 📌'),
        }

        def _worker():
            loaded = {}
            for key, (path, label) in folder_map.items():
                try:
                    pil_img = ThumbnailEngine._extract_shell_image(path, 20, 20)
                    if pil_img:
                        loaded[key] = (pil_img, label)
                except Exception:
                    pass
            if not loaded:
                return

            def _apply_icons():
                for key, (pil_img, label) in loaded.items():
                    try:
                        ctk_ic = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(18, 18))
                        self._pinned_icons[key] = ctk_ic
                        btn = self.nav_buttons.get(key)
                        if btn and btn.winfo_exists():
                            btn.configure(image=ctk_ic, text=f"  {label}", compound="left")
                    except Exception:
                        pass

            UIBridge.post(_apply_icons)

        threading.Thread(target=_worker, daemon=True).start()

    def _resolve_theme(self, pref):
        return FluentTheme.normalize_theme_id(pref)

    def _apply_windows_11_dwm(self):
        """Seçili temaya göre Windows 11 DWM başlık çubuğu, pencere/görev çubuğu ikonu ve cam efekti uygular."""
        opacity = float(self.cfg.get('glass_opacity', 0.95))
        WindowsGlassCompositor.apply_glass_window(
            self,
            theme_mode=self.theme_mode,
            glass_opacity=opacity
        )
        WindowsGlassCompositor.apply_window_icon(self)

    def set_glass_opacity(self, opacity: float):
        """Pencere cam şeffaflığını (0.85 - 1.00) canlı olarak günceller ve kaydeder."""
        opacity = max(0.85, min(1.0, round(float(opacity), 2)))
        self.cfg['glass_opacity'] = opacity
        save_config(self.cfg)
        self._apply_windows_11_dwm()
        if hasattr(self, 'btn_glass_opacity') and self.btn_glass_opacity.winfo_exists():
            pct = int(round(opacity * 100))
            self.btn_glass_opacity.configure(text=f"💎 Cam %{pct}")

    def cycle_glass_opacity(self):
        """Üst bardaki Cam butonuna tıklandığında şeffaflık katmanları arasında geçiş yapar."""
        cur = round(float(self.cfg.get('glass_opacity', 0.95)), 2)
        presets = [0.95, 0.88, 1.00]
        try:
            idx = presets.index(cur)
            nxt = presets[(idx + 1) % len(presets)]
        except ValueError:
            nxt = 0.95
        self.set_glass_opacity(nxt)
        pct = int(round(nxt * 100))
        label_map = {95: "Fluent Acrylic Cam (%95)", 88: "Ultra Şeffaf Cam (%88)", 100: "Tam Kristal (%100)"}
        FluidAnimator.show_toast(
            self,
            "Cam Şeffaflığı Değiştirildi",
            label_map.get(pct, f"Cam Opaklığı: %{pct}"),
            theme_mode=self.theme_mode,
            duration_ms=2000,
            level='info'
        )

    def _build_layout(self):
        c = lambda token: FluentTheme.c(token, self.theme_mode)
        self.configure(fg_color=c('bg_primary'))

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)

        # 1. SOL YARI-SAYDAM CAM GEZİNME PANELİ (FLOATING GLASS SIDEBAR)
        self._build_sidebar()

        # 2. SAĞ ANA ÇALIŞMA ALANI (ÜST KOMUT BARI + ALT HUB ŞERİDİ + SAYFA TUVALİ)
        self.right_panel = ctk.CTkFrame(self, fg_color=c('bg_mica'), corner_radius=0)
        self.right_panel.grid(row=0, column=1, sticky="nsew")
        self.right_panel.grid_rowconfigure(0, weight=0)
        self.right_panel.grid_rowconfigure(1, weight=0)
        self.right_panel.grid_rowconfigure(2, weight=1)
        self.right_panel.grid_columnconfigure(0, weight=1)

        self._build_top_header()

        # Bağlama duyarlı sade Hub alt-sekme çubuğu (Önbellekli — 0 bellek artışı, Ana Sayfa/Ayarlar'da gizli)
        self.sub_nav_bar = ctk.CTkFrame(
            self.right_panel, fg_color=c('bg_mica'), height=40, corner_radius=0
        )
        self._active_hub_id = None
        self._hub_row_cache = {}
        self._sub_nav_buttons = {}

        self.content_container = ctk.CTkFrame(self.right_panel, fg_color="transparent")
        self.content_container.grid(row=2, column=0, sticky="nsew", padx=10, pady=(2, 10))

    def _build_sidebar(self):
        c = lambda token: FluentTheme.c(token, self.theme_mode)
        f = FluentTheme.font

        self.sidebar = ctk.CTkFrame(
            self,
            fg_color=c('bg_secondary'),
            width=252,
            corner_radius=0,
            border_width=1,
            border_color=c('border')
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        # Üst Resmi Logo & Marka Başlığı (Tasarım Referansına Uygun)
        brand_box = ctk.CTkFrame(self.sidebar, fg_color="transparent", cursor="hand2")
        brand_box.pack(fill="x", padx=16, pady=(18, 12))

        logo_img = GlassArtEngine.get_app_logo(40)
        logo_lbl = ctk.CTkLabel(
            brand_box,
            text="",
            image=logo_img,
            width=40,
            height=40
        )
        logo_lbl.pack(side="left", padx=(0, 11))

        brand_text = ctk.CTkFrame(brand_box, fg_color="transparent")
        brand_text.pack(side="left", fill="x", expand=True)

        lbl_brand_title = ctk.CTkLabel(
            brand_text,
            text="Smart File Organizer",
            font=f(14, "bold"),
            text_color=c('text_primary')
        )
        lbl_brand_title.pack(anchor="w")

        lbl_brand_ver = ctk.CTkLabel(
            brand_text,
            text=f"v{APP_VERSION}",
            font=f(11),
            text_color=c('text_muted')
        )
        lbl_brand_ver.pack(anchor="w")

        for w in (brand_box, logo_lbl, brand_text, lbl_brand_title, lbl_brand_ver):
            w.bind("<Button-1>", lambda _e: self.navigate_to('home'))

        # Ferah, Kaydırma Çubuksuz 7 Ana Menü Öğesi (Referans Tasarıma Birebir Uygun)
        nav_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        nav_frame.pack(fill="both", expand=True, padx=12, pady=(4, 4))

        self.nav_buttons.clear()
        self.nav_indicators.clear()
        self.section_frames.clear()
        self.section_chevrons.clear()

        primary_nav = [
            ('home', 'Ana Sayfa', 'home'),
            ('deep_tidy', 'Dosya Düzenleyici', 'tidy'),
            ('files', 'Dosyalarım', 'folder'),
            ('ai', 'AI & Arama', 'sparkles'),
            ('cleaner', 'Temizlik & Disk', 'cleaner'),
            ('favorites', 'Favoriler & Geçmiş', 'star'),
        ]

        for page_id, label, icon_name in primary_nav:
            self._add_sidebar_nav_item(nav_frame, page_id, label, icon_name, c, f)

        # İnce Ayırıcı + Ayarlar
        ctk.CTkFrame(nav_frame, fg_color=c('border'), height=1).pack(fill="x", padx=6, pady=(12, 10))
        self._add_sidebar_nav_item(nav_frame, 'settings', 'Ayarlar', 'settings', c, f)

        # Alt Gerçek Depolama Kullanımı Donut Kartı + Canlı İzleyici Durumu
        self.footer_card = ctk.CTkFrame(
            self.sidebar,
            fg_color=c('bg_card'),
            corner_radius=14,
            border_width=1,
            border_color=c('border')
        )
        self.footer_card.pack(fill="x", side="bottom", padx=12, pady=(8, 14))
        FluidAnimator.bind_card_hover(self.footer_card, self.theme_mode)

        f_inner = ctk.CTkFrame(self.footer_card, fg_color="transparent")
        f_inner.pack(fill="x", padx=12, pady=10)

        stor_hdr = ctk.CTkFrame(f_inner, fg_color="transparent")
        stor_hdr.pack(fill="x")

        ctk.CTkLabel(
            stor_hdr,
            text="Depolama Kullanımı",
            font=f(11, "bold"),
            text_color=c('text_secondary')
        ).pack(side="left")

        ctk.CTkLabel(
            stor_hdr,
            text="CANLI",
            font=f(9, "bold"),
            text_color=c('accent_light'),
            fg_color=c('accent_subtle'),
            corner_radius=5,
            padx=5,
            pady=1
        ).pack(side="right")

        disk_pct, disk_used_str, disk_total_str = self._get_sidebar_disk_usage()
        donut_row = ctk.CTkFrame(f_inner, fg_color="transparent", cursor="hand2")
        donut_row.pack(fill="x", pady=(8, 8))

        side_donut = GlassArtEngine.get_donut_chart(
            percent=disk_pct,
            center_top="",
            center_sub="",
            size=52,
            bg_token='bg_card',
            theme_mode=self.theme_mode,
            ring_width=6
        )
        self.lbl_sidebar_donut = ctk.CTkLabel(donut_row, text="", image=side_donut, width=52, height=52)
        self.lbl_sidebar_donut.pack(side="left", padx=(0, 10))
        self.after(140, lambda: FluidAnimator.animate_donut(
            self.lbl_sidebar_donut, disk_pct, size=52, theme_mode=self.theme_mode,
            bg_token='bg_card', ring_width=6, show_center=False, duration_ms=340
        ))

        donut_info = ctk.CTkFrame(donut_row, fg_color="transparent")
        donut_info.pack(side="left", fill="x", expand=True)

        self.lbl_sidebar_disk_pct = ctk.CTkLabel(
            donut_info,
            text=f"%{int(round(disk_pct))}",
            font=f(16, "bold"),
            text_color=c('text_primary')
        )
        self.lbl_sidebar_disk_pct.pack(anchor="w")

        self.lbl_sidebar_disk_detail = ctk.CTkLabel(
            donut_info,
            text=f"{disk_used_str} / {disk_total_str}",
            font=f(10),
            text_color=c('text_muted')
        )
        self.lbl_sidebar_disk_detail.pack(anchor="w")

        for w in (donut_row, self.lbl_sidebar_donut, donut_info, self.lbl_sidebar_disk_pct, self.lbl_sidebar_disk_detail):
            w.bind("<Button-1>", lambda _e: self.navigate_to('storage'))

        ctk.CTkFrame(f_inner, fg_color=c('border'), height=1).pack(fill="x", pady=(2, 7))

        self.lbl_watch_state = ctk.CTkLabel(
            f_inner,
            text="●  AI İzleyici Aktif",
            font=f(11, "bold"),
            text_color=c('success')
        )
        self.lbl_watch_state.pack(anchor="w")

        self.lbl_watch_folders = ctk.CTkLabel(
            f_inner,
            text=f"İzlenen Kaynak: {len(self.cfg.get('sources', []))} klasör",
            font=f(10),
            text_color=c('text_secondary')
        )
        self.lbl_watch_folders.pack(anchor="w", pady=(1, 0))

        self.lbl_last_scan = ctk.CTkLabel(
            f_inner,
            text="Son Tarama: Şimdi",
            font=f(10),
            text_color=c('text_muted')
        )
        self.lbl_last_scan.pack(anchor="w")

    def _add_sidebar_nav_item(self, parent, page_id: str, label: str, icon_name: str, c, f):
        row_holder = ctk.CTkFrame(parent, fg_color="transparent", height=42)
        row_holder.pack(fill="x", pady=2)
        row_holder.pack_propagate(False)

        indicator = ctk.CTkFrame(
            row_holder,
            fg_color="transparent",
            width=4,
            height=22,
            corner_radius=2
        )
        indicator.pack(side="left", padx=(0, 6), pady=10)
        self.nav_indicators[page_id] = indicator

        vec_ic = IconEngine.vector(icon_name, size=18, color=c('text_primary'))
        btn = ctk.CTkButton(
            row_holder,
            text=f"  {label}",
            image=vec_ic,
            compound="left",
            anchor="w",
            font=f(13),
            fg_color="transparent",
            hover_color=c('bg_card_hover'),
            text_color=c('text_secondary'),
            height=38,
            corner_radius=11,
            command=lambda pid=page_id: self.navigate_to(pid)
        )
        btn.pack(side="left", fill="both", expand=True)
        self.nav_buttons[page_id] = btn

    def _get_sidebar_disk_usage(self):
        try:
            target = self.cfg.get('target', '') or os.path.expanduser('~')
            drive = os.path.splitdrive(os.path.abspath(target))[0] or 'C:'
            if not drive.endswith(os.sep):
                drive += os.sep
            du = shutil.disk_usage(drive)
            pct = (du.used / du.total * 100.0) if du.total else 0.0
            return pct, StorageAnalyzer.format_bytes(du.used), StorageAnalyzer.format_bytes(du.total)
        except Exception:
            return 0.0, "0 B", "0 B"

    def _toggle_sidebar_section(self, sec_id: str, sec_title: str = ""):
        currently_collapsed = self.section_collapsed.get(sec_id, False)
        new_collapsed = not currently_collapsed
        self.section_collapsed[sec_id] = new_collapsed

        pair = self.section_frames.get(sec_id)
        if not pair:
            return
        sec_container, hdr_btn = pair
        if hdr_btn is None:
            return

        if new_collapsed:
            sec_container.pack_forget()
            hdr_btn.configure(text=f"▸  {sec_title}")
        else:
            sec_container.pack(fill="x", after=hdr_btn)
            hdr_btn.configure(text=f"▾  {sec_title}")

    def _build_top_header(self):
        c = lambda token: FluentTheme.c(token, self.theme_mode)
        f = FluentTheme.font

        self.top_bar = ctk.CTkFrame(
            self.right_panel,
            fg_color=c('bg_secondary'),
            height=64,
            corner_radius=0,
            border_width=1,
            border_color=c('border')
        )
        self.top_bar.grid(row=0, column=0, sticky="ew")
        self.top_bar.grid_propagate(False)

        inner_bar = ctk.CTkFrame(self.top_bar, fg_color="transparent")
        inner_bar.pack(fill="both", expand=True, padx=18, pady=11)

        # Sol: Modern Yuvarlak Arama Çubuğu + Ctrl+K Rozeti (Referans Tasarım)
        search_pill = ctk.CTkFrame(
            inner_bar,
            fg_color=c('bg_input'),
            corner_radius=18,
            border_width=1,
            border_color=c('border'),
            height=38,
            width=390
        )
        search_pill.pack(side="left")
        search_pill.pack_propagate(False)

        ctk.CTkLabel(
            search_pill,
            text="",
            image=IconEngine.vector('search', size=16, color=c('text_muted')),
            width=18,
            height=18
        ).pack(side="left", padx=(13, 6))

        self.global_search_entry = ctk.CTkEntry(
            search_pill,
            placeholder_text="Dosya, klasör veya etiket ara...",
            font=f(12),
            fg_color="transparent",
            border_width=0,
            text_color=c('text_primary'),
            placeholder_text_color=c('text_muted'),
            height=34
        )
        self.global_search_entry.pack(side="left", fill="x", expand=True, padx=(0, 4))
        self.global_search_entry.bind("<Return>", self._on_global_search_enter)

        self.btn_cmd_palette = ctk.CTkButton(
            search_pill,
            text="Ctrl+K",
            font=f(10, "bold"),
            fg_color=c('bg_card'),
            hover_color=c('bg_card_hover'),
            text_color=c('text_secondary'),
            border_width=1,
            border_color=c('border'),
            height=24,
            width=54,
            corner_radius=8,
            command=lambda: CommandPalette.toggle(self)
        )
        self.btn_cmd_palette.pack(side="right", padx=(0, 7))

        # Orta: Kompakt Aktif Sayfa Breadcrumb
        self.lbl_breadcrumb = ctk.CTkLabel(
            inner_bar,
            text="GENEL BAKIŞ",
            font=f(11, "bold"),
            text_color=c('text_muted')
        )
        self.lbl_breadcrumb.pack(side="left", padx=(14, 8))

        # Sağ: Modern Araç Kontrolleri (Açık/Koyu, 10 Tema, Tara, Bildirimler, Ayarlar)
        controls_box = ctk.CTkFrame(inner_bar, fg_color="transparent")
        controls_box.pack(side="right")

        # Şimdi Tara Hızlı Butonu
        ctk.CTkButton(
            controls_box,
            text="Tara",
            image=IconEngine.vector('bolt', size=14, color="#FFFFFF"),
            compound="left",
            font=f(11, "bold"),
            fg_color=c('accent'),
            hover_color=c('accent_hover'),
            text_color="#FFFFFF",
            height=34,
            width=78,
            corner_radius=10,
            command=self.trigger_manual_scan
        ).pack(side="left", padx=4)

        # Hızlı 10-Tema Seçici (Üst Bar)
        theme_labels = [m['name'] for m in FluentTheme.list_themes()]
        self._theme_label_to_id = {m['name']: m['id'] for m in FluentTheme.list_themes()}
        cur_meta = FluentTheme.get_theme_meta(self.theme_mode)
        cur_label = cur_meta['name']

        self.theme_dropdown = ctk.CTkOptionMenu(
            controls_box,
            values=theme_labels,
            font=f(11, "bold"),
            width=146,
            height=34,
            corner_radius=10,
            fg_color=c('bg_card'),
            button_color=c('bg_elevated'),
            button_hover_color=c('accent'),
            dropdown_fg_color=c('bg_elevated'),
            dropdown_hover_color=c('bg_card_hover'),
            dropdown_text_color=c('text_primary'),
            text_color=c('text_primary'),
            command=self._on_top_theme_toggle
        )
        self.theme_dropdown.set(cur_label)
        self.theme_dropdown.pack(side="left", padx=4)
        self.theme_seg = self.theme_dropdown

        # Hızlı Açık / Koyu Tema Geçiş Butonu (Vektör Güneş / Ay)
        is_light = FluentTheme.is_light(self.theme_mode)
        ctk.CTkButton(
            controls_box,
            text="",
            image=IconEngine.vector('sun' if not is_light else 'moon', size=16, color=c('text_primary')),
            fg_color=c('bg_card'),
            hover_color=c('bg_card_hover'),
            text_color=c('text_primary'),
            border_width=1,
            border_color=c('border'),
            width=38,
            height=34,
            corner_radius=17,
            command=self.toggle_light_dark
        ).pack(side="left", padx=4)

        # Bildirim Merkezi Butonu (Vektör Zil)
        self.btn_notifications = ctk.CTkButton(
            controls_box,
            text="",
            image=IconEngine.vector('bell', size=16, color=c('text_primary')),
            compound="left",
            font=f(11, "bold"),
            fg_color=c('bg_card'),
            hover_color=c('bg_card_hover'),
            text_color=c('text_primary'),
            border_width=1,
            border_color=c('border'),
            width=42,
            height=34,
            corner_radius=17,
            command=lambda: NotificationCenter.toggle_flyout(self)
        )
        self.btn_notifications.pack(side="left", padx=4)

        # Ayarlar Kısayol Butonu (Vektör Dişli)
        ctk.CTkButton(
            controls_box,
            text="",
            image=IconEngine.vector('settings', size=16, color=c('text_primary')),
            width=36,
            height=34,
            corner_radius=17,
            fg_color=c('bg_card'),
            hover_color=c('bg_card_hover'),
            text_color=c('text_primary'),
            border_width=1,
            border_color=c('border'),
            command=lambda: self.navigate_to('settings')
        ).pack(side="left", padx=(4, 0))

    def update_notification_badge(self):
        if not hasattr(self, 'btn_notifications'):
            return
        try:
            if not self.btn_notifications.winfo_exists():
                return
            unread = NotificationCenter.get_unread_count()
            c = lambda token: FluentTheme.c(token, self.theme_mode)
            if unread > 0:
                self.btn_notifications.configure(
                    text=f" {unread}",
                    image=IconEngine.vector('bell', size=15, color=c('accent_light')),
                    text_color=c('accent_light'),
                    border_color=c('accent'),
                    width=50
                )
            else:
                self.btn_notifications.configure(
                    text="",
                    image=IconEngine.vector('bell', size=16, color=c('text_primary')),
                    text_color=c('text_primary'),
                    border_color=c('border'),
                    width=38
                )
        except Exception:
            pass

    def _update_sub_nav_bar(self, page_id: str, hub_id: str):
        """Çok araçlı Hub sayfalarında önbellekli (0 widget yeniden üretimi) sekme şeridi gösterir."""
        if not hasattr(self, 'sub_nav_bar') or not self.sub_nav_bar.winfo_exists():
            return
        tabs = HUB_GROUPS.get(hub_id)
        c = lambda token: FluentTheme.c(token, self.theme_mode)
        f = FluentTheme.font

        if not tabs:
            if self._active_hub_id is not None:
                prev_pair = self._hub_row_cache.get(self._active_hub_id)
                if prev_pair:
                    prev_pair[0].pack_forget()
                self.sub_nav_bar.grid_forget()
                self._active_hub_id = None
            return

        if self._active_hub_id != hub_id:
            if self._active_hub_id is not None:
                prev_pair = self._hub_row_cache.get(self._active_hub_id)
                if prev_pair:
                    prev_pair[0].pack_forget()

            pair = self._hub_row_cache.get(hub_id)
            if pair is None or not pair[0].winfo_exists():
                row = ctk.CTkFrame(self.sub_nav_bar, fg_color="transparent")
                btns = {}
                for tid, tlabel, ticon in tabs:
                    btn = ctk.CTkButton(
                        row,
                        text=f" {tlabel}",
                        image=IconEngine.vector(ticon, size=14, color=c('text_primary')),
                        compound="left",
                        height=30,
                        corner_radius=15,
                        font=f(11, "normal"),
                        fg_color=c('bg_card'),
                        hover_color=c('bg_card_hover'),
                        text_color=c('text_secondary'),
                        border_width=1,
                        border_color=c('border_subtle'),
                        command=lambda r=tid: self.navigate_to(r)
                    )
                    btn.pack(side="left", padx=(0, 6))
                    btns[tid] = [btn, ticon, False]
                pair = (row, btns)
                self._hub_row_cache[hub_id] = pair

            row, btns = pair
            row.pack(fill="x", padx=14, pady=(6, 2))
            self._sub_nav_buttons = btns
            if self._active_hub_id is None:
                self.sub_nav_bar.grid(row=1, column=0, sticky="ew")
            self._active_hub_id = hub_id

        for tid, entry in self._sub_nav_buttons.items():
            btn, ticon, was_act = entry
            is_act = (tid == page_id)
            if is_act == was_act:
                continue
            entry[2] = is_act
            txt_col = "#FFFFFF" if is_act else c('text_secondary')
            try:
                btn.configure(
                    font=f(11, "bold" if is_act else "normal"),
                    fg_color=c('accent') if is_act else c('bg_card'),
                    hover_color=c('accent_hover') if is_act else c('bg_card_hover'),
                    text_color=txt_col,
                    border_color=c('accent') if is_act else c('border_subtle')
                )
            except Exception:
                pass

    def navigate_to(self, page_id):
        """
        Sayfalar arası önbellekli (flicker-free) ve O(1) diferansiyel geçiş sağlar.
        Sade 7 öğeli sol menü aktif vurgusunu animasyonla günceller ve Hub alt-sekmelerini yönetir.
        """
        self._close_overlays()

        if page_id == self.current_page_id and self.current_view is not None:
            return

        c = lambda token: FluentTheme.c(token, self.theme_mode)
        self.current_page_id = page_id
        target_sidebar_id = ROUTE_TO_SIDEBAR.get(page_id, 'home')

        FluidAnimator.cancel_chunk_render()

        if hasattr(self, 'lbl_breadcrumb') and self.lbl_breadcrumb.winfo_exists():
            title_str = PAGE_TITLES.get(page_id, page_id.upper())
            self.lbl_breadcrumb.configure(text=title_str)

        # Yalnızca değişen sol menü öğesini güncelle (pürüzsüz aktif hap vurgusu — 0 PhotoImage tahsisi!)
        prev_side = self._active_sidebar_id
        if prev_side and prev_side != target_sidebar_id and prev_side in self.nav_buttons:
            try:
                self.nav_buttons[prev_side].configure(
                    fg_color="transparent",
                    text_color=c('text_secondary'),
                    font=FluentTheme.font(size=13, weight="normal")
                )
                if prev_side in self.nav_indicators:
                    self.nav_indicators[prev_side].configure(fg_color="transparent")
            except Exception:
                pass

        if target_sidebar_id in self.nav_buttons and prev_side != target_sidebar_id:
            new_btn = self.nav_buttons[target_sidebar_id]
            new_ind = self.nav_indicators.get(target_sidebar_id)
            active_txt = c('accent') if FluentTheme.is_light(self.theme_mode) else "#FFFFFF"
            try:
                new_btn.configure(
                    text_color=active_txt,
                    font=FluentTheme.font(size=13, weight="bold")
                )
                if self.winfo_viewable():
                    FluidAnimator.animate_color(
                        new_btn, 'fg_color', c('bg_secondary'), c('bg_card_active'),
                        duration_ms=130
                    )
                else:
                    new_btn.configure(fg_color=c('bg_card_active'))
                if new_ind:
                    new_ind.configure(fg_color=c('nav_indicator'))
            except Exception:
                pass
        self._active_sidebar_id = target_sidebar_id

        # Hub alt-sekme çubuğunu güncelle
        self._update_sub_nav_bar(page_id, target_sidebar_id)

        if self.current_view is not None:
            try:
                self.current_view.pack_forget()
            except Exception:
                pass

        is_first_visit = False
        if page_id not in self._view_cache or not self._view_cache[page_id].winfo_exists():
            is_first_visit = True
            view_map = {
                'qf_desktop': lambda: QuickFolderView(self.content_container, self, 'desktop'),
                'qf_downloads': lambda: QuickFolderView(self.content_container, self, 'downloads'),
                'qf_documents': lambda: QuickFolderView(self.content_container, self, 'documents'),
                'qf_pictures': lambda: QuickFolderView(self.content_container, self, 'pictures'),
                'qf_music': lambda: QuickFolderView(self.content_container, self, 'music'),
                'qf_videos': lambda: QuickFolderView(self.content_container, self, 'videos'),
                'home': lambda: HomeView(self.content_container, self),
                'files': lambda: MyFilesView(self.content_container, self),
                'media': lambda: MediaGalleryView(self.content_container, self),
                'deep_tidy': lambda: DeepTidyView(self.content_container, self),
                'ai': lambda: AIIntelligenceView(self.content_container, self),
                'search': lambda: SemanticSearchView(self.content_container, self),
                'smart_org': lambda: SmartOrgView(self.content_container, self),
                'automation': lambda: AutomationView(self.content_container, self),
                'duplicates': lambda: DuplicateView(self.content_container, self),
                'storage': lambda: StorageView(self.content_container, self),
                'cleaner': lambda: SmartCleanerView(self.content_container, self),
                'favorites': lambda: FavoritesView(self.content_container, self),
                'activity': lambda: ActivityView(self.content_container, self),
                'security': lambda: SecurityBackupView(self.content_container, self),
                'settings': lambda: SettingsView(self.content_container, self)
            }
            factory = view_map.get(page_id, view_map['home'])
            self._view_cache[page_id] = factory()

        self.current_view = self._view_cache[page_id]
        self.current_view.pack(fill="both", expand=True)

        if not is_first_visit and hasattr(self.current_view, 'on_page_show'):
            try:
                self.current_view.on_page_show()
            except Exception:
                pass

    def open_deep_tidy(self, folder_path: str):
        """Herhangi bir klasörü doğrudan Derli Toplu Yap (Deep Tidy) önizleme ekranında açar."""
        self.navigate_to('deep_tidy')
        view = self._view_cache.get('deep_tidy')
        if view and hasattr(view, 'open_folder_for_tidy'):
            view.open_folder_for_tidy(folder_path)

    def toggle_light_dark(self):
        """Koyu ve açık temalar arasında tek tıkla geçiş yapar."""
        if FluentTheme.is_light(self.theme_mode):
            self.change_theme(getattr(self, '_last_dark_theme', 'obsidian'))
        else:
            self.change_theme(getattr(self, '_last_light_theme', 'paper'))

    def toggle_theme_quick(self):
        order = FluentTheme.THEME_ORDER
        cur = FluentTheme.normalize_theme_id(self.theme_mode)
        idx = order.index(cur) if cur in order else 0
        self.change_theme(order[(idx + 1) % len(order)])

    def _on_top_theme_toggle(self, val):
        if hasattr(self, '_theme_label_to_id') and val in self._theme_label_to_id:
            self.change_theme(self._theme_label_to_id[val])
            return
        mode = 'paper' if ("Kristal" in val or "Açık" in val or "Paper" in val) else 'obsidian'
        self.change_theme(mode)

    def change_font_preset(self, preset_id: str):
        """Uygulama genelindeki yazı tipini (Plus Jakarta + Inter vb.) sıfır titremeyle değiştirir ve kaydeder."""
        pid = FluentTheme.normalize_font_preset(preset_id)
        self.cfg['font_preset'] = pid
        save_config(self.cfg)
        FluentTheme.set_font_preset(pid)
        GlassArtEngine.clear_cache()

        hwnd = WindowsGlassCompositor.begin_batch_paint(self)
        try:
            self._close_overlays()
            FluidAnimator.cancel_all()
            AsyncThumbnailLoader.clear_pending()

            self._view_cache.clear()
            self._hub_row_cache.clear()
            self.current_view = None
            self._bulk_bar = None
            self._active_hub_id = None
            self._active_sidebar_id = None
            for w in self.winfo_children():
                w.destroy()
            self._build_layout()
            self.navigate_to(self.current_page_id or 'settings')
            self.update_idletasks()
        finally:
            WindowsGlassCompositor.end_batch_paint(self, hwnd)

        fmeta = FluentTheme.FONT_PRESETS.get(pid, {})
        FluidAnimator.show_toast(
            self,
            "Yazı Tipi Güncellendi 🔤",
            f"Aktif tipografi: {fmeta.get('name', pid)}",
            theme_mode=self.theme_mode,
            duration_ms=2000,
            level='success'
        )

    def change_theme(self, mode_pref):
        tid = FluentTheme.normalize_theme_id(mode_pref)
        if FluentTheme.is_light(tid):
            self._last_light_theme = tid
        else:
            self._last_dark_theme = tid
        self.cfg['theme'] = tid
        save_config(self.cfg)
        FluentTheme.apply_appearance(tid)
        self.theme_mode = tid

        # Win32 WM_SETREDRAW ile sıfır titreme / sıfır siyah kare atomik yeniden çizim
        hwnd = WindowsGlassCompositor.begin_batch_paint(self)
        try:
            self._apply_windows_11_dwm()
            self._close_overlays()
            FluidAnimator.cancel_all()
            AsyncThumbnailLoader.clear_pending()

            self._view_cache.clear()
            self._hub_row_cache.clear()
            self.current_view = None
            self._bulk_bar = None
            self._active_hub_id = None
            self._active_sidebar_id = None
            for w in self.winfo_children():
                w.destroy()
            self._build_layout()
            self.navigate_to(self.current_page_id or 'home')
            sel = SelectionManager.get_selected()
            if sel:
                self._on_selection_changed(sel)
            self.update_idletasks()
        finally:
            WindowsGlassCompositor.end_batch_paint(self, hwnd)

    def _on_global_search_enter(self, _event=None):
        query = self.global_search_entry.get().strip()
        # '#etiket' veya '⭐' araması doğrudan Favoriler & Etiketler ekranında anında filtrelenir
        if query.startswith("#") or query.startswith("⭐"):
            self.navigate_to('favorites')
            if self.current_view and hasattr(self.current_view, 'apply_tag_filter'):
                if query.startswith("⭐"):
                    self.current_view.apply_tag_filter("ALL_FAVS")
                else:
                    tag_q = query[1:].strip()
                    from tags_manager import TagsFavoritesManager
                    from fast_index import tr_fold
                    matched = None
                    needle_f = tr_fold(tag_q)
                    for tn in TagsFavoritesManager.get_all_tag_defs():
                        if needle_f in tr_fold(tn):
                            matched = tn
                            break
                    self.current_view.apply_tag_filter(matched or "ALL_TAGGED")
            return

        self.navigate_to('search')
        if self.current_view and hasattr(self.current_view, 'search_entry'):
            self.current_view.search_entry.delete(0, "end")
            self.current_view.search_entry.insert(0, query)
            self.current_view.execute_search()

    def trigger_manual_scan(self):
        self.watcher.trigger_now()
        self.after(300, self.update_status_footer)
        if self.cfg.get('notifications', True):
            FluidAnimator.show_toast(
                self,
                "Akıllı Tarama Başlatıldı",
                "İzlenen tüm klasörler analiz ediliyor ve yeni dosyalar organize ediliyor.",
                theme_mode=self.theme_mode,
                duration_ms=2200,
                level='info'
            )

    def open_target_folder(self):
        target = self.cfg.get('target', '')
        if os.path.exists(target):
            os.startfile(target)

    def handle_background_events(self, events):
        if not events:
            return

        def _process_on_ui():
            StorageAnalyzer.invalidate_cache()
            self.update_status_footer()
            if self.cfg.get('notifications', True):
                last_ev = events[-1]
                fname = last_ev.get('file_name') or last_ev.get('file', '')
                FluidAnimator.show_toast(
                    self,
                    "AI Dosya Organizasyonu",
                    f"{fname} ➔ {last_ev.get('category', '')}",
                    theme_mode=self.theme_mode,
                    level='success'
                )
            if self.current_page_id == 'home' and self.current_view and hasattr(self.current_view, 'on_page_show'):
                self.current_view.on_page_show()

        UIBridge.post(_process_on_ui)

    def _on_global_files_dropped(self, file_bytes_list):
        paths = []
        for b in file_bytes_list:
            if isinstance(b, bytes):
                try:
                    p = b.decode('utf-8')
                except UnicodeDecodeError:
                    p = b.decode('mbcs', errors='ignore')
            else:
                p = str(b)
            paths.append(p)
        if self.current_page_id == 'ai' and len(paths) == 1 and os.path.isfile(paths[0]):
            self.current_view.analyze_file(paths[0])
            return
        SmartDropZoneOverlay.show(self, paths, on_organize=self.on_files_dropped)

    def on_files_dropped(self, paths):
        if not paths:
            return

        if self.current_page_id == 'ai' and len(paths) == 1 and os.path.isfile(paths[0]):
            self.current_view.analyze_file(paths[0])
            return

        target_base = self.cfg.get('target', '')
        allow_new = self.cfg.get('allow_new_categories', True)

        def run_drop():
            events = []
            for p in paths:
                if os.path.isfile(p):
                    ev = organize_file(p, target_base, allow_new)
                    if ev and ev.get('status') == 'success':
                        events.append(ev)
                elif os.path.isdir(p):
                    for item in os.listdir(p):
                        ip = os.path.join(p, item)
                        if os.path.isfile(ip):
                            ev = organize_file(ip, target_base, allow_new)
                            if ev and ev.get('status') == 'success':
                                events.append(ev)
            if events:
                self.handle_background_events(events)
            else:
                UIBridge.post(lambda: FluidAnimator.show_toast(
                    self,
                    "Sürükle & Bırak",
                    "Bırakılan öğeler zaten düzenli veya taşınmaya uygun değil.",
                    theme_mode=self.theme_mode,
                    level='warning'
                ))

        threading.Thread(target=run_drop, daemon=True).start()

    def update_status_footer(self):
        if not hasattr(self, 'lbl_watch_state'):
            return
        try:
            if not self.lbl_watch_state.winfo_exists():
                return
            c = lambda token: FluentTheme.c(token, self.theme_mode)
            summary = self.watcher.get_status_summary()

            if summary['is_active']:
                self.lbl_watch_state.configure(text="●  AI İzleyici Aktif", text_color=c('success'))
            else:
                self.lbl_watch_state.configure(text="●  İzleyici Duraklatıldı", text_color=c('warning'))

            self.lbl_watch_folders.configure(text=f"İzlenen Kaynak: {summary['monitored_count']} klasör")
            self.lbl_last_scan.configure(text=f"Son Tarama: {summary['last_scan']}")
        except Exception:
            pass

    def _periodic_status_update(self):
        self.update_status_footer()
        self.after(5000, self._periodic_status_update)

    # --- SİSTEM TEPSİSİ (SYSTEM TRAY) ---
    def _create_tray_image(self):
        return GlassArtEngine.get_app_logo_pil(64)

    def _init_tray(self):
        menu = pystray.Menu(
            pystray.MenuItem("Uygulamayı Aç", self.show_window_from_tray, default=True),
            pystray.MenuItem("Şimdi Tara", lambda icon, item: UIBridge.post(self.trigger_manual_scan)),
            pystray.MenuItem("Folders Klasörünü Aç", lambda icon, item: self.open_target_folder()),
            pystray.MenuItem("Çıkış", lambda icon, item: UIBridge.post(self.quit_app))
        )
        self.tray_icon = pystray.Icon(
            "SmartFileOrganizer",
            self._create_tray_image(),
            f"Smart File Organizer v{APP_VERSION}",
            menu
        )
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def hide_to_tray(self):
        self.withdraw()

    def show_window_from_tray(self, icon=None, item=None):
        def _restore():
            try:
                self.deiconify()
                self.state('normal')
                self.lift()
                self.focus_force()
                hwnd = ctypes.windll.user32.GetParent(self.winfo_id()) or self.winfo_id()
                ctypes.windll.user32.ShowWindow(hwnd, 9)  # SW_RESTORE
                ctypes.windll.user32.SetForegroundWindow(hwnd)
            except Exception:
                pass

        UIBridge.post(_restore)

    def destroy(self):
        try:
            FastIndex.cancel_scans()
        except Exception:
            pass
        super().destroy()

    def quit_app(self, icon=None, item=None):
        FluidAnimator.cancel_all()
        AsyncThumbnailLoader.clear_pending()
        UIBridge.stop()
        self.watcher.stop()
        FastIndex.close()
        if self._ipc_server:
            try:
                self._ipc_server.close()
            except Exception:
                pass
        if self.tray_icon:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
        try:
            self.quit()
        except Exception:
            pass
        sys.exit(0)


def main():
    WindowsGlassCompositor.set_app_user_model_id("Venarus.SmartFileOrganizer.2.2")
    if notify_existing_instance():
        sys.exit(0)

    start_min = "--minimized" in sys.argv
    app = SmartFileOrganizerApp(start_minimized=start_min)
    app.mainloop()


if __name__ == "__main__":
    main()
