"""
High-Speed 2-Tier Thumbnail Engine (L1 LRU + L2 Persistent WebP Disk Cache + 4-Worker STA COM Pool V2.2)
Features:
- L1 OrderedDict LRU in-memory caches (strict caps, zero unbounded memory growth)
- L2 persistent WebP disk cache keyed by content signature (path + size + mtime_ns + dimensions + theme)
- 4 parallel STA-COM worker threads (CoInitializeEx) for blazing-fast video & image gallery loading
- Strict 64-bit ctypes argtypes/restype and try/finally GDI & COM resource cleanup
- Generation token cancellation so switching filters/pages drops stale requests immediately
"""

import os
import ctypes
from ctypes import wintypes
import hashlib
import threading
import queue
import tkinter as tk
from collections import OrderedDict
from PIL import Image, ImageDraw
import customtkinter as ctk
from animation import UIBridge
from config import get_cache_dir
from theme import FluentTheme

ole32 = ctypes.windll.ole32
shell32 = ctypes.windll.shell32
gdi32 = ctypes.windll.gdi32
user32 = ctypes.windll.user32

# 64-bit güvenli ctypes imzaları
try:
    user32.GetDC.argtypes = [wintypes.HWND]
    user32.GetDC.restype = wintypes.HDC
    user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
    user32.ReleaseDC.restype = ctypes.c_int
    gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
    gdi32.DeleteObject.restype = wintypes.BOOL
    gdi32.GetObjectW.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p]
    gdi32.GetObjectW.restype = ctypes.c_int
    gdi32.GetDIBits.argtypes = [
        wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT,
        ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT
    ]
    gdi32.GetDIBits.restype = ctypes.c_int
except Exception:
    pass

try:
    ole32.CoInitialize(None)
except Exception:
    pass


class SIZE(ctypes.Structure):
    _fields_ = [('cx', wintypes.LONG), ('cy', wintypes.LONG)]


class GUID(ctypes.Structure):
    _fields_ = [
        ('Data1', wintypes.DWORD),
        ('Data2', wintypes.WORD),
        ('Data3', wintypes.WORD),
        ('Data4', wintypes.BYTE * 8)
    ]


IID_IShellItemImageFactory = GUID(
    0xbcc18b79, 0xba16, 0x442f,
    (wintypes.BYTE * 8)(0x80, 0xc4, 0x8a, 0x59, 0xc3, 0x0c, 0x46, 0x3b)
)


class BITMAP(ctypes.Structure):
    _fields_ = [
        ('bmType', wintypes.LONG),
        ('bmWidth', wintypes.LONG),
        ('bmHeight', wintypes.LONG),
        ('bmWidthBytes', wintypes.LONG),
        ('bmPlanes', wintypes.WORD),
        ('bmBitsPixel', wintypes.WORD),
        ('bmBits', ctypes.c_void_p)
    ]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ('biSize', wintypes.DWORD),
        ('biWidth', wintypes.LONG),
        ('biHeight', wintypes.LONG),
        ('biPlanes', wintypes.WORD),
        ('biBitCount', wintypes.WORD),
        ('biCompression', wintypes.DWORD),
        ('biSizeImage', wintypes.DWORD),
        ('biXPelsPerMeter', wintypes.LONG),
        ('biYPelsPerMeter', wintypes.LONG),
        ('biClrUsed', wintypes.DWORD),
        ('biClrImportant', wintypes.DWORD)
    ]


