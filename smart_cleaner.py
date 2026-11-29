"""
Smart File Organizer v2.2 — One-Click Smart Cleanup Scanner (smart_cleaner.py)
Safely analyzes user folders for:
1. Large files (>= threshold MB, default 100 MB)
2. Stale downloads (untouched >= threshold days, default 30 days)
3. Empty directories (protecting .git / code / engineering projects)
4. Exact duplicate files (fast size pre-filter + SHA-256 verification)

CRITICAL SAFETY RULE:
This engine NEVER deletes files directly. UI actions always route through
FileOperationManager.move_to_recycle_bin() for 100% reversible cleanup.
"""

import os
import time
import hashlib
from collections import defaultdict
from config import DEFAULT_DOWNLOADS
from storage_analyzer import StorageAnalyzer

PROTECTED_DIR_NAMES = {
    '.git', '.svn', '.hg', 'node_modules', '__pycache__', '.venv', 'venv',
    '.idea', '.vscode', 'windows', 'program files', 'program files (x86)',
    'appdata', '$recycle.bin', 'system volume information'
}


def _sha256_file(path: str, max_chunk: int = 1024 * 1024) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(max_chunk)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


class SmartCleanerEngine:
    @classmethod
    def scan(
        cls,
        roots: list,
        downloads_dir: str = None,
        large_mb: int = 100,
        stale_days: int = 30,
        max_items_per_group: int = 80
    ) -> dict:
        """
        Verilen klasörlerde büyük dosyalar, eski indirilenler, boş klasörler ve
        birebir kopyaları güvenli (salt-okunur) şekilde tarar.
        """
        t0 = time.perf_counter()
        large_bytes = max(1, int(large_mb)) * 1024 * 1024
        stale_cutoff = time.time() - (max(1, int(stale_days)) * 86400)
        dl_dir = downloads_dir if downloads_dir is not None else DEFAULT_DOWNLOADS

        large_files = []
        stale_downloads = []
        empty_dirs = []
        size_groups = defaultdict(list)

        clean_roots = []
        seen_roots = set()
        for r in (roots or []):
            if r and os.path.isdir(r):
                nr = os.path.normcase(os.path.normpath(r))
                if nr not in seen_roots:
                    seen_roots.add(nr)
                    clean_roots.append(os.path.normpath(r))

        scanned_files = 0
        for root in clean_roots:
            for dirpath, dirnames, filenames in os.walk(root):
                # Korumalı sistem ve proje klasörlerine inme
                dirnames[:] = [
                    d for d in dirnames
                    if d.lower() not in PROTECTED_DIR_NAMES and not d.startswith('.')
                ]

                # Boş alt klasör kontrolü (kök klasörün kendisi asla listelenmez)
                if os.path.normcase(dirpath) != os.path.normcase(root):
                    if not dirnames and not filenames:
                        empty_dirs.append({
                            "path": dirpath,
                            "name": os.path.basename(dirpath),
                            "parent": os.path.dirname(dirpath),
                            "size_bytes": 0,
                            "size_human": "Boş Klasör",
                        })

                for fn in filenames:
                    if fn.startswith('.') or fn.lower() in ('desktop.ini', 'thumbs.db'):
                        continue
                    fp = os.path.join(dirpath, fn)
                    try:
                        st = os.stat(fp)
                    except OSError:
                        continue
                    sz = st.st_size
                    scanned_files += 1
                    if scanned_files % 200 == 0:
                        time.sleep(0.001)

                    if sz >= large_bytes:
                        large_files.append({
                            "path": fp,
                            "name": fn,
                            "parent": os.path.basename(dirpath),
                            "size_bytes": sz,
                            "size_human": StorageAnalyzer.format_bytes(sz),
                            "mtime": st.st_mtime,
                        })

                    if sz > 0:
                        size_groups[sz].append((fp, fn, dirpath, st.st_mtime))

        # Eski İndirilenler taraması (yalnızca İndirilenler üst seviyesi)
        if dl_dir and os.path.isdir(dl_dir):
            try:
                with os.scandir(dl_dir) as it:
                    for e in it:
                        if not e.is_file(follow_symlinks=False):
                            continue
                        if e.name.startswith('.') or e.name.lower() in ('desktop.ini', 'thumbs.db'):
                            continue
                        try:
                            st = e.stat(follow_symlinks=False)
                        except OSError:
                            continue
                        if st.st_mtime <= stale_cutoff:
                            days_old = int((time.time() - st.st_mtime) // 86400)
                            stale_downloads.append({
                                "path": e.path,
                                "name": e.name,
                                "parent": f"{days_old} gündür dokunulmadı",
                                "size_bytes": st.st_size,
                                "size_human": StorageAnalyzer.format_bytes(st.st_size),
                                "days_old": days_old,
                            })
            except OSError:
                pass

        # Kopyalar: yalnızca aynı boyuttaki dosyaları SHA-256 ile doğrula (en büyükten başla)
        duplicates = []
        dup_candidates = sorted(
            [(sz, items) for sz, items in size_groups.items() if len(items) > 1],
            key=lambda kv: kv[0] * (len(kv[1]) - 1),
            reverse=True
        )
        for sz, items in dup_candidates[:120]:
            by_hash = defaultdict(list)
            for fp, fn, dirpath, mt in items:
                try:
                    by_hash[_sha256_file(fp)].append((fp, fn, dirpath, mt))
                except OSError:
                    continue
            for h_val, group in by_hash.items():
                if len(group) < 2:
                    continue
                # En eski/orijinal olanı koru, fazlalık kopyaları listele
                group.sort(key=lambda x: x[3])
                original_name = group[0][1]
                for fp, fn, dirpath, mt in group[1:]:
                    duplicates.append({
                        "path": fp,
                        "name": fn,
                        "parent": f"Kopya (Aslı: {original_name})",
                        "size_bytes": sz,
                        "size_human": StorageAnalyzer.format_bytes(sz),
                        "hash": h_val[:12],
                    })
                    if len(duplicates) >= max_items_per_group:
                        break
            if len(duplicates) >= max_items_per_group:
                break

        large_files.sort(key=lambda x: x["size_bytes"], reverse=True)
        stale_downloads.sort(key=lambda x: x["size_bytes"], reverse=True)
        duplicates.sort(key=lambda x: x["size_bytes"], reverse=True)

        large_files = large_files[:max_items_per_group]
        stale_downloads = stale_downloads[:max_items_per_group]
        empty_dirs = empty_dirs[:max_items_per_group]

        # Toplam potansiyel kazanç (tekil yollarla)
        reclaim_map = {}
        for lst in (large_files, stale_downloads, duplicates):
            for it in lst:
                reclaim_map[os.path.normcase(it["path"])] = it["size_bytes"]
        total_reclaim = sum(reclaim_map.values())

        return {
            "large_files": large_files,
            "stale_downloads": stale_downloads,
            "empty_dirs": empty_dirs,
            "duplicates": duplicates,
            "scanned_files": scanned_files,
            "total_reclaim_bytes": total_reclaim,
            "total_reclaim_human": StorageAnalyzer.format_bytes(total_reclaim),
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        }
