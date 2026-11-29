"""
Smart File Organizer — Multi-Theme Design System (10 Solid & Optional Glass Themes)
Features:
- 9 ultra-crisp, solid (opaque) themes + 1 optional Windows 11 DWM Glass theme
- Full backward compatibility with 'dark' (-> 'obsidian') and 'light' (-> 'paper')
- Root-aware shared CTkFont cache for zero-overhead widget creation
- Color interpolation, Win32 COLORREF conversion, and file-type badge styling
"""

import os
import sys
import ctypes
import tkinter as tk
import customtkinter as ctk


def _make_palette(
    *,
    bg_primary, bg_mica, bg_secondary, bg_card, bg_card_secondary,
    bg_elevated, bg_card_hover, bg_card_active, bg_input,
    border, border_subtle, border_hover, border_focus,
    accent, accent_hover, accent_pressed, accent_light, accent_bg,
    accent_violet, accent_violet_light, accent_subtle, nav_indicator,
    text_primary, text_secondary, text_muted, text_disabled,
    success, success_bg, warning, warning_bg, danger, danger_bg, error,
    info, info_bg, skeleton_base, skeleton_highlight,
    quick_access_bg, quick_access_hover
):
    return {
        'bg_primary': bg_primary,
        'bg_mica': bg_mica,
        'bg_secondary': bg_secondary,
        'bg_card': bg_card,
        'bg_card_secondary': bg_card_secondary,
        'bg_elevated': bg_elevated,
        'bg_card_hover': bg_card_hover,
        'bg_card_active': bg_card_active,
        'bg_input': bg_input,
        'border': border,
        'border_subtle': border_subtle,
        'border_hover': border_hover,
        'border_focus': border_focus,
        'accent': accent,
        'accent_hover': accent_hover,
        'accent_pressed': accent_pressed,
        'accent_light': accent_light,
        'accent_bg': accent_bg,
        'accent_violet': accent_violet,
        'accent_violet_light': accent_violet_light,
        'accent_subtle': accent_subtle,
        'nav_indicator': nav_indicator,
        'text_primary': text_primary,
        'text_secondary': text_secondary,
        'text_muted': text_muted,
        'text_disabled': text_disabled,
        'success': success,
        'success_bg': success_bg,
        'warning': warning,
        'warning_bg': warning_bg,
        'danger': danger,
        'danger_bg': danger_bg,
        'error': error,
        'info': info,
        'info_bg': info_bg,
        'skeleton_base': skeleton_base,
        'skeleton_highlight': skeleton_highlight,
        'quick_access_bg': quick_access_bg,
        'quick_access_hover': quick_access_hover,
    }


