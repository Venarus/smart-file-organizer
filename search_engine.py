"""
Semantic & Smart File Search Engine (SQLite WAL + FTS5 + Incremental os.scandir V2.2)
Features:
- Sub-millisecond FTS5 search with Turkish character folding (ı/İ/I -> i, ş -> s, etc.)
- Trigram infix matching across 50,000+ files
- Background incremental sync without blocking the UI thread
- Safe os.scandir fallback when index is warming up
"""

import os
import time
import threading
import subprocess
from datetime import datetime, timedelta
from fast_index import FastIndex, tr_fold


class SearchEngine:
    IGNORED_DIRS = {
        '.git', '.svn', '.hg', 'node_modules', '__pycache__',
        '.vs', '.vscode', '.idea', 'venv', 'env', '.cache'
    }

    _index = []
    _indexed_base = None
    _index_time = 0
    _indexing_lock = threading.Lock()
    _is_indexing = False
    INDEX_TTL = 180.0

    @classmethod
    def invalidate_index(cls):
        with cls._indexing_lock:
            cls._index = []
            cls._index_time = 0

    @classmethod
    def build_index_async(cls, base_folder):
        """Arka planda SQLite artımlı indeksini sessizce günceller."""
        FastIndex.sync_root_async(base_folder, force=False)

    @classmethod
    def get_or_build_index(cls, base_folder, force=False):
        FastIndex.sync_root(base_folder, force=force)
        return cls._index

    @classmethod
    def search(cls, base_folder, query="", category="Tümü", extension="Tümü", date_filter="Tümü", size_filter="Tümü"):
        if not base_folder or not os.path.exists(base_folder):
            return []

        # SQLite FastIndex hazırsa 1-2 ms içinde anında ara + arka planda taze tut
        if FastIndex.has_root(base_folder):
            FastIndex.sync_root_async(base_folder, force=False)
            return FastIndex.search(
                base_folder=base_folder,
                query=query,
                category=category,
                extension=extension,
                date_filter=date_filter,
                size_filter=size_filter,
                limit=150
            )

        # İlk aramada arka planda SQLite indeksini kur ve hızlı os.scandir araması yap
        FastIndex.sync_root_async(base_folder, force=False)
        return cls._search_disk(base_folder, query, category, extension, date_filter, size_filter)

    @classmethod
    def _search_disk(cls, base_folder, query="", category="Tümü", extension="Tümü", date_filter="Tümü", size_filter="Tümü"):
        results = []
        now = time.time()
        q_terms = [t for t in tr_fold(query or "").split() if t]

        time_threshold = None
        if date_filter == "Bugün":
            time_threshold = now - 86400
        elif date_filter == "Bu Hafta":
            time_threshold = now - 7 * 86400
        elif date_filter == "Bu Ay":
            time_threshold = now - 30 * 86400

        target_ext = extension.lower().strip() if extension != "Tümü" else None
        target_cat = tr_fold(category) if category != "Tümü" else None
        norm_base = os.path.normpath(base_folder)

        stack = [norm_base]
        while stack and len(results) < 150:
            cur = stack.pop()
            rel_folder = os.path.relpath(cur, norm_base)
            top_cat = rel_folder.split(os.sep)[0] if rel_folder != '.' else 'Kök'
            folded_rel = tr_fold(rel_folder)

            if target_cat and cur != norm_base and target_cat not in tr_fold(top_cat):
                continue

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
                                    stack.append(entry.path)
                            elif entry.is_file(follow_symlinks=False):
                                if target_ext and not name.lower().endswith(target_ext):
                                    continue
                                if q_terms:
                                    folded_name = tr_fold(name)
                                    if not all((t in folded_name or t in folded_rel) for t in q_terms):
                                        continue
                                st = entry.stat(follow_symlinks=False)
                                if time_threshold and st.st_mtime < time_threshold:
                                    continue
                                sz = st.st_size
                                if size_filter == "< 1 MB" and sz >= 1048576:
                                    continue
                                elif size_filter == "1 MB - 50 MB" and (sz < 1048576 or sz > 52428800):
                                    continue
                                elif size_filter == "> 50 MB" and sz <= 52428800:
                                    continue

                                results.append({
                                    'name': name,
                                    'path': entry.path,
                                    'rel_path': os.path.relpath(entry.path, norm_base),
                                    'category': top_cat,
                                    'size_bytes': sz,
                                    'size_human': cls._format_bytes(sz),
                                    'mtime': st.st_mtime,
                                    'modified': datetime.fromtimestamp(st.st_mtime).strftime('%Y-%m-%d %H:%M')
                                })
                                if len(results) >= 150:
                                    break
                        except OSError:
                            continue
            except OSError:
                continue

        return results

    @staticmethod
    def _format_bytes(size_bytes):
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f} KB"
        elif size_bytes < 1024 * 1024 * 1024:
            return f"{size_bytes / (1024 * 1024):.1f} MB"
        else:
            return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"

    @staticmethod
    def open_file(file_path):
        if os.path.exists(file_path):
            try:
                os.startfile(file_path)
                return True
            except Exception as e:
                print(f"Dosya açma hatası: {e}")
        return False

    @staticmethod
    def reveal_in_explorer(file_path):
        if os.path.exists(file_path):
            try:
                subprocess.Popen(['explorer', '/select,', os.path.normpath(file_path)])
                return True
            except Exception as e:
                print(f"Gezginde gösterme hatası: {e}")
        return False