class ThumbnailEngine:
    _memory_cache = OrderedDict()   # (root_id, content_key) -> CTkImage (LRU max 180)
    _pil_cache = OrderedDict()      # content_key -> PIL.Image (LRU max 200)
    _placeholder_cache = {}         # (root_id, w, h, is_video, theme_id) -> CTkImage
    _lock = threading.Lock()
    MAX_MEMORY_ITEMS = 180
    MAX_PIL_ITEMS = 200

    SUPPORTED_VIDEO = {'.mp4', '.mkv', '.avi', '.mov', '.wmv', '.webm', '.flv', '.m4v'}
    SUPPORTED_IMAGE = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp', '.ico', '.tiff'}
    SUPPORTED_MEDIA = SUPPORTED_VIDEO | SUPPORTED_IMAGE

    @classmethod
    def _root_id(cls) -> int:
        return id(tk._default_root) if tk._default_root is not None else 0

    @classmethod
    def _thumb_disk_dir(cls) -> str:
        d = os.path.join(get_cache_dir(), "thumbs")
        os.makedirs(d, exist_ok=True)
        return d

    @classmethod
    def _bg_rgb_for_theme(cls, theme_mode: str = 'obsidian') -> tuple:
        r, g, b = FluentTheme.hex_to_rgb(FluentTheme.c('bg_secondary', theme_mode))
        return (r, g, b, 255)

    @classmethod
    def _content_key(cls, file_path: str, width: int, height: int, theme_mode: str = 'obsidian') -> str:
        norm = os.path.normcase(os.path.normpath(file_path)) if file_path else ""
        try:
            st = os.stat(file_path)
            sz = st.st_size
            mt = getattr(st, 'st_mtime_ns', int(st.st_mtime * 1e9))
        except OSError:
            sz, mt = 0, 0
        bg_hex = FluentTheme.c('bg_secondary', theme_mode)
        raw = f"{norm}|{sz}|{mt}|{width}x{height}|{bg_hex}".encode('utf-8', errors='ignore')
        return hashlib.blake2b(raw, digest_size=12).hexdigest()

    @classmethod
    def _disk_path_for_key(cls, key: str) -> str:
        sub = os.path.join(cls._thumb_disk_dir(), key[:2])
        os.makedirs(sub, exist_ok=True)
        return os.path.join(sub, f"{key}.webp")

    @classmethod
    def _put_lru(cls, cache: OrderedDict, key, val, limit: int):
        cache[key] = val
        cache.move_to_end(key)
        while len(cache) > limit:
            cache.popitem(last=False)

    @classmethod
    def is_media_file(cls, path):
        _, ext = os.path.splitext(path.lower())
        return ext in cls.SUPPORTED_MEDIA

    @classmethod
    def is_video(cls, path):
        _, ext = os.path.splitext(path.lower())
        return ext in cls.SUPPORTED_VIDEO

    @classmethod
    def get_placeholder(cls, target_width=160, target_height=100, is_video=False, theme_mode='obsidian'):
        rid = cls._root_id()
        tid = FluentTheme.normalize_theme_id(theme_mode)
        key = (rid, target_width, target_height, bool(is_video), tid)
        with cls._lock:
            if key in cls._placeholder_cache:
                return cls._placeholder_cache[key]

        bg_rgba = cls._bg_rgb_for_theme(tid)
        acc_rgb = FluentTheme.hex_to_rgb(FluentTheme.c('accent' if is_video else 'text_muted', tid))
        fg_rgba = (*acc_rgb, 185)

        canvas = Image.new('RGBA', (target_width, target_height), bg_rgba)
        draw = ImageDraw.Draw(canvas)
        cx, cy = target_width // 2, target_height // 2

        if is_video:
            r = 18
            draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=fg_rgba, width=2)
            draw.polygon([(cx - 5, cy - 8), (cx - 5, cy + 8), (cx + 9, cy)], fill=fg_rgba)
        else:
            w2, h2 = 18, 14
            draw.rectangle((cx - w2, cy - h2, cx + w2, cy + h2), outline=fg_rgba, width=2)
            draw.polygon([(cx - 12, cy + 10), (cx - 3, cy - 2), (cx + 4, cy + 6), (cx + 9, cy + 1), (cx + 14, cy + 10)], fill=fg_rgba)

        ctk_img = ctk.CTkImage(light_image=canvas, dark_image=canvas, size=(target_width, target_height))
        with cls._lock:
            cls._placeholder_cache[key] = ctk_img
        return ctk_img

    @classmethod
    def get_Cached_Sync(cls, file_path, target_width=160, target_height=100, theme_mode='obsidian'):
        ckey = cls._content_key(file_path, target_width, target_height, theme_mode)
        rid = cls._root_id()
        mkey = (rid, ckey)
        with cls._lock:
            if mkey in cls._memory_cache:
                cls._memory_cache.move_to_end(mkey)
                return cls._memory_cache[mkey]
            pil_img = cls._pil_cache.get(ckey)
            if pil_img is not None:
                cls._pil_cache.move_to_end(ckey)
        if pil_img is not None:
            ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(target_width, target_height))
            with cls._lock:
                cls._put_lru(cls._memory_cache, mkey, ctk_img, cls.MAX_MEMORY_ITEMS)
            return ctk_img
        return None

    @classmethod
    def extract_pil_thumbnail(cls, file_path, target_width=160, target_height=100, theme_mode='obsidian'):
        """
        Arka plan thread-safe 2-katmanlı küçük resim üretici:
        L1 RAM LRU -> L2 Disk WebP -> Windows Shell / PIL -> L2 WebP'ye kaydet.
        """
        ckey = cls._content_key(file_path, target_width, target_height, theme_mode)
        with cls._lock:
            if ckey in cls._pil_cache:
                cls._pil_cache.move_to_end(ckey)
                return cls._pil_cache[ckey]

        # L2 Kalıcı WebP Disk Önbelleği kontrolü
        disk_path = cls._disk_path_for_key(ckey)
        if os.path.exists(disk_path):
            try:
                with Image.open(disk_path) as cached_im:
                    loaded = cached_im.convert('RGBA')
                with cls._lock:
                    cls._put_lru(cls._pil_cache, ckey, loaded, cls.MAX_PIL_ITEMS)
                return loaded
            except Exception:
                pass

        bg_rgba = cls._bg_rgb_for_theme(theme_mode)
        img = cls._extract_shell_image(file_path, target_width, target_height, bg_rgba=bg_rgba)
        if not img:
            img = cls._extract_pil_image(file_path, target_width, target_height, bg_rgba=bg_rgba)

        if img is not None:
            # L2 WebP disk önbelleğine atomik kaydet
            try:
                tmp_p = disk_path + ".tmp"
                img.convert('RGB').save(tmp_p, format='WEBP', quality=82, method=4)
                os.replace(tmp_p, disk_path)
            except Exception:
                pass
            with cls._lock:
                cls._put_lru(cls._pil_cache, ckey, img, cls.MAX_PIL_ITEMS)
        return img

    @classmethod
    def get_thumbnail(cls, file_path, target_width=160, target_height=110, theme_mode='obsidian'):
        cached = cls.get_Cached_Sync(file_path, target_width, target_height, theme_mode=theme_mode)
        if cached is not None:
            return cached

        img = cls.extract_pil_thumbnail(file_path, target_width, target_height, theme_mode=theme_mode)
        if img:
            ckey = cls._content_key(file_path, target_width, target_height, theme_mode)
            mkey = (cls._root_id(), ckey)
            ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(target_width, target_height))
            with cls._lock:
                cls._put_lru(cls._memory_cache, mkey, ctk_img, cls.MAX_MEMORY_ITEMS)
            return ctk_img
        return None

    @classmethod
    def _extract_shell_image(cls, file_path, width, height, bg_rgba=(19, 24, 34, 255)):
        if not file_path or not os.path.exists(file_path):
            return None
        p_factory = ctypes.c_void_p()
        hbitmap = wintypes.HBITMAP()
        hdc = None
        vtable = None
        try:
            hr = shell32.SHCreateItemFromParsingName(
                file_path, None,
                ctypes.byref(IID_IShellItemImageFactory),
                ctypes.byref(p_factory)
            )
            if hr != 0 or not p_factory:
                return None

            vtable = ctypes.cast(p_factory, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            GetImage_proto = ctypes.WINFUNCTYPE(
                ctypes.c_long, ctypes.c_void_p, SIZE, ctypes.c_ulong, ctypes.POINTER(wintypes.HBITMAP)
            )
            GetImage = GetImage_proto(vtable[3])

            size = SIZE(width * 2, height * 2)
            hr_img = GetImage(p_factory, size, 0x00, ctypes.byref(hbitmap))
            if hr_img != 0 or not hbitmap:
                return None

            bmp = BITMAP()
            if gdi32.GetObjectW(hbitmap, ctypes.sizeof(bmp), ctypes.byref(bmp)) == 0:
                return None
            if bmp.bmWidth <= 0 or bmp.bmHeight <= 0:
                return None

            hdc = user32.GetDC(0)
            if not hdc:
                return None

            bmi = BITMAPINFOHEADER()
            bmi.biSize = ctypes.sizeof(BITMAPINFOHEADER)
            bmi.biWidth = bmp.bmWidth
            bmi.biHeight = -bmp.bmHeight
            bmi.biPlanes = 1
            bmi.biBitCount = 32
            bmi.biCompression = 0

            buf_size = bmp.bmWidth * bmp.bmHeight * 4
            buffer = (ctypes.c_char * buf_size)()
            scanlines = gdi32.GetDIBits(hdc, hbitmap, 0, bmp.bmHeight, buffer, ctypes.byref(bmi), 0)
            if scanlines == 0:
                return None

            raw_img = Image.frombuffer('RGBA', (bmp.bmWidth, bmp.bmHeight), buffer, 'raw', 'BGRA', 0, 1).copy()
            raw_img.thumbnail((width, height), Image.Resampling.LANCZOS)

            canvas = Image.new('RGBA', (width, height), bg_rgba)
            offset_x = (width - raw_img.width) // 2
            offset_y = (height - raw_img.height) // 2
            canvas.paste(raw_img, (offset_x, offset_y), raw_img if raw_img.mode == 'RGBA' else None)
            return canvas
        except Exception:
            return None
        finally:
            if hdc:
                try:
                    user32.ReleaseDC(0, hdc)
                except Exception:
                    pass
            if hbitmap and hbitmap.value:
                try:
                    gdi32.DeleteObject(hbitmap)
                except Exception:
                    pass
            if p_factory and p_factory.value and vtable is not None:
                try:
                    Release_proto = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)
                    Release_proto(vtable[2])(p_factory)
                except Exception:
                    pass

    @classmethod
    def _extract_pil_image(cls, file_path, width, height, bg_rgba=(19, 24, 34, 255)):
        try:
            with Image.open(file_path) as img:
                try:
                    img.draft('RGB', (width * 2, height * 2))
                except Exception:
                    pass
                img = img.convert('RGBA')
                img.thumbnail((width, height), Image.Resampling.LANCZOS)
                canvas = Image.new('RGBA', (width, height), bg_rgba)
                offset_x = (width - img.width) // 2
                offset_y = (height - img.height) // 2
                canvas.paste(img, (offset_x, offset_y), img)
                return canvas
        except Exception:
            return None


