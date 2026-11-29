"""
Smart File Organizer v2.2 — Favorites & Color Tags Engine (tags_manager.py)
Provides persistent starred favorites and customizable color tags for any file/folder.
Stored in get_data_dir()/tags_favorites.json (100% isolated by SFO_DATA_DIR in tests).
"""

import os
import json
import threading
from datetime import datetime
from config import get_data_dir


DEFAULT_TAGS = {
    "İş": "#3B82F6",
    "Okul": "#8B5CF6",
    "Önemli": "#EF4444",
    "Finans": "#10B981",
    "Arşiv": "#F59E0B",
    "Kişisel": "#EC4899",
}


class TagsFavoritesManager:
    _lock = threading.RLock()
    _cache = None
    _cache_dir = None
    _revision = 0

    @classmethod
    def _store_path(cls) -> str:
        return os.path.join(get_data_dir(), "tags_favorites.json")

    @classmethod
    def _norm(cls, path: str) -> str:
        return os.path.normcase(os.path.normpath(os.path.abspath(path)))

    @classmethod
    def _ensure_loaded(cls) -> dict:
        cur_dir = get_data_dir()
        with cls._lock:
            if cls._cache is not None and cls._cache_dir == cur_dir:
                return cls._cache
            path = cls._store_path()
            data = {
                "favorites": {},   # norm_path -> {"path": original, "added_at": iso}
                "file_tags": {},   # norm_path -> {"path": original, "tags": [tag_name, ...]}
                "tag_colors": dict(DEFAULT_TAGS),
            }
            if os.path.exists(path):
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        loaded = json.load(f)
                    if isinstance(loaded, dict):
                        data["favorites"] = loaded.get("favorites", {}) or {}
                        data["file_tags"] = loaded.get("file_tags", {}) or {}
                        merged_colors = dict(DEFAULT_TAGS)
                        merged_colors.update(loaded.get("tag_colors", {}) or {})
                        data["tag_colors"] = merged_colors
                except Exception:
                    pass
            cls._cache = data
            cls._cache_dir = cur_dir
            return cls._cache

    @classmethod
    def _save(cls):
        with cls._lock:
            data = cls._ensure_loaded()
            path = cls._store_path()
            os.makedirs(os.path.dirname(path), exist_ok=True)
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            os.replace(tmp, path)
            cls._revision += 1

    @classmethod
    def get_revision(cls) -> int:
        return cls._revision

    @classmethod
    def get_all_tag_defs(cls) -> dict:
        with cls._lock:
            return dict(cls._ensure_loaded()["tag_colors"])

    @classmethod
    def create_tag_def(cls, tag_name: str, hex_color: str = "#6366F1") -> bool:
        name = (tag_name or "").strip()
        if not name:
            return False
        with cls._lock:
            data = cls._ensure_loaded()
            data["tag_colors"][name] = hex_color
            cls._save()
            return True

    @classmethod
    def is_favorite(cls, path: str) -> bool:
        if not path:
            return False
        np = cls._norm(path)
        with cls._lock:
            return np in cls._ensure_loaded()["favorites"]

    @classmethod
    def toggle_favorite(cls, path: str) -> bool:
        """Favori durumunu tersine çevirir ve yeni durumu (True=favori) döndürür."""
        if not path:
            return False
        np = cls._norm(path)
        with cls._lock:
            data = cls._ensure_loaded()
            if np in data["favorites"]:
                del data["favorites"][np]
                cls._save()
                return False
            data["favorites"][np] = {
                "path": os.path.normpath(path),
                "added_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            cls._save()
            return True

    @classmethod
    def set_favorite(cls, path: str, value: bool = True):
        if not path:
            return
        np = cls._norm(path)
        with cls._lock:
            data = cls._ensure_loaded()
            if value:
                data["favorites"][np] = {
                    "path": os.path.normpath(path),
                    "added_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                }
            else:
                data["favorites"].pop(np, None)
            cls._save()

    @classmethod
    def get_favorites(cls, existing_only: bool = True) -> list:
        with cls._lock:
            favs = cls._ensure_loaded()["favorites"]
            out = []
            for entry in favs.values():
                p = entry.get("path", "")
                if not p:
                    continue
                if existing_only and not os.path.exists(p):
                    continue
                out.append({
                    "path": p,
                    "name": os.path.basename(p),
                    "is_dir": os.path.isdir(p),
                    "added_at": entry.get("added_at", ""),
                    "tags": cls.get_tags(p),
                })
            out.sort(key=lambda x: x["added_at"], reverse=True)
            return out

    @classmethod
    def get_tags(cls, path: str) -> list:
        if not path:
            return []
        np = cls._norm(path)
        with cls._lock:
            entry = cls._ensure_loaded()["file_tags"].get(np)
            return list(entry.get("tags", [])) if entry else []

    @classmethod
    def toggle_tag(cls, path: str, tag_name: str) -> bool:
        """Dosyaya etiket ekler/çıkarır; yeni durumu (True=ekli) döndürür."""
        name = (tag_name or "").strip()
        if not path or not name:
            return False
        np = cls._norm(path)
        with cls._lock:
            data = cls._ensure_loaded()
            if name not in data["tag_colors"]:
                data["tag_colors"][name] = "#6366F1"
            entry = data["file_tags"].get(np)
            if not entry:
                data["file_tags"][np] = {"path": os.path.normpath(path), "tags": [name]}
                cls._save()
                return True
            tags = list(entry.get("tags", []))
            if name in tags:
                tags.remove(name)
                if tags:
                    entry["tags"] = tags
                else:
                    del data["file_tags"][np]
                cls._save()
                return False
            tags.append(name)
            entry["tags"] = tags
            entry["path"] = os.path.normpath(path)
            cls._save()
            return True

    @classmethod
    def get_items_by_tag(cls, tag_name: str = None, existing_only: bool = True) -> list:
        with cls._lock:
            ft = cls._ensure_loaded()["file_tags"]
            out = []
            for entry in ft.values():
                p = entry.get("path", "")
                tags = entry.get("tags", [])
                if not p or not tags:
                    continue
                if tag_name and tag_name not in tags:
                    continue
                if existing_only and not os.path.exists(p):
                    continue
                out.append({
                    "path": p,
                    "name": os.path.basename(p),
                    "is_dir": os.path.isdir(p),
                    "tags": list(tags),
                    "is_favorite": cls.is_favorite(p),
                })
            out.sort(key=lambda x: x["name"].lower())
            return out

    @classmethod
    def search_by_tag_or_star(cls, query: str) -> list:
        """Üst arama çubuğundan '#iş', '#önemli' veya '⭐' sorgularını Türkçe katlamalı olarak anında çözer."""
        from fast_index import tr_fold
        q = (query or "").strip()
        if not q:
            return []
        if q.startswith("⭐") or tr_fold(q) in ("favori", "favoriler", "star", "fav"):
            return cls.get_favorites(existing_only=True)
        if q.startswith("#"):
            needle = tr_fold(q[1:].strip())
            all_items = cls.get_items_by_tag(None, existing_only=True)
            if not needle:
                return all_items
            return [
                it for it in all_items
                if any(needle in tr_fold(t) for t in it["tags"])
            ]
        return []
