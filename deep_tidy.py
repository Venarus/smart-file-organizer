"""
Deep Tidy — Recursive Folder Organizer Engine (V2.2)
Organizes ANY chosen folder and everything inside it safely and at extreme speed:
- Two Modes:
  1. 'in_place' (Default): Organizes everything recursively inside the chosen folder itself
     into clean top-level categories and removes empty leftover subfolders.
  2. 'to_folders': Routes all discovered files into Desktop/Folders via AIFileIntelligence.
- Three Grouping Styles:
  - 'category': Clean file-type folders (01_Belgeler, 02_Görseller, 03_Videolar, ...)
  - 'date': Chronological folders (YYYY / MM-Ay)
  - 'hybrid': Category + Year (02_Görseller / 2026)
- Smart Project Protection: Detects code repositories (.git, package.json, pyproject.toml,
  requirements.txt, *.sln, Cargo.toml, pom.xml) and leaves them intact instead of tearing them apart.
- Dry-Run Preview (`plan_tidy`) + Atomic Single-Batch 1-Click Rollback (`execute_tidy` / `undo_tidy`).
"""

import os
import time
import shutil
from datetime import datetime
from security_backup import SecurityBackupEngine
from storage_analyzer import StorageAnalyzer
from search_engine import SearchEngine
from fast_index import FastIndex
from organizer import get_unique_path, INCOMPLETE_EXTENSIONS, IGNORED_FILENAMES
from intelligence import AIFileIntelligence


MONTH_NAMES_TR = {
    1: "01-Ocak", 2: "02-Şubat", 3: "03-Mart", 4: "04-Nisan",
    5: "05-Mayıs", 6: "06-Haziran", 7: "07-Temmuz", 8: "08-Ağustos",
    9: "09-Eylül", 10: "10-Ekim", 11: "11-Kasım", 12: "12-Aralık"
}

PROJECT_MARKER_FILES = {
    '.git', 'package.json', 'pyproject.toml', 'requirements.txt',
    'cargo.toml', 'pom.xml', 'build.gradle', 'go.mod', 'cmakelists.txt',
    'composer.json', 'gemfile', 'pubspec.yaml', 'setup.py'
}
PROJECT_MARKER_EXTS = (
    '.sln', '.csproj', '.vcxproj', '.xcodeproj',
    '.pdsprj', '.kicad_pro', '.kicad_pcb', '.uv2', '.uvproj', '.uvprojx', '.uproject'
)

CATEGORY_EXT_MAP = {
    '01_Belgeler': {
        '.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt', '.xls', '.xlsx',
        '.csv', '.ppt', '.pptx', '.md', '.epub', '.pages', '.numbers', '.key', '.tex'
    },
    '02_Görseller': {
        '.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp', '.svg', '.ico',
        '.tiff', '.tif', '.psd', '.ai', '.raw', '.cr2', '.nef', '.heic', '.avif'
    },
    '03_Videolar': {
        '.mp4', '.mkv', '.avi', '.mov', '.wmv', '.webm', '.flv', '.m4v', '.mpeg', '.mpg', '.3gp'
    },
    '04_Müzik ve Ses': {
        '.mp3', '.wav', '.flac', '.ogg', '.m4a', '.aac', '.wma', '.opus', '.mid', '.midi'
    },
    '05_Kod ve Projeler': {
        '.py', '.js', '.ts', '.tsx', '.jsx', '.html', '.htm', '.css', '.scss',
        '.cpp', '.c', '.h', '.hpp', '.cs', '.java', '.go', '.rs', '.php', '.rb',
        '.json', '.yaml', '.yml', '.xml', '.sql', '.sh', '.ps1', '.ino', '.ipynb'
    },
    '06_Arşivler': {
        '.zip', '.rar', '.7z', '.tar', '.gz', '.bz2', '.xz', '.tgz', '.iso', '.cab'
    },
    '07_Programlar': {
        '.exe', '.msi', '.msix', '.bat', '.cmd', '.apk', '.lnk', '.appx', '.dll'
    },
    '08_3D ve Tasarım': {
        '.stl', '.obj', '.fbx', '.blend', '.step', '.stp', '.dwg', '.dxf', '.3mf', '.gcode', '.fig'
    },
}

EXT_TO_CATEGORY = {}
for _cat, _exts in CATEGORY_EXT_MAP.items():
    for _e in _exts:
        EXT_TO_CATEGORY[_e] = _cat


