"""
Security, Backup & Transaction History Engine (V2.2 — Thread-Safe + Batch Undo + Watcher Suppression)
Features:
- RLock-protected atomic ledger writes (*.tmp + os.replace)
- Full 1-click single Undo AND full Batch Undo (for Deep Tidy operations)
- Temporary Undo Suppression window so BackgroundWatcher never immediately re-moves undone files
- SFO_DATA_DIR isolated storage path
"""

import os
import json
import uuid
import time
import shutil
import threading
from datetime import datetime
from config import get_data_dir


class SecurityBackupEngine:
    _lock = threading.RLock()
    _ledger_cache = None
    _last_mtime = -1.0
    _last_stat_ts = 0.0
    _last_path = None
    _revision = 0
    _undo_suppressions = {}  # normcase_path -> expires_epoch

    @classmethod
    def _history_file(cls) -> str:
        return os.path.join(get_data_dir(), 'history.json')

    @classmethod
    def suppress_path(cls, path: str, seconds: float = 60.0):
        """Geri alınan bir dosyanın BackgroundWatcher tarafından hemen tekrar taşınmasını önler."""
        if not path:
            return
        norm = os.path.normcase(os.path.normpath(path))
        with cls._lock:
            cls._undo_suppressions[norm] = time.time() + seconds

    @classmethod
    def is_suppressed(cls, path: str) -> bool:
        if not path:
            return False
        norm = os.path.normcase(os.path.normpath(path))
        now = time.time()
        with cls._lock:
            exp = cls._undo_suppressions.get(norm)
            if exp is None:
                return False
            if now > exp:
                cls._undo_suppressions.pop(norm, None)
                return False
            return True

    @classmethod
    def get_revision(cls) -> int:
        cls._load_ledger()
        return cls._revision

    @classmethod
    def _load_ledger(cls):
        hfile = cls._history_file()
        with cls._lock:
            if cls._last_path != hfile:
                cls._ledger_cache = None
                cls._last_mtime = -1.0
                cls._last_stat_ts = 0.0
                cls._last_path = hfile

            now = time.perf_counter()
            if cls._ledger_cache is not None and (now - cls._last_stat_ts) < 0.25:
                return cls._ledger_cache
            cls._last_stat_ts = now

            if not os.path.exists(hfile):
                if cls._ledger_cache is None or cls._ledger_cache:
                    cls._ledger_cache = []
                    cls._last_mtime = -1.0
                    cls._revision += 1
                return cls._ledger_cache
            try:
                mtime = os.path.getmtime(hfile)
                if cls._ledger_cache is not None and mtime == cls._last_mtime:
                    return cls._ledger_cache
                with open(hfile, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                cls._ledger_cache = data if isinstance(data, list) else []
                cls._last_mtime = mtime
                cls._revision += 1
                return cls._ledger_cache
            except Exception:
                if cls._ledger_cache is None:
                    cls._ledger_cache = []
                return cls._ledger_cache

    @classmethod
    def _save_ledger(cls, ledger):
        hfile = cls._history_file()
        tmp_path = hfile + ".tmp"
        with cls._lock:
            try:
                cls._ledger_cache = list(ledger)
                cls._last_path = hfile
                with open(tmp_path, 'w', encoding='utf-8') as f:
                    json.dump(ledger, f, indent=2, ensure_ascii=False)
                os.replace(tmp_path, hfile)
                cls._last_mtime = os.path.getmtime(hfile)
                cls._revision += 1
            except Exception as e:
                print(f"Geçmiş kaydetme hatası: {e}")
                try:
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)
                except Exception:
                    pass

    @classmethod
    def record_move(cls, original_path, target_path, category='', detected_type='', size_bytes=0, batch_id=None):
        with cls._lock:
            ledger = cls._load_ledger()
            tx = {
                'id': str(uuid.uuid4())[:12],
                'batch_id': batch_id,
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'file_name': os.path.basename(original_path),
                'original_path': original_path,
                'target_path': target_path,
                'category': category,
                'detected_type': detected_type,
                'size_bytes': size_bytes,
                'status': 'active'
            }
            ledger.insert(0, tx)
            if len(ledger) > 2500:
                ledger = ledger[:2500]
            cls._save_ledger(ledger)
            return tx

    @classmethod
    def _batches_dir(cls) -> str:
        d = os.path.join(get_data_dir(), 'batches')
        os.makedirs(d, exist_ok=True)
        return d

    @classmethod
    def record_batch_moves(cls, moves: list, batch_id: str = None) -> str:
        """
        Deep Tidy gibi toplu işlemlerde SINIRSIZ sayıda taşıma kaydını kayıpsız olarak
        kendi batch dosyasına (`batches/<batch_id>.json`) atomik kaydeder; ayrıca özet
        kayıtları işlem defterine ekler. 2.500 sınırı yüzünden asla kayıt kaybı yaşanmaz!
        """
        bid = batch_id or f"batch_{str(uuid.uuid4())[:8]}"
        now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        full_entries = []
        for m in moves:
            full_entries.append({
                'id': str(uuid.uuid4())[:12],
                'batch_id': bid,
                'timestamp': now_str,
                'file_name': os.path.basename(m['original_path']),
                'original_path': m['original_path'],
                'target_path': m['target_path'],
                'category': m.get('category', 'Derli Toplu'),
                'detected_type': m.get('detected_type', 'Dosya'),
                'size_bytes': m.get('size_bytes', 0),
                'status': 'active'
            })

        # 1. Tam ve SINIRSIZ batch dosyasını atomik yaz
        batch_file = os.path.join(cls._batches_dir(), f"{bid}.json")
        tmp_batch = batch_file + ".tmp"
        with cls._lock:
            try:
                with open(tmp_batch, 'w', encoding='utf-8') as f:
                    json.dump(full_entries, f, ensure_ascii=False)
                os.replace(tmp_batch, batch_file)
            except Exception as e:
                print(f"Batch kaydetme hatası: {e}")

            # 2. Ana işlem defterine (en yeni 500 örnek + batch_id) ekle
            ledger = cls._load_ledger()
            ledger = list(reversed(full_entries[-500:])) + ledger
            if len(ledger) > 2500:
                ledger = ledger[:2500]
            cls._save_ledger(ledger)
        return bid

    @classmethod
    def _restore_single_tx(cls, target_tx: dict) -> tuple:
        target_path = target_tx.get('target_path')
        orig_path = target_tx.get('original_path')
        if not target_path or not os.path.exists(target_path):
            return False, f'Dosya hedef konumda bulunamadı: {target_path}', None

        orig_dir = os.path.dirname(orig_path)
        os.makedirs(orig_dir, exist_ok=True)

        final_orig_path = orig_path
        if os.path.exists(orig_path):
            base, ext = os.path.splitext(orig_path)
            counter = 1
            while os.path.exists(f"{base}_geri_alindi_{counter}{ext}"):
                counter += 1
            final_orig_path = f"{base}_geri_alindi_{counter}{ext}"

        try:
            cls.suppress_path(final_orig_path, seconds=90.0)
            shutil.move(target_path, final_orig_path)
            target_tx['status'] = 'undone'
            target_tx['undone_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            target_tx['restored_to'] = final_orig_path
            return True, f"Geri taşındı -> {final_orig_path}", final_orig_path
        except Exception as e:
            return False, f'Geri alma hatası: {str(e)}', None

    @classmethod
    def undo_transaction(cls, transaction_id):
        with cls._lock:
            ledger = cls._load_ledger()
            target_tx = next((tx for tx in ledger if tx.get('id') == transaction_id), None)
            if not target_tx:
                return {'success': False, 'message': 'İşlem kaydı bulunamadı.'}
            if target_tx.get('status') == 'undone':
                return {'success': False, 'message': 'Bu işlem zaten daha önce geri alınmış.'}

            ok, msg, restored = cls._restore_single_tx(target_tx)
            if not ok:
                return {'success': False, 'message': msg}
            cls._save_ledger(ledger)

        cls._invalidate_caches(target_tx.get('target_path'))
        return {
            'success': True,
            'message': f"Dosya başarıyla eski yerine geri taşındı -> {restored}",
            'restored_path': restored
        }

    @classmethod
    def undo_batch(cls, batch_id: str, cleanup_empty_root: str = None) -> dict:
        """Aynı batch_id'ye sahip tüm toplu taşıma işlemlerini tek seferde geri alır."""
        if not batch_id:
            return {'success': False, 'restored_count': 0, 'failed_count': 0, 'message': 'Geçersiz toplu işlem kimliği.'}

        restored_count = 0
        failed_count = 0
        touched_parents = set()

        batch_file = os.path.join(cls._batches_dir(), f"{batch_id}.json")
        with cls._lock:
            ledger = cls._load_ledger()
            full_batch = None
            if os.path.exists(batch_file):
                try:
                    with open(batch_file, 'r', encoding='utf-8') as f:
                        full_batch = json.load(f)
                except Exception:
                    full_batch = None

            if isinstance(full_batch, list) and full_batch:
                batch_txs = [tx for tx in reversed(full_batch) if tx.get('status') == 'active']
            else:
                batch_txs = [tx for tx in ledger if tx.get('batch_id') == batch_id and tx.get('status') == 'active']

            if not batch_txs:
                return {'success': False, 'restored_count': 0, 'failed_count': 0, 'message': 'Bu toplu işlem zaten geri alınmış veya bulunamadı.'}

            for tx in batch_txs:
                t_parent = os.path.dirname(tx.get('target_path', ''))
                ok, _, _ = cls._restore_single_tx(tx)
                if ok:
                    restored_count += 1
                    if t_parent:
                        touched_parents.add(t_parent)
                else:
                    failed_count += 1

            # Tam batch dosyasını da 'undone' olarak güncelle
            if isinstance(full_batch, list):
                try:
                    tmp_b = batch_file + ".tmp"
                    with open(tmp_b, 'w', encoding='utf-8') as f:
                        json.dump(full_batch, f, ensure_ascii=False)
                    os.replace(tmp_b, batch_file)
                except Exception:
                    pass

            # Ana defterdeki eşleşen kayıtları da 'undone' işaretle
            for tx in ledger:
                if tx.get('batch_id') == batch_id and tx.get('status') == 'active':
                    tx['status'] = 'undone'
                    tx['undone_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

            cls._save_ledger(ledger)

        # Boşalan yeni kategori klasörlerini temizle
        for parent_dir in sorted(touched_parents, key=len, reverse=True):
            try:
                cur = parent_dir
                while cur and os.path.isdir(cur):
                    if cleanup_empty_root and os.path.normcase(os.path.normpath(cur)) == os.path.normcase(os.path.normpath(cleanup_empty_root)):
                        break
                    if not os.listdir(cur):
                        os.rmdir(cur)
                        cur = os.path.dirname(cur)
                    else:
                        break
            except Exception:
                pass

        cls._invalidate_caches()
        return {
            'success': restored_count > 0,
            'restored_count': restored_count,
            'failed_count': failed_count,
            'message': f"{restored_count} öğe orijinal konumuna geri döndürüldü" + (f" ({failed_count} başarısız)" if failed_count else ".")
        }

    @classmethod
    def undo_last(cls):
        """En son aktif işlemi (eğer toplu Deep Tidy işlemi ise tüm batch'i) geri alır."""
        with cls._lock:
            ledger = cls._load_ledger()
            for tx in ledger:
                if tx.get('status') == 'active':
                    if tx.get('batch_id'):
                        return cls.undo_batch(tx['batch_id'])
                    return cls.undo_transaction(tx.get('id'))
        return {'success': False, 'message': 'Geri alınabilecek aktif işlem bulunamadı.'}

    @classmethod
    def _invalidate_caches(cls, removed_path=None):
        try:
            from fast_index import FastIndex
            if removed_path:
                FastIndex.remove_path(removed_path)
        except Exception:
            pass
        try:
            from storage_analyzer import StorageAnalyzer
            StorageAnalyzer.invalidate_cache()
        except Exception:
            pass
        try:
            from search_engine import SearchEngine
            SearchEngine.invalidate_index()
        except Exception:
            pass

    @classmethod
    def get_history(cls, limit=100, active_only=False):
        with cls._lock:
            ledger = list(cls._load_ledger())
        if active_only:
            ledger = [tx for tx in ledger if tx.get('status') == 'active']
        return ledger[:limit]

    @classmethod
    def clear_history(cls):
        cls._save_ledger([])
        return True
