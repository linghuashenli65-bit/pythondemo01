"""文件扫描与监控"""
import logging
import time
from pathlib import Path
from threading import Thread, Event
from queue import Queue, Empty

from .config import WATCH_EXTENSIONS, IGNORE_DIRS
from .parser import parse_file

logger = logging.getLogger(__name__)


class FileScanner:
    """文件扫描器，支持全量扫描和增量监听"""

    def __init__(self, on_file_parsed=None, mimo_client=None):
        self._stop_event = Event()
        self._queue = Queue()
        self._thread = None
        self.on_file_parsed = on_file_parsed
        self.mimo_client = mimo_client

    def scan_directory(self, directory: str) -> list[dict]:
        """全量扫描一个目录"""
        base = Path(directory)
        if not base.exists():
            logger.warning(f"目录不存在: {directory}")
            return []

        files = self._discover_files(base)
        results = []
        for fp in files:
            chunks = parse_file(fp, mimo_client=self.mimo_client)
            if chunks:
                if self.on_file_parsed:
                    self.on_file_parsed(fp, chunks)
                results.append({"file": fp, "chunks": len(chunks)})

        return results

    def _discover_files(self, base: Path) -> list[str]:
        """递归发现所有支持的文件"""
        files = []
        try:
            for p in base.rglob("*"):
                if p.is_dir():
                    if p.name in IGNORE_DIRS:
                        continue
                if p.is_file() and p.suffix.lower() in WATCH_EXTENSIONS:
                    files.append(str(p))
        except PermissionError:
            logger.warning(f"权限不足: {base}")
        return sorted(files)

    def watch(self, directory: str):
        """启动文件监听（增量）"""
        try:
            from watchdog.observers import Observer
            from watchdog.events import FileSystemEventHandler
        except ImportError:
            logger.warning("watchdog 未安装，无法监听文件变化")
            return

        class _Handler(FileSystemEventHandler):
            def __init__(self, queue):
                self.queue = queue

            def on_created(self, event):
                if not event.is_directory:
                    self.queue.put(event.src_path)

            def on_modified(self, event):
                if not event.is_directory:
                    self.queue.put(event.src_path)

        event_queue = Queue()
        handler = _Handler(event_queue)
        observer = Observer()
        observer.schedule(handler, directory, recursive=True)
        observer.start()

        def _watcher():
            while not self._stop_event.is_set():
                try:
                    fp = event_queue.get(timeout=1)
                    ext = Path(fp).suffix.lower()
                    if ext in WATCH_EXTENSIONS:
                        time.sleep(0.5)
                        chunks = parse_file(fp, mimo_client=self.mimo_client)
                        if chunks and self.on_file_parsed:
                            self.on_file_parsed(fp, chunks)
                except Empty:
                    continue

        self._thread = Thread(target=_watcher, daemon=True)
        self._thread.start()
        logger.info(f"文件监听已启动: {directory}")

    def stop(self):
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=3)
