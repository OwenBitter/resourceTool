"""Web 应用共享工具 — 配置、Excel 缓存、筛选、路径处理。

从 movieTool 移植，适配多资源类型。
"""

import json
import os
import time
from pathlib import Path

from core.resource_excel_manager import ResourceExcelManager
from core.tag_utils import merge_tags
from core.utils import format_file_size, parse_size_to_bytes


CONFIG_PATH = str(Path(__file__).resolve().parent.parent / 'config.json')
DIST_DIR = str(Path(__file__).resolve().parent / 'static' / 'dist')


# ─── 资源类型定义 ─────────────────────────────────────────────────────────

RESOURCE_TYPES = {
    'books': {
        'filename': '图书管理.xlsx',
        'id_field': 'book_id',
        'headers': [
            'book_id', 'title', 'author', 'isbn', 'publisher', 'category',
            'volume', 'file_name', 'file_path', 'file_size', 'format',
            'tags', 'status', 'added_at',
        ],
        'header_labels': {
            'book_id': '编号', 'title': '书名', 'author': '作者',
            'isbn': 'ISBN', 'publisher': '出版社', 'category': '分类',
            'volume': '卷册', 'file_name': '文件名', 'file_path': '文件路径',
            'file_size': '文件大小', 'format': '格式', 'tags': '标签',
            'status': '状态', 'added_at': '添加时间',
        },
    },
    'images': {
        'filename': '图片管理.xlsx',
        'id_field': 'image_id',
        'headers': [
            'image_id', 'file_name', 'file_path', 'file_size',
            'width', 'height', 'camera', 'taken_at', 'gps',
            'md5', 'phash', 'tags', 'added_at',
        ],
        'header_labels': {
            'image_id': '编号', 'file_name': '文件名', 'file_path': '文件路径',
            'file_size': '文件大小', 'width': '宽度', 'height': '高度',
            'camera': '相机型号', 'taken_at': '拍摄时间', 'gps': 'GPS 坐标',
            'md5': 'MD5 指纹', 'phash': '感知哈希', 'tags': '标签',
            'added_at': '添加时间',
        },
    },
    'movies': {
        'filename': '电影管理.xlsx',
        'id_field': 'movie_id',
        'headers': [
            'movie_id', 'file_name', 'movie_name', 'actor',
            'release_year', 'rating', 'file_size', 'file_path',
            'status', 'tags', 'downloaded_at',
        ],
        'header_labels': {
            'movie_id': '编号', 'file_name': '文件名', 'movie_name': '影片名称',
            'actor': '演员', 'release_year': '发行年份', 'rating': '评分',
            'file_size': '文件大小', 'file_path': '文件路径', 'status': '状态',
            'tags': '标签', 'downloaded_at': '下载时间',
        },
    },
}


# ─── Config loading ─────────────────────────────────────────────────────

def _load_config():
    try:
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {
            'path_config': {'excel_dir': './', 'backup_dir': './backups'},
            'tag_config': {},
        }


# ─── Excel cache (TTL, per-type) ────────────────────────────────────────

_excel_caches = {}   # type: dict[str, ResourceExcelManager]
_cache_loaded_at = {} # type: dict[str, float]
EXCEL_CACHE_TTL = 30  # seconds


def get_config_dir():
    """获取配置中指定的 excel 目录。"""
    config = _load_config()
    excel_dir = config.get('path_config', {}).get('excel_dir', './')
    return os.path.abspath(excel_dir)


def get_excel(resource_type: str) -> ResourceExcelManager:
    """返回指定资源类型的 Excel 管理器（TTL 缓存）。"""
    global _excel_caches, _cache_loaded_at
    now = time.time()

    if resource_type in _excel_caches:
        cached = _excel_caches[resource_type]
        loaded = _cache_loaded_at.get(resource_type, 0)
        if (now - loaded) < EXCEL_CACHE_TTL:
            return cached

    type_def = RESOURCE_TYPES.get(resource_type)
    if not type_def:
        raise ValueError(f'未知资源类型: {resource_type}')

    excel_dir = get_config_dir()
    excel_path = os.path.join(excel_dir, type_def['filename'])

    excel = ResourceExcelManager(
        excel_path=excel_path,
        headers=type_def['headers'],
        header_labels=type_def['header_labels'],
        id_field=type_def['id_field'],
        path_resolver=_resolve_path,
    )
    _excel_caches[resource_type] = excel
    _cache_loaded_at[resource_type] = now
    return excel


def invalidate_excel_cache(resource_type: str = None):
    global _excel_caches, _cache_loaded_at
    if resource_type:
        _excel_caches.pop(resource_type, None)
        _cache_loaded_at.pop(resource_type, None)
    else:
        _excel_caches.clear()
        _cache_loaded_at.clear()


def get_tag_config():
    return _load_config().get('tag_config', {})


# ─── 筛选 / 格式化 ─────────────────────────────────────────────────────

def filter_records(records, search='', tags_filter=None, status=''):
    """通用筛选逻辑。records 是原始 Excel 记录列表。"""
    if tags_filter is None:
        tags_filter = []
    filtered = []
    for r in records:
        if tags_filter:
            resource_tags = [t.strip() for t in r.get('tags', '').split(',') if t.strip()]
            if not all(t in resource_tags for t in tags_filter):
                continue
        if status and r.get('status', '').strip() != status:
            continue
        if search:
            search_lower = search.lower()
            text = (r.get('title', '') + r.get('file_name', '') + r.get('author', '')).lower()
            if search_lower not in text:
                continue
        filtered.append(r)
    return filtered


def format_record(record):
    """格式化记录为 API 响应格式。"""
    result = dict(record)
    return result


# ─── 路径辅助 ──────────────────────────────────────────────────────────

def _wsl_to_win(wsl_path):
    """转换 /mnt/e/... → E:\\..."""
    if wsl_path.startswith('/mnt/'):
        drive = wsl_path[5:6].upper()
        return f'{drive}:' + wsl_path[6:].replace('/', '\\')
    return wsl_path.replace('/', '\\')


def _resolve_path(wsl_path: str) -> str:
    """将路径转换为当前 OS 可打开的格式。"""
    if not wsl_path:
        return wsl_path
    if os.name == 'nt':
        return _wsl_to_win(wsl_path)
    return wsl_path


# ─── Task tracker (SSE progress) ────────────────────────────────────────

import threading


class TaskTracker:
    """SSE 端点的内存任务进度存储。"""

    def __init__(self):
        self._tasks: dict = {}
        self._lock = threading.Lock()

    def create(self, task_id: str):
        with self._lock:
            self._tasks[task_id] = {
                'running': True,
                'total': 0,
                'done': 0,
                'current': '',
                'messages': [],
            }

    def update(self, task_id: str, **kwargs):
        with self._lock:
            if task_id in self._tasks:
                self._tasks[task_id].update(kwargs)

    def add_message(self, task_id: str, msg: str):
        with self._lock:
            if task_id in self._tasks:
                self._tasks[task_id]['messages'].append(msg)
                if len(self._tasks[task_id]['messages']) > 100:
                    self._tasks[task_id]['messages'] = self._tasks[task_id]['messages'][-100:]

    def get(self, task_id: str) -> dict:
        with self._lock:
            return dict(self._tasks.get(task_id, {}))

    def finish(self, task_id: str):
        with self._lock:
            if task_id in self._tasks:
                self._tasks[task_id]['running'] = False


_task_tracker = TaskTracker()


def get_task_tracker() -> TaskTracker:
    return _task_tracker
