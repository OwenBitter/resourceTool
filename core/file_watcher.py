"""Watchdog-based file watcher for auto-adding new video files to Excel.

从 movieTool/web/watcher.py 移植，适配 resourceTool 架构。
- 使用 resourceTool 的 web/shared：_load_config, get_excel('movies'), invalidate_excel_cache
- 使用 core/scanner Scanner 的 _build_movie_info 方法构建记录
- 目录从 config.json 的 path_config.movie_dirs 读取（支持多目录）
"""

import os
import threading
import time

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from web.shared import _load_config, get_excel, invalidate_excel_cache
from core.scanner import Scanner

VIDEO_EXTENSIONS = {'.mp4', '.mkv', '.avi', '.wmv', '.mov', '.flv', '.ts', '.m2ts', '.iso', '.rmvb'}


class _VideoHandler(FileSystemEventHandler):
    """Handles new video file events in the watched directory."""

    def __init__(self, watcher):
        self._watcher = watcher

    def on_created(self, event):
        if event.is_directory:
            return
        ext = os.path.splitext(event.src_path)[1].lower()
        if ext not in VIDEO_EXTENSIONS:
            return
        self._watcher._handle_new_file(event.src_path)

    def on_moved(self, event):
        if event.is_directory:
            return
        ext = os.path.splitext(event.dest_path)[1].lower()
        if ext not in VIDEO_EXTENSIONS:
            return
        self._watcher._handle_new_file(event.dest_path)


class FileWatcher:
    """Background watchdog that monitors movie_dirs for new video files."""

    def __init__(self):
        self._observer: Observer | None = None
        self._thread: threading.Thread | None = None
        self._running = False
        self._last_event = ''
        self._files_added = 0
        self._lock = threading.Lock()
        self._scanner: Scanner | None = None

    def _init_scanner(self, config):
        """Lazy-init a Scanner instance to reuse _build_movie_info."""
        if self._scanner is None:
            self._scanner = Scanner(config, get_excel('movies'))

    def start(self):
        """Start watching all configured movie directories."""
        config = _load_config()
        movie_dirs = config.get('path_config', {}).get('movie_dirs', [])
        if not movie_dirs:
            return

        self._init_scanner(config)

        self._observer = Observer()
        scheduled_count = 0
        for movie_dir in movie_dirs:
            if os.path.isdir(movie_dir):
                self._observer.schedule(_VideoHandler(self), movie_dir, recursive=True)
                scheduled_count += 1

        if scheduled_count == 0:
            self._observer = None
            return

        self._thread = threading.Thread(target=self._observer.start, daemon=True)
        self._thread.start()
        self._running = True

    def stop(self):
        """Stop watching."""
        if self._observer:
            self._observer.stop()
            self._observer = None
        self._running = False

    def _handle_new_file(self, file_path: str):
        """Process a newly detected video file."""
        try:
            time.sleep(1)  # wait for file to finish writing

            # 使用 Scanner._build_movie_info 构建记录
            movie_info = self._scanner._build_movie_info(file_path)

            excel = get_excel('movies')
            excel.add_or_update_record(movie_info, save=False)
            excel.save()
            invalidate_excel_cache('movies')

            with self._lock:
                self._files_added += 1
                self._last_event = f'Added {os.path.basename(file_path)}'

            # 刷新 server state 缓存
            from web.server_state import get_state
            get_state('movies').invalidate()
        except Exception as e:
            with self._lock:
                self._last_event = f'Error on {os.path.basename(file_path)}: {e}'

    @property
    def running(self) -> bool:
        return self._running

    @property
    def last_event(self) -> str:
        with self._lock:
            return self._last_event

    @property
    def files_added(self) -> int:
        with self._lock:
            return self._files_added


# Module-level singleton
_watcher = FileWatcher()


def get_watcher() -> FileWatcher:
    return _watcher
