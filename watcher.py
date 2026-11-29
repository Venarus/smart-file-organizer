"""
Background Automation & Directory Watcher (V2.2 — Thread-Safe Single-Scan Lock)
"""

import os
import threading
import time
from datetime import datetime
from organizer import scan_and_organize


class BackgroundWatcher:
    def __init__(self, config_getter, on_event_callback=None):
        self.config_getter = config_getter
        self.on_event_callback = on_event_callback
        self.running = False
        self.thread = None
        self._lock = threading.Lock()
        self._scan_lock = threading.Lock()
        self._rescan_requested = False

        self._folder_mtimes = {}
        self.last_scan_time = None
        self.session_organized_count = 0

    def start(self):
        with self._lock:
            if not self.running:
                self.running = True
                self.thread = threading.Thread(target=self._run_loop, daemon=True)
                self.thread.start()

    def stop(self):
        with self._lock:
            self.running = False

    def trigger_now(self):
        """Tek-çalışma kilidiyle (race-free) zorunlu tarama tetikler."""
        with self._lock:
            self._folder_mtimes.clear()
            self._rescan_requested = True
        threading.Thread(target=self._scan_once, daemon=True).start()

    def get_status_summary(self):
        cfg = self.config_getter()
        sources = cfg.get('sources', [])
        last_str = self.last_scan_time.strftime('%H:%M:%S') if self.last_scan_time else 'Henüz taranmadı'
        return {
            'is_active': cfg.get('auto_watch', True),
            'monitored_count': len(sources),
            'last_scan': last_str,
            'session_count': self.session_organized_count
        }

    def _scan_once(self):
        if not self._scan_lock.acquire(blocking=False):
            with self._lock:
                self._rescan_requested = True
            return

        try:
            while True:
                with self._lock:
                    self._rescan_requested = False

                cfg = self.config_getter()
                sources = cfg.get('sources', [])
                target = cfg.get('target', '')
                allow_new = cfg.get('allow_new_categories', True)
                protect_dt = cfg.get('protect_existing_desktop', True)
                desktop_baseline = set(cfg.get('desktop_baseline', [])) if protect_dt else set()

                self.last_scan_time = datetime.now()

                if not sources or not target:
                    break

                changed_sources = []
                for folder in sources:
                    if os.path.exists(folder):
                        try:
                            cur_mtime = os.path.getmtime(folder)
                            with self._lock:
                                prev_mtime = self._folder_mtimes.get(folder)
                                if prev_mtime != cur_mtime:
                                    changed_sources.append(folder)
                                    self._folder_mtimes[folder] = cur_mtime
                        except Exception:
                            changed_sources.append(folder)

                if changed_sources:
                    events = scan_and_organize(changed_sources, target, allow_new, desktop_baseline)
                    if events:
                        self.session_organized_count += len(events)
                        # Kendi taşıma işlemimizin yol açtığı mtime değişimini güncelle (self-trigger önleme)
                        with self._lock:
                            for folder in changed_sources:
                                try:
                                    if os.path.exists(folder):
                                        self._folder_mtimes[folder] = os.path.getmtime(folder)
                                except Exception:
                                    pass
                        if self.on_event_callback:
                            self.on_event_callback(events)

                with self._lock:
                    if not self._rescan_requested:
                        break
        finally:
            self._scan_lock.release()

    def _run_loop(self):
        while self.running:
            cfg = self.config_getter()
            if cfg.get('auto_watch', True):
                self._scan_once()

            interval = cfg.get('check_interval', 4)
            for _ in range(max(1, int(interval * 2))):
                if not self.running:
                    break
                time.sleep(0.5)