class FluentTheme:
    _font_cache = {}

    THEMES = {
        'obsidian': {
            'id': 'obsidian',
            'name': 'Obsidian Pro',
            'desc': 'Antrasit koyu yüzey ve indigo / mor / mavi vurgular',
            'icon': '🖤',
            'is_dark': True,
            'is_glass': False,
            'swatches': ('#0E111B', '#171B2B', '#6366F1'),
            'tokens': _make_palette(
                bg_primary='#0B0E17', bg_mica='#0E111B', bg_secondary='#121522',
                bg_card='#171B2B', bg_card_secondary='#1E2336', bg_elevated='#1C2134',
                bg_card_hover='#252C44', bg_card_active='#2C3B78', bg_input='#181C2C',
                border='#28304B', border_subtle='#20263B', border_hover='#6366F1', border_focus='#818CF8',
                accent='#4F46E5', accent_hover='#6366F1', accent_pressed='#4338CA', accent_light='#A5B4FC',
                accent_bg='#212554', accent_violet='#8B5CF6', accent_violet_light='#C4B5FD',
                accent_subtle='#242B5E', nav_indicator='#6366F1',
                text_primary='#F8FAFC', text_secondary='#CBD5E1', text_muted='#8E98B3', text_disabled='#64748B',
                success='#34D399', success_bg='#10302A', warning='#FBBF24', warning_bg='#362814',
                danger='#FB7185', danger_bg='#3C1726', error='#F43F5E', info='#38BDF8', info_bg='#142C47',
                skeleton_base='#1A1F31', skeleton_highlight='#262E47',
                quick_access_bg='#1D2235', quick_access_hover='#272F4A',
            ),
        },
        'nordic': {
            'id': 'nordic',
            'name': 'Nordic Frost',
            'desc': 'Göz yormayan İskandinav arduvaz ve buz mavisi palet',
            'icon': '❄️',
            'is_dark': True,
            'is_glass': False,
            'swatches': ('#1C222D', '#2E3747', '#88C0D0'),
            'tokens': _make_palette(
                bg_primary='#1C222D', bg_mica='#212835', bg_secondary='#242B38',
                bg_card='#2E3747', bg_card_secondary='#374256', bg_elevated='#333E50',
                bg_card_hover='#3E4B62', bg_card_active='#435775', bg_input='#252D3B',
                border='#435068', border_subtle='#354054', border_hover='#88C0D0', border_focus='#81A1C1',
                accent='#5E81AC', accent_hover='#81A1C1', accent_pressed='#4C6B91', accent_light='#88C0D0',
                accent_bg='#2B3E52', accent_violet='#B48EAD', accent_violet_light='#D8B4D2',
                accent_subtle='#31465D', nav_indicator='#88C0D0',
                text_primary='#ECEFF4', text_secondary='#D8DEE9', text_muted='#A5B1C6', text_disabled='#6E7C94',
                success='#A3BE8C', success_bg='#2B3A2C', warning='#EBCB8B', warning_bg='#3F3727',
                danger='#BF616A', danger_bg='#42262B', error='#BF616A', info='#88C0D0', info_bg='#273B47',
                skeleton_base='#313B4D', skeleton_highlight='#3E4B62',
                quick_access_bg='#343F52', quick_access_hover='#404E66',
            ),
        },
        'emerald': {
            'id': 'emerald',
            'name': 'Midnight Emerald',
            'desc': 'Derin orman grafiti üzerinde canlı zümrüt yeşili vurgular',
            'icon': '🌿',
            'is_dark': True,
            'is_glass': False,
            'swatches': ('#0A1210', '#162925', '#10B981'),
            'tokens': _make_palette(
                bg_primary='#0A1210', bg_mica='#0D1715', bg_secondary='#101D1A',
                bg_card='#162925', bg_card_secondary='#1D3630', bg_elevated='#1A312C',
                bg_card_hover='#23423B', bg_card_active='#245246', bg_input='#101F1C',
                border='#284B42', border_subtle='#1D3831', border_hover='#34D399', border_focus='#10B981',
                accent='#10B981', accent_hover='#34D399', accent_pressed='#059669', accent_light='#6EE7B7',
                accent_bg='#0F352B', accent_violet='#2DD4BF', accent_violet_light='#99F6E4',
                accent_subtle='#133D32', nav_indicator='#34D399',
                text_primary='#ECFDF5', text_secondary='#C6E7DC', text_muted='#8CB5A7', text_disabled='#5A7F73',
                success='#34D399', success_bg='#0F3629', warning='#FBBF24', warning_bg='#332912',
                danger='#FB7185', danger_bg='#3A1925', error='#F43F5E', info='#38BDF8', info_bg='#113142',
                skeleton_base='#182E29', skeleton_highlight='#23423B',
                quick_access_bg='#1B332D', quick_access_hover='#24453D',
            ),
        },
        'cyber': {
            'id': 'cyber',
            'name': 'Cyber Violet',
            'desc': 'Derin patlıcan-siyah zemin ve elektrik mor / pembe aksanlar',
            'icon': '🔮',
            'is_dark': True,
            'is_glass': False,
            'swatches': ('#110D1B', '#23193A', '#A855F7'),
            'tokens': _make_palette(
                bg_primary='#110D1B', bg_mica='#151022', bg_secondary='#191229',
                bg_card='#23193A', bg_card_secondary='#2E214D', bg_elevated='#291E45',
                bg_card_hover='#38285E', bg_card_active='#462E75', bg_input='#19122B',
                border='#412E6B', border_subtle='#2F224F', border_hover='#C084FC', border_focus='#A855F7',
                accent='#9333EA', accent_hover='#A855F7', accent_pressed='#7E22CE', accent_light='#D8B4FE',
                accent_bg='#2E184F', accent_violet='#EC4899', accent_violet_light='#F9A8D4',
                accent_subtle='#321B57', nav_indicator='#C084FC',
                text_primary='#FAF5FF', text_secondary='#DDD6FE', text_muted='#A78BFA', text_disabled='#7C66A6',
                success='#34D399', success_bg='#13342D', warning='#FBBF24', warning_bg='#3B2A15',
                danger='#FB7185', danger_bg='#45172B', error='#F43F5E', info='#38BDF8', info_bg='#182F52',
                skeleton_base='#261B40', skeleton_highlight='#362759',
                quick_access_bg='#2A1E47', quick_access_hover='#392961',
            ),
        },
        'sunset': {
            'id': 'sunset',
            'name': 'Sunset Amber',
            'desc': 'Sıcak espresso koyu zemin üzerinde altın ve kehribar vurgular',
            'icon': '🌅',
            'is_dark': True,
            'is_glass': False,
            'swatches': ('#14100D', '#2A211B', '#F59E0B'),
            'tokens': _make_palette(
                bg_primary='#14100D', bg_mica='#191410', bg_secondary='#1E1813',
                bg_card='#2A211B', bg_card_secondary='#382C24', bg_elevated='#332820',
                bg_card_hover='#45362C', bg_card_active='#573E27', bg_input='#201914',
                border='#4D3C30', border_subtle='#3A2D24', border_hover='#FBBF24', border_focus='#F59E0B',
                accent='#D97706', accent_hover='#F59E0B', accent_pressed='#B45309', accent_light='#FCD34D',
                accent_bg='#3D2914', accent_violet='#FB923C', accent_violet_light='#FDBA74',
                accent_subtle='#422D16', nav_indicator='#FBBF24',
                text_primary='#FEFCE8', text_secondary='#E7D8C9', text_muted='#B8A392', text_disabled='#826F61',
                success='#4ADE80', success_bg='#193321', warning='#FBBF24', warning_bg='#423012',
                danger='#FB7185', danger_bg='#441B23', error='#EF4444', info='#38BDF8', info_bg='#1A3142',
                skeleton_base='#2E241D', skeleton_highlight='#403228',
                quick_access_bg='#332820', quick_access_hover='#45362B',
            ),
        },
        'dracula': {
            'id': 'dracula',
            'name': 'Dracula Studio',
            'desc': 'Geliştiricilerin favorisi yüksek kontrastlı mor & pembe koyu tema',
            'icon': '🧛',
            'is_dark': True,
            'is_glass': False,
            'swatches': ('#1E1F29', '#282A36', '#BD93F9'),
            'tokens': _make_palette(
                bg_primary='#1E1F29', bg_mica='#21222C', bg_secondary='#282A36',
                bg_card='#323546', bg_card_secondary='#3C4054', bg_elevated='#383B4E',
                bg_card_hover='#44475A', bg_card_active='#4E526B', bg_input='#262833',
                border='#4D5169', border_subtle='#3B3E52', border_hover='#BD93F9', border_focus='#FF79C6',
                accent='#8E6CE0', accent_hover='#BD93F9', accent_pressed='#7451CC', accent_light='#BD93F9',
                accent_bg='#362E52', accent_violet='#FF79C6', accent_violet_light='#FF9ED7',
                accent_subtle='#3B3459', nav_indicator='#FF79C6',
                text_primary='#F8F8F2', text_secondary='#D6D8E5', text_muted='#9EA4C0', text_disabled='#6272A4',
                success='#50FA7B', success_bg='#1D3D2C', warning='#F1FA8C', warning_bg='#3E3F24',
                danger='#FF5555', danger_bg='#472026', error='#FF5555', info='#8BE9FD', info_bg='#213B47',
                skeleton_base='#36394A', skeleton_highlight='#44475A',
                quick_access_bg='#393C4F', quick_access_hover='#474B63',
            ),
        },
        'oled': {
            'id': 'oled',
            'name': 'OLED Pure Black',
            'desc': 'Gerçek #000000 saf siyah zemin, ultra keskin kontrast',
            'icon': '🌑',
            'is_dark': True,
            'is_glass': False,
            'swatches': ('#000000', '#141418', '#22D3EE'),
            'tokens': _make_palette(
                bg_primary='#000000', bg_mica='#050507', bg_secondary='#0A0A0E',
                bg_card='#14141A', bg_card_secondary='#1D1D25', bg_elevated='#181820',
                bg_card_hover='#24242F', bg_card_active='#183340', bg_input='#0D0D12',
                border='#2A2A36', border_subtle='#1C1C24', border_hover='#22D3EE', border_focus='#06B6D4',
                accent='#06B6D4', accent_hover='#22D3EE', accent_pressed='#0891B2', accent_light='#67E8F9',
                accent_bg='#0D2B33', accent_violet='#A855F7', accent_violet_light='#D8B4FE',
                accent_subtle='#10333D', nav_indicator='#22D3EE',
                text_primary='#FFFFFF', text_secondary='#D4D4D8', text_muted='#A1A1AA', text_disabled='#71717A',
                success='#34D399', success_bg='#0B2920', warning='#FBBF24', warning_bg='#2E220D',
                danger='#FB7185', danger_bg='#33111C', error='#F43F5E', info='#22D3EE', info_bg='#0D2B33',
                skeleton_base='#16161C', skeleton_highlight='#24242E',
                quick_access_bg='#17171F', quick_access_hover='#242430',
            ),
        },
        'paper': {
            'id': 'paper',
            'name': 'Paper Light',
            'desc': 'Saf beyaz kartlar ve net safir mavi vurgularla gündüz modu',
            'icon': '☀️',
            'is_dark': False,
            'is_glass': False,
            'swatches': ('#EDF1F7', '#FFFFFF', '#2563EB'),
            'tokens': _make_palette(
                bg_primary='#E6ECF5', bg_mica='#F1F5FA', bg_secondary='#E1E8F3',
                bg_card='#FFFFFF', bg_card_secondary='#F4F7FC', bg_elevated='#FFFFFF',
                bg_card_hover='#EBF3FF', bg_card_active='#DBEAFE', bg_input='#FFFFFF',
                border='#C7D4E8', border_subtle='#DCE5F2', border_hover='#2563EB', border_focus='#2563EB',
                accent='#2563EB', accent_hover='#3B82F6', accent_pressed='#1D4ED8', accent_light='#1D4ED8',
                accent_bg='#DBEAFE', accent_violet='#7C3AED', accent_violet_light='#6D28D9',
                accent_subtle='#E0EDFF', nav_indicator='#2563EB',
                text_primary='#0F172A', text_secondary='#334155', text_muted='#475569', text_disabled='#94A3B8',
                success='#059669', success_bg='#D1FAE5', warning='#D97706', warning_bg='#FEF3C7',
                danger='#DC2626', danger_bg='#FEE2E2', error='#DC2626', info='#0284C7', info_bg='#E0F2FE',
                skeleton_base='#E2E8F0', skeleton_highlight='#F1F5F9',
                quick_access_bg='#FFFFFF', quick_access_hover='#E0EDFF',
            ),
        },
        'sand': {
            'id': 'sand',
            'name': 'Warm Sand',
            'desc': 'Yumuşak krem & kağıt tonlarında uzun okumaya uygun sıcak açık tema',
            'icon': '🏜️',
            'is_dark': False,
            'is_glass': False,
            'swatches': ('#F5EFE6', '#FBF8F3', '#C2410C'),
            'tokens': _make_palette(
                bg_primary='#EDE4D7', bg_mica='#F5EFE6', bg_secondary='#E8DDD0',
                bg_card='#FBF8F3', bg_card_secondary='#F3ECE1', bg_elevated='#FFFDF9',
                bg_card_hover='#F4E7D8', bg_card_active='#FDE6CE', bg_input='#FFFDF9',
                border='#D8C7B2', border_subtle='#E6DACB', border_hover='#C2410C', border_focus='#EA580C',
                accent='#C2410C', accent_hover='#EA580C', accent_pressed='#9A3412', accent_light='#9A3412',
                accent_bg='#FFEDD5', accent_violet='#B45309', accent_violet_light='#92400E',
                accent_subtle='#FDE8D3', nav_indicator='#EA580C',
                text_primary='#292018', text_secondary='#57483A', text_muted='#786655', text_disabled='#A89887',
                success='#15803D', success_bg='#DCFCE7', warning='#B45309', warning_bg='#FEF3C7',
                danger='#B91C1C', danger_bg='#FEE2E2', error='#B91C1C', info='#0369A1', info_bg='#E0F2FE',
                skeleton_base='#E8DDD0', skeleton_highlight='#F5EFE6',
                quick_access_bg='#FBF8F3', quick_access_hover='#FDE8D3',
            ),
        },
        'glass': {
            'id': 'glass',
            'name': 'Windows 11 Glass',
            'desc': 'Opsiyonel Windows 11 DWM Mica/Acrylic pencere çerçevesi + katı kartlar',
            'icon': '💎',
            'is_dark': True,
            'is_glass': True,
            'swatches': ('#070B12', '#16233A', '#0EA5E9'),
            'tokens': _make_palette(
                bg_primary='#070B12', bg_mica='#0B121E', bg_secondary='#10192B',
                bg_card='#16233A', bg_card_secondary='#1E2F4D', bg_elevated='#1B2B46',
                bg_card_hover='#24385A', bg_card_active='#29436E', bg_input='#0E1726',
                border='#293F66', border_subtle='#1F3150', border_hover='#38BDF8', border_focus='#60A5FA',
                accent='#0EA5E9', accent_hover='#38BDF8', accent_pressed='#0284C7', accent_light='#7DD3FC',
                accent_bg='#132A4A', accent_violet='#8B5CF6', accent_violet_light='#C4B5FD',
                accent_subtle='#173054', nav_indicator='#38BDF8',
                text_primary='#F8FAFC', text_secondary='#CBD5E1', text_muted='#94A3B8', text_disabled='#64748B',
                success='#34D399', success_bg='#0F332F', warning='#FBBF24', warning_bg='#332814',
                danger='#FB7185', danger_bg='#3B1829', error='#F43F5E', info='#38BDF8', info_bg='#132E4C',
                skeleton_base='#18263F', skeleton_highlight='#263B61',
                quick_access_bg='#1A2A46', quick_access_hover='#253B61',
            ),
        },
    }

    THEME_ORDER = [
        'obsidian', 'nordic', 'emerald', 'cyber', 'sunset',
        'dracula', 'oled', 'paper', 'sand', 'glass'
    ]

    # Geriye dönük uyumluluk (DARK / LIGHT doğrudan referansları için)
    DARK = THEMES['obsidian']['tokens']
    LIGHT = THEMES['paper']['tokens']

    @classmethod
    def normalize_theme_id(cls, mode_or_id: str) -> str:
        if not mode_or_id:
            return 'obsidian'
        key = str(mode_or_id).strip().lower()
        if key in cls.THEMES:
            return key
        if key == 'dark':
            return 'obsidian'
        if key == 'light':
            return 'paper'
        return 'obsidian'

    @classmethod
    def get_theme_meta(cls, mode_or_id: str = 'obsidian') -> dict:
        tid = cls.normalize_theme_id(mode_or_id)
        return cls.THEMES[tid]

    @classmethod
    def list_themes(cls) -> list:
        return [cls.THEMES[tid] for tid in cls.THEME_ORDER]

    @classmethod
    def is_dark(cls, mode_or_id: str = 'obsidian') -> bool:
        return bool(cls.get_theme_meta(mode_or_id)['is_dark'])

    @classmethod
    def is_light(cls, mode_or_id: str = 'obsidian') -> bool:
        return not cls.is_dark(mode_or_id)

    @classmethod
    def is_glass(cls, mode_or_id: str = 'obsidian') -> bool:
        return bool(cls.get_theme_meta(mode_or_id)['is_glass'])

    # --- TİPOGRAFİ & GÖMÜLÜ FONT SİSTEMİ ---
    _fonts_registered = False
    _active_font_preset = 'jakarta_inter'
    _font_cache_root = None

    FONT_PRESETS = {
        'jakarta_inter': {
            'id': 'jakarta_inter',
            'name': 'Plus Jakarta + Inter',
            'badge': '⭐ Önerilen',
            'desc': 'Referans tasarıma birebir modern SaaS tipografisi (gömülü TTF)',
            'display': 'Plus Jakarta Sans',
            'body': 'Inter',
            'mono': 'Cascadia Mono',
            'pil_bold': 'PlusJakartaSans-Bold.ttf',
            'pil_regular': 'Inter-Regular.ttf',
        },
        'segoe': {
            'id': 'segoe',
            'name': 'Segoe UI Variable',
            'badge': 'Win11',
            'desc': 'Windows 11 yerel ClearType yüksek netlikli sistem yazı tipi',
            'display': 'Segoe UI Variable Display',
            'body': 'Segoe UI Variable Text',
            'mono': 'Cascadia Code',
            'pil_bold': 'segoeuib.ttf',
            'pil_regular': 'segoeui.ttf',
        },
        'rubik': {
            'id': 'rubik',
            'name': 'Rubik Modern',
            'badge': 'Yumuşak',
            'desc': 'Hafif yuvarlatılmış, sıcak ve modern kontrol paneli görünümü',
            'display': 'Rubik',
            'body': 'Rubik',
            'mono': 'Cascadia Mono',
            'pil_bold': 'PlusJakartaSans-Bold.ttf',
            'pil_regular': 'Inter-Regular.ttf',
        },
        'bahnschrift': {
            'id': 'bahnschrift',
            'name': 'Bahnschrift DIN',
            'badge': 'Geometrik',
            'desc': 'Keskin mühendislik ve KPI rakamları için DIN geometrik stil',
            'display': 'Bahnschrift SemiBold',
            'body': 'Bahnschrift',
            'mono': 'Cascadia Mono',
            'pil_bold': 'bahnschrift.ttf',
            'pil_regular': 'bahnschrift.ttf',
        },
        'noto': {
            'id': 'noto',
            'name': 'Noto Sans',
            'badge': 'Minimal',
            'desc': 'Dengeli, sade ve tüm Türkçe karakterlerde ultra okunaklı',
            'display': 'Noto Sans',
            'body': 'Noto Sans',
            'mono': 'Cascadia Mono',
            'pil_bold': 'Inter-Bold.ttf',
            'pil_regular': 'Inter-Regular.ttf',
        },
    }
    FONT_PRESET_ORDER = ['jakarta_inter', 'segoe', 'rubik', 'bahnschrift', 'noto']

    @classmethod
    def _fonts_dir(cls) -> str:
        candidates = []
        if getattr(sys, 'frozen', False):
            meipass = getattr(sys, '_MEIPASS', None)
            if meipass:
                candidates.append(os.path.join(meipass, 'assets', 'fonts'))
            candidates.append(os.path.join(os.path.dirname(sys.executable), '_internal', 'assets', 'fonts'))
            candidates.append(os.path.join(os.path.dirname(sys.executable), 'assets', 'fonts'))
        candidates.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'fonts'))
        for p in candidates:
            if os.path.isdir(p):
                return p
        return candidates[-1]

    @classmethod
    def register_bundled_fonts(cls) -> int:
        """assets/fonts/ altındaki tüm .ttf dosyalarını Windows'ta özel (FR_PRIVATE) olarak kaydeder."""
        if cls._fonts_registered:
            return 0
        cls._fonts_registered = True
        fdir = cls._fonts_dir()
        if not os.path.isdir(fdir):
            return 0
        loaded = 0
        FR_PRIVATE = 0x10
        for fname in sorted(os.listdir(fdir)):
            if not fname.lower().endswith('.ttf'):
                continue
            fpath = os.path.join(fdir, fname)
            try:
                if os.name == 'nt':
                    ctypes.windll.gdi32.AddFontResourceExW(fpath, FR_PRIVATE, 0)
                if hasattr(ctk, 'FontManager'):
                    try:
                        ctk.FontManager.load_font(fpath)
                    except Exception:
                        pass
                loaded += 1
            except Exception:
                pass
        return loaded

    @classmethod
    def normalize_font_preset(cls, preset_id: str) -> str:
        k = (preset_id or '').strip().lower()
        return k if k in cls.FONT_PRESETS else 'jakarta_inter'

    @classmethod
    def set_font_preset(cls, preset_id: str):
        cls.register_bundled_fonts()
        cls._active_font_preset = cls.normalize_font_preset(preset_id)

    @classmethod
    def get_font_preset(cls) -> str:
        return cls._active_font_preset

    @classmethod
    def list_font_presets(cls) -> list:
        return [cls.FONT_PRESETS[pid] for pid in cls.FONT_PRESET_ORDER]

    @classmethod
    def display_font_family(cls) -> str:
        return cls.FONT_PRESETS[cls._active_font_preset]['display']

    @classmethod
    def body_font_family(cls) -> str:
        return cls.FONT_PRESETS[cls._active_font_preset]['body']

    @classmethod
    def mono_font_family(cls) -> str:
        return cls.FONT_PRESETS[cls._active_font_preset]['mono']

    @classmethod
    def get_pil_font_path(cls, bold: bool = True) -> str:
        meta = cls.FONT_PRESETS[cls._active_font_preset]
        fname = meta['pil_bold'] if bold else meta['pil_regular']
        bundled = os.path.join(cls._fonts_dir(), fname)
        if os.path.exists(bundled):
            return bundled
        return fname

    @classmethod
    def font(cls, size: int = 12, weight: str = "normal", family: str = None) -> ctk.CTkFont:
        """Paylaşımlı CTkFont önbelleği (Aktif Tk root örneğine ve seçili font presetine duyarlı)."""
        cls.register_bundled_fonts()
        if not family:
            resolved_family = cls.display_font_family() if (weight == "bold" and int(size) >= 15) else cls.body_font_family()
        elif family in ("display", "Segoe UI Variable Display"):
            resolved_family = cls.display_font_family()
        elif family in ("mono", "Consolas", "Cascadia Mono", "Cascadia Code"):
            resolved_family = cls.mono_font_family()
        else:
            resolved_family = family

        root_id = id(tk._default_root)
        if cls._font_cache_root != root_id:
            cls._font_cache.clear()
            cls._font_cache_root = root_id
        key = (root_id, cls._active_font_preset, resolved_family, int(size), str(weight))
        cached = cls._font_cache.get(key)
        if cached is not None:
            return cached
        f = ctk.CTkFont(family=resolved_family, size=size, weight=weight)
        cls._font_cache[key] = f
        return f

    @classmethod
    def get_colors(cls, mode='obsidian'):
        return cls.get_theme_meta(mode)['tokens']

    @classmethod
    def apply_appearance(cls, mode='obsidian'):
        if str(mode).lower() == 'system':
            ctk.set_appearance_mode("System")
        elif cls.is_dark(mode):
            ctk.set_appearance_mode("Dark")
        else:
            ctk.set_appearance_mode("Light")

    @classmethod
    def c(cls, token_name, current_mode='obsidian'):
        """Belirtilen tema için renk kodunu döndürür."""
        palette = cls.get_colors(current_mode)
        return palette.get(token_name, '#3B82F6')

    @staticmethod
    def hex_to_rgb(hex_color: str) -> tuple:
        h = (hex_color or '').lstrip('#')
        if len(h) == 3:
            h = ''.join(ch * 2 for ch in h)
        if len(h) != 6:
            return (59, 130, 246)
        try:
            return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
        except ValueError:
            return (59, 130, 246)

    @classmethod
    def hex_to_colorref(cls, hex_color: str) -> int:
        """#RRGGBB kodunu Windows DWM COLORREF (0x00BBGGRR) değerine çevirir."""
        r, g, b = cls.hex_to_rgb(hex_color)
        return (b << 16) | (g << 8) | r

    @staticmethod
    def rgb_to_hex(rgb: tuple) -> str:
        r = max(0, min(255, int(round(rgb[0]))))
        g = max(0, min(255, int(round(rgb[1]))))
        b = max(0, min(255, int(round(rgb[2]))))
        return f"#{r:02X}{g:02X}{b:02X}"

    @classmethod
    def interpolate_color(cls, start_hex: str, end_hex: str, t: float) -> str:
        t = max(0.0, min(1.0, float(t)))
        r1, g1, b1 = cls.hex_to_rgb(start_hex)
        r2, g2, b2 = cls.hex_to_rgb(end_hex)
        return cls.rgb_to_hex((
            r1 + (r2 - r1) * t,
            g1 + (g2 - g1) * t,
            b1 + (b2 - b1) * t
        ))

    @classmethod
    def file_badge_style(cls, filename: str, mode: str = 'obsidian') -> tuple:
        lower = (filename or "").lower()
        c = lambda tok: cls.c(tok, mode)
        dark = cls.is_dark(mode)
        if lower.endswith(('.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt')):
            return ("DOC", "📄", c('accent_light'), c('info_bg'))
        if lower.endswith(('.xls', '.xlsx', '.csv')):
            return ("XLS", "📊", c('success'), c('success_bg'))
        if lower.endswith(('.ppt', '.pptx')):
            return ("PPT", "📽️", c('warning'), c('warning_bg'))
        if lower.endswith(('.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp', '.svg')):
            return ("IMG", "🖼️", c('accent_violet_light'), '#261C4A' if dark else '#EDE9FE')
        if lower.endswith(('.mp4', '.mkv', '.avi', '.mov', '.webm')):
            return ("VID", "🎬", c('danger'), c('danger_bg'))
        if lower.endswith(('.mp3', '.wav', '.flac', '.ogg', '.m4a')):
            return ("AUD", "🎵", c('warning'), c('warning_bg'))
        if lower.endswith(('.zip', '.rar', '.7z', '.tar', '.gz')):
            return ("ARC", "🗄️", c('warning'), c('warning_bg'))
        if lower.endswith(('.py', '.js', '.ts', '.cpp', '.c', '.cs', '.html', '.css', '.json', '.ino')):
            return ("CODE", "💻", c('success'), c('success_bg'))
        if lower.endswith(('.exe', '.msi', '.bat')):
            return ("APP", "⚙️", c('accent_light'), c('info_bg'))
        if lower.endswith('.lnk'):
            return ("LNK", "🔗", c('text_secondary'), c('bg_card_secondary'))
        return ("FILE", "📄", c('text_secondary'), c('bg_card_secondary'))