class AsyncThumbnailLoader:
    _queue = queue.Queue()
    _workers_started = False
    _lock = threading.Lock()
    _generation = 0
    _inflight = set()
    WORKER_COUNT = 4

    @classmethod
    def clear_pending(cls):
        """Sayfa/filtre/tema değiştiğinde eski nesil istekleri anında geçersiz kılar."""
        with cls._lock:
            cls._generation += 1
            cls._inflight.clear()
        try:
            while not cls._queue.empty():
                cls._queue.get_nowait()
                cls._queue.task_done()
        except Exception:
            pass

    @classmethod
    def request_thumbnail(cls, file_path, width, height, callback, theme_mode='obsidian'):
        cached = ThumbnailEngine.get_Cached_Sync(file_path, width, height, theme_mode=theme_mode)
        if cached is not None:
            if callable(callback):
                callback(cached)
            return

        cls._ensure_workers()
        with cls._lock:
            gen = cls._generation
            dedup = (gen, file_path, width, height, theme_mode)
            if dedup in cls._inflight:
                return
            cls._inflight.add(dedup)
        cls._queue.put((gen, file_path, width, height, theme_mode, callback))

    @classmethod
    def _ensure_workers(cls):
        with cls._lock:
            if not cls._workers_started:
                cls._workers_started = True
                for _ in range(cls.WORKER_COUNT):
                    threading.Thread(target=cls._worker_loop, daemon=True).start()

    @classmethod
    def _worker_loop(cls):
        co_ok = False
        try:
            ole32.CoInitialize(None)
            co_ok = True
        except Exception:
            pass

        try:
            while True:
                try:
                    gen, file_path, width, height, theme_mode, callback = cls._queue.get()
                    try:
                        if gen != cls._generation:
                            continue
                        pil_img = ThumbnailEngine.extract_pil_thumbnail(
                            file_path, width, height, theme_mode=theme_mode
                        )
                        if gen != cls._generation:
                            continue
                        if callback:
                            ckey = ThumbnailEngine._content_key(file_path, width, height, theme_mode)

                            def _deliver(g=gen, ck=ckey, w=width, h=height, img=pil_img, cb=callback):
                                if g != cls._generation:
                                    return
                                try:
                                    if img is not None:
                                        mkey = (ThumbnailEngine._root_id(), ck)
                                        with ThumbnailEngine._lock:
                                            ctk_img = ThumbnailEngine._memory_cache.get(mkey)
                                            if ctk_img is None:
                                                ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(w, h))
                                                ThumbnailEngine._put_lru(
                                                    ThumbnailEngine._memory_cache,
                                                    mkey,
                                                    ctk_img,
                                                    ThumbnailEngine.MAX_MEMORY_ITEMS
                                                )
                                        cb(ctk_img)
                                    else:
                                        cb(None)
                                except Exception:
                                    pass

                            UIBridge.post(_deliver)
                    finally:
                        with cls._lock:
                            cls._inflight.discard((gen, file_path, width, height, theme_mode))
                        cls._queue.task_done()
                except Exception:
                    pass
        finally:
            if co_ok:
                try:
                    ole32.CoUninitialize()
                except Exception:
                    pass
