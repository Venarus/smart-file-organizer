"""
Storage Analyzer Engine (SQLite FastIndex + Iterative os.scandir + Top 15 V2.2)
Features:
- Thread-safe RLock & real TTL validation (_timestamp)
- Atomic JSON cache write inside get_data_dir()
- Uses FastIndex (SQLite WAL) for instant aggregation when indexed, or fast iterative
  os.scandir() + heapq.nlargest(15) fallback without full O(N log N) sorting
"""

import os
import json
import time
import heapq
import threading
from config import get_data_dir
from fast_index import FastIndex


class StorageAnalyzer:
    _lock = threading.RLock()
    _cache = {}
    _cache_time = 0.0
    CACHE_TTL = 300.0  # 5 dakika

    IGNORED_DIRS = {
        '.git', '.svn', '.hg', 'node_modules', '__pycache__',
        '.vs', '.vscode', '.idea', 'venv', 'env', '.cache'
    }

    @classmethod
    def _cache_file(cls) -> str:
        return os.path.join(get_data_dir(), 'storage_cache.json')

    @staticmethod
    def format_bytes(size_bytes):
        size_bytes = float(size_bytes or 0)
        if size_bytes < 1024:
            return f"{int(size_bytes)} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f} KB"
        elif size_bytes < 1024 * 1024 * 1024:
            return f"{size_bytes / (1024 * 1024):.1f} MB"
        elif size_bytes < 1024 * 1024 * 1024 * 1024:
            return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"
        else:
            return f"{size_bytes / (1024 * 1024 * 1024 * 1024):.2f} TB"

    _format_bytes = format_bytes

    @classmethod
    def load_persisted_cache(cls):
        """Kayıtlı disk önbelleğini gerçek zaman damgası (TTL) kontrolü ile yükler."""
        cache_path = cls._cache_file()
        if not os.path.exists(cache_path):
            return None
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            base_folder = data.get('_base_folder', '')
            saved_ts = float(data.get('_timestamp', 0.0))
            if base_folder and os.path.exists(base_folder):
                with cls._lock:
                    cls._cache[base_folder] = data
                    cls._cache_time = saved_ts if saved_ts > 0 else os.path.getmtime(cache_path)
                return data
        except Exception:
            pass
        return None

    @classmethod
    def save_persisted_cache(cls, base_folder, data):
        """Hesaplanan önbelleği atomik olarak (*.tmp + os.replace) diske yazar."""
        cache_path = cls._cache_file()
        tmp_path = cache_path + ".tmp"
        try:
            payload = dict(data)
            payload['_base_folder'] = base_folder
            payload['_timestamp'] = time.time()
            with open(tmp_path, 'w', encoding='utf-8') as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, cache_path)
        except Exception:
            try:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
            except Exception:
                pass

    @classmethod
    def invalidate_cache(cls):
        with cls._lock:
            cls._cache.clear()
            cls._cache_time = 0.0
        cache_path = cls._cache_file()
        if os.path.exists(cache_path):
            try:
                os.remove(cache_path)
            except Exception:
                pass

    @classmethod
    def analyze_folder(cls, base_folder, force_refresh=False):
        now = time.time()
        with cls._lock:
            if not force_refresh and base_folder in cls._cache and (now - cls._cache_time < cls.CACHE_TTL):
                return cls._cache[base_folder]

        if not force_refresh:
            persisted = cls.load_persisted_cache()
            if persisted and persisted.get('_base_folder') == base_folder:
                if (now - cls._cache_time) < cls.CACHE_TTL:
                    return persisted

        if not base_folder or not os.path.exists(base_folder):
            return {
                'total_size_bytes': 0,
                'total_size_human': '0 B',
                'total_files': 0,
                'total_dirs': 0,
                'categories': [],
                'category_map': {},
                'extensions': [],
                'largest_files': []
            }

        # SQLite FastIndex hazırsa veya zorunlu senkron ile anında hesapla
        try:
            if force_refresh or not FastIndex.has_root(base_folder):
                FastIndex.sync_root(base_folder, force=False)
            result = FastIndex.get_storage_summary(base_folder)
            with cls._lock:
                cls._cache[base_folder] = result
                cls._cache_time = time.time()
            cls.save_persisted_cache(base_folder, result)
            return result
        except Exception:
            pass

        # Yedek hızlı iteratif os.scandir() + heapq.nlargest(15)
        total_size = 0
        total_files = 0
        total_dirs = 0
        cat_stats = {}
        ext_stats = {}
        top_heap = []  # min-heap of (size, path, name, category)
        norm_base = os.path.normpath(base_folder)
        stack = [norm_base]

        while stack:
            cur = stack.pop()
            rel = os.path.relpath(cur, norm_base)
            top_cat = rel.split(os.sep)[0] if rel != '.' else 'Kök Klasör'
            try:
                with os.scandir(cur) as it:
                    for entry in it:
                        name = entry.name
                        if name.startswith('.'):
                            continue
                        try:
                            if entry.is_symlink():
                                continue
                            if entry.is_dir(follow_symlinks=False):
                                if name.lower() not in cls.IGNORED_DIRS:
                                    total_dirs += 1
                                    stack.append(entry.path)
                            elif entry.is_file(follow_symlinks=False):
                                sz = entry.stat(follow_symlinks=False).st_size
                                total_size += sz
                                total_files += 1
                                c_rec = cat_stats.setdefault(top_cat, [0, 0])
                                c_rec[0] += sz
                                c_rec[1] += 1
                                _, ext = os.path.splitext(name.lower())
                                ext = ext or '(Uzantısız)'
                                e_rec = ext_stats.setdefault(ext, [0, 0])
                                e_rec[0] += sz
                                e_rec[1] += 1
                                if len(top_heap) < 15:
                                    heapq.heappush(top_heap, (sz, entry.path, name, top_cat))
                                elif sz > top_heap[0][0]:
                                    heapq.heapreplace(top_heap, (sz, entry.path, name, top_cat))
                        except OSError:
                            continue
            except OSError:
                continue

        categories = []
        category_map = {}
        for cname, (sz, cnt) in sorted(cat_stats.items(), key=lambda x: x[1][0], reverse=True):
            pct = round((sz / total_size * 100.0), 1) if total_size > 0 else 0.0
            obj = {'name': cname, 'size_bytes': sz, 'size_human': cls._format_bytes(sz), 'count': cnt, 'percentage': pct}
            categories.append(obj)
            category_map[cname] = obj

        extensions = []
        for ename, (sz, cnt) in sorted(ext_stats.items(), key=lambda x: x[1][0], reverse=True)[:12]:
            pct = round((sz / total_size * 100.0), 1) if total_size > 0 else 0.0
            extensions.append({'ext': ename, 'size_bytes': sz, 'size_human': cls._format_bytes(sz), 'count': cnt, 'percentage': pct})

        largest_files = [
            {'size_bytes': sz, 'size_human': cls._format_bytes(sz), 'path': p, 'name': n, 'category': c}
            for sz, p, n, c in sorted(top_heap, reverse=True)
        ]

        result = {
            'total_size_bytes': total_size,
            'total_size_human': cls._format_bytes(total_size),
            'total_files': total_files,
            'total_dirs': total_dirs,
            'categories': categories,
            'category_map': category_map,
            'extensions': extensions,
            'largest_files': largest_files
        }
        with cls._lock:
            cls._cache[base_folder] = result
            cls._cache_time = time.time()
        cls.save_persisted_cache(base_folder, result)
        return result


StorageAnalyzer.load_persisted_cache()