def _format_bytes(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    if size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


class DeepTidyEngine:
    """
    Herhangi bir klasörü ve içindeki tüm alt klasörleri saniyeler içinde analiz edip
    derli toplu hale getiren (Dry-Run + Toplu Undo destekli) motor.
    """

    @staticmethod
    def _is_junction(path: str) -> bool:
        try:
            if hasattr(os.path, 'isjunction') and os.path.isjunction(path):
                return True
        except Exception:
            pass
        return False

    @classmethod
    def _is_project_dir(cls, dir_path: str) -> bool:
        """Klasörün bütünlüğü bozulmaması gereken bir yazılım/kod projesi olup olmadığını saptar."""
        try:
            with os.scandir(dir_path) as it:
                for e in it:
                    low = e.name.lower()
                    if low in PROJECT_MARKER_FILES or low.endswith(PROJECT_MARKER_EXTS):
                        return True
        except OSError:
            pass
        return False

    @classmethod
    def _classify_in_place(cls, file_name: str, mtime: float, grouping: str) -> tuple:
        """
        (top_category, relative_subpath) döndürür.
        """
        _, ext = os.path.splitext(file_name.lower())
        cat = EXT_TO_CATEGORY.get(ext, '09_Diğer')

        if grouping == 'date':
            dt = datetime.fromtimestamp(mtime)
            year_str = str(dt.year)
            month_str = MONTH_NAMES_TR.get(dt.month, f"{dt.month:02d}")
            return year_str, os.path.join(year_str, month_str)

        if grouping == 'hybrid':
            year_str = str(datetime.fromtimestamp(mtime).year)
            return cat, os.path.join(cat, year_str)

        return cat, cat

    @classmethod
    def plan_tidy(
        cls,
        root_folder: str,
        mode: str = 'in_place',
        grouping: str = 'category',
        target_folders_root: str = None,
        include_subfolders: bool = True,
        protect_projects: bool = True,
        remove_empty_dirs: bool = True
    ) -> dict:
        """
        Hiçbir dosyaya dokunmadan (Dry-Run) tam düzenleme planını çıkarır.
        """
        t0 = time.perf_counter()
        if not root_folder or not os.path.isdir(root_folder):
            return {'valid': False, 'error': 'Geçerli bir klasör seçilmedi.'}

        norm_root = os.path.normpath(root_folder)
        norm_root_case = os.path.normcase(norm_root)

        # Zaten organize edilmiş ana Folders kökünün yanlışlıkla in_place düzleştirilmesini önle
        if mode == 'in_place' and target_folders_root:
            norm_tf = os.path.normcase(os.path.normpath(target_folders_root))
            if norm_root_case == norm_tf:
                return {
                    'valid': False,
                    'error': 'Ana Desktop\\Folders klasörü zaten kategorize edilmiştir. Bunun yerine dağınık bir alt klasör (ör. İndirilenler veya belirli bir klasör) seçin.'
                }

        if mode == 'to_folders':
            if not target_folders_root:
                return {'valid': False, 'error': 'Hedef Folders klasörü belirtilmedi.'}
            dest_root = os.path.normpath(target_folders_root)
            if os.path.normcase(dest_root).startswith(norm_root_case + os.sep):
                return {'valid': False, 'error': 'Hedef klasör kaynak klasörün içinde olamaz.'}
        else:
            dest_root = norm_root

        operations = []
        protected_projects = []
        category_summary = {}
        already_tidy = 0
        skipped_temp = 0
        total_bytes = 0
        visited_dirs = set()

        stack = [norm_root]
        while stack:
            cur_dir = stack.pop()
            cur_norm = os.path.normcase(os.path.normpath(cur_dir))
            if cur_norm in visited_dirs:
                continue
            visited_dirs.add(cur_norm)

            try:
                entries = list(os.scandir(cur_dir))
            except OSError:
                continue

            for entry in entries:
                name = entry.name
                low = name.lower()
                if name.startswith('.') or low in IGNORED_FILENAMES:
                    continue
                try:
                    if entry.is_symlink() or cls._is_junction(entry.path):
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        if not include_subfolders:
                            continue
                        if protect_projects and cls._is_project_dir(entry.path):
                            protected_projects.append({
                                'name': name,
                                'path': os.path.normpath(entry.path)
                            })
                            continue
                        stack.append(entry.path)
                    elif entry.is_file(follow_symlinks=False):
                        _, ext = os.path.splitext(low)
                        if ext in INCOMPLETE_EXTENSIONS or low.startswith('~$'):
                            skipped_temp += 1
                            continue
                        st = entry.stat(follow_symlinks=False)
                        src_path = os.path.normpath(entry.path)

                        if mode == 'to_folders':
                            analysis = AIFileIntelligence.analyze(src_path, dest_root, allow_new_categories=True)
                            dst_dir = os.path.normpath(analysis['target_folder'])
                            cat_label = analysis['category']
                        else:
                            cat_label, rel_sub = cls._classify_in_place(name, st.st_mtime, grouping)
                            dst_dir = os.path.normpath(os.path.join(dest_root, rel_sub))

                        if os.path.normcase(os.path.dirname(src_path)) == os.path.normcase(dst_dir):
                            already_tidy += 1
                            continue

                        operations.append({
                            'src': src_path,
                            'dst_dir': dst_dir,
                            'name': name,
                            'category': cat_label,
                            'size_bytes': st.st_size
                        })
                        total_bytes += st.st_size
                        cs = category_summary.setdefault(cat_label, {'count': 0, 'size_bytes': 0})
                        cs['count'] += 1
                        cs['size_bytes'] += st.st_size
                except OSError:
                    continue

        for cat_k, cs in category_summary.items():
            cs['size_human'] = _format_bytes(cs['size_bytes'])

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            'valid': True,
            'root_folder': norm_root,
            'mode': mode,
            'grouping': grouping,
            'dest_root': dest_root,
            'include_subfolders': include_subfolders,
            'protect_projects': protect_projects,
            'remove_empty_dirs': remove_empty_dirs,
            'total_files': len(operations),
            'already_tidy_count': already_tidy,
            'skipped_temp_count': skipped_temp,
            'total_size_bytes': total_bytes,
            'total_size_human': _format_bytes(total_bytes),
            'protected_projects': protected_projects,
            'category_summary': dict(sorted(category_summary.items(), key=lambda kv: kv[1]['count'], reverse=True)),
            'operations': operations,
            'elapsed_ms': elapsed_ms
        }

    @classmethod
    def execute_tidy(cls, plan: dict, progress_callback=None) -> dict:
        """
        Planlanan derin düzenlemeyi yüksek hızda uygular, tüm hareketleri tek bir
        atomik Batch Undo kimliği altında kaydeder ve boş kalan alt klasörleri temizler.
        """
        t0 = time.perf_counter()
        if not plan or not plan.get('valid'):
            return {'success': False, 'message': 'Geçersiz düzenleme planı.'}

        ops = plan.get('operations', [])
        root_folder = plan['root_folder']
        dest_root = plan['dest_root']
        remove_empty = bool(plan.get('remove_empty_dirs', True))
        protected_set = {
            os.path.normcase(os.path.normpath(p['path']))
            for p in plan.get('protected_projects', [])
        }

        if not ops:
            return {
                'success': True,
                'batch_id': None,
                'moved_count': 0,
                'failed_count': 0,
                'removed_empty_dirs': 0,
                'failed': [],
                'elapsed_ms': 0.0,
                'message': 'Bu klasör zaten tamamen derli toplu!'
            }

        from file_ops import FileOperationManager

        completed_moves = []
        failed = []
        created_dirs = set()
        total = len(ops)

        for idx, op in enumerate(ops, 1):
            src = op['src']
            dst_dir = op['dst_dir']
            name = op['name']

            if not os.path.exists(src):
                failed.append((src, "Dosya bulunamadı"))
                continue

            if FileOperationManager.is_file_locked(src):
                failed.append((src, "Dosya başka bir programda açık (kilitli)"))
                continue

            try:
                if dst_dir not in created_dirs:
                    os.makedirs(dst_dir, exist_ok=True)
                    created_dirs.add(dst_dir)

                dst_path = get_unique_path(os.path.join(dst_dir, name))
                shutil.move(src, dst_path)
                completed_moves.append({
                    'original_path': src,
                    'target_path': dst_path,
                    'category': op['category'],
                    'detected_type': 'Derli Toplu',
                    'size_bytes': op['size_bytes']
                })
            except Exception as e:
                failed.append((src, str(e)))

            if callable(progress_callback) and (idx % 10 == 0 or idx == total):
                try:
                    progress_callback(idx, total, name)
                except Exception:
                    pass

        batch_id = None
        if completed_moves:
            batch_id = SecurityBackupEngine.record_batch_moves(completed_moves)

        removed_empty = 0
        if remove_empty and os.path.isdir(root_folder):
            norm_root_case = os.path.normcase(os.path.normpath(root_folder))
            # En derinden yukarıya boş klasörleri temizle
            for cur_dir, _dirs, _files in os.walk(root_folder, topdown=False):
                cur_case = os.path.normcase(os.path.normpath(cur_dir))
                if cur_case == norm_root_case:
                    continue
                if any(cur_case == p or cur_case.startswith(p + os.sep) for p in protected_set):
                    continue
                try:
                    if not os.listdir(cur_dir):
                        os.rmdir(cur_dir)
                        removed_empty += 1
                except OSError:
                    pass

        # İndeks ve önbellekleri güncelle
        try:
            StorageAnalyzer.invalidate_cache()
            SearchEngine.invalidate_index()
            if FastIndex.has_root(dest_root):
                FastIndex.sync_root_async(dest_root, force=False)
        except Exception:
            pass

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            'success': len(completed_moves) > 0 or len(failed) == 0,
            'batch_id': batch_id,
            'root_folder': root_folder,
            'moved_count': len(completed_moves),
            'failed_count': len(failed),
            'removed_empty_dirs': removed_empty,
            'failed': failed,
            'elapsed_ms': elapsed_ms,
            'message': f"{len(completed_moves)} dosya düzenlendi, {removed_empty} boş klasör temizlendi ({elapsed_ms:.0f} ms)."
        }

    @classmethod
    def undo_tidy(cls, batch_id: str, root_folder: str = None) -> dict:
        """Bir Deep Tidy işlemini tek tıkla tamamen eski haline döndürür."""
        return SecurityBackupEngine.undo_batch(batch_id, cleanup_empty_root=root_folder)
