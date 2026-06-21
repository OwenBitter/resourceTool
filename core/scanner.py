"""Scanner — 自动扫描目录发现新影片并入库。

从 movieTool 移植适配，使用 resourceTool 的 ResourceExcelManager 和 config 结构。

用法:
    scanner = Scanner(config, excel_manager, logger)
    result = scanner.scan_all()  # 返回 {total, added, updated}
"""

import os
from datetime import datetime

from core.utils import format_file_size

# 支持的视频格式
SUPPORTED_VIDEO_EXTS = {
    '.mp4', '.mkv', '.avi', '.wmv', '.mov', '.flv',
    '.ts', '.m2ts', '.iso', '.rmvb', '.webm',
}


class Scanner:
    """扫描下载目录，发现新文件并添加到 Excel。"""

    def __init__(self, config: dict, excel_manager, logger=None):
        self.config = config
        self.excel_manager = excel_manager
        self.logger = logger
        self.movie_dirs = config.get('path_config', {}).get('movie_dirs', [])
        self.supported_formats = [
            fmt.lower()
            for fmt in config.get('format_config', {}).get('supported_formats', [])
        ] or SUPPORTED_VIDEO_EXTS

    def scan_all(self) -> dict:
        """扫描所有配置目录，返回统计。"""
        total = 0
        added = 0
        updated = 0
        errors = 0

        if not self.movie_dirs:
            raise ValueError('config.json 中未配置 movie_dirs')

        for scan_dir in self.movie_dirs:
            if not os.path.isdir(scan_dir):
                if self.logger:
                    self.logger.warning(f'目录不存在，跳过: {scan_dir}')
                continue

            for root, _, files in os.walk(scan_dir):
                for name in files:
                    _, ext = os.path.splitext(name)
                    if ext.lower() not in self.supported_formats:
                        continue
                    total += 1
                    file_path = os.path.abspath(os.path.join(root, name))
                    try:
                        movie_info = self._build_movie_info(file_path)
                        result = self.excel_manager.add_or_update_record(
                            movie_info, save=False
                        )
                        if result == 'added':
                            added += 1
                        elif result == 'updated':
                            updated += 1
                    except Exception as e:
                        errors += 1
                        if self.logger:
                            self.logger.error(f'扫描文件出错 {file_path}: {e}')

        # 批量写入
        if total > 0:
            self.excel_manager.save()
            self.excel_manager._invalidate_row_index()

        return {
            'total': total,
            'added': added,
            'updated': updated,
            'errors': errors,
        }

    def scan_directory(self, scan_dir: str) -> dict:
        """扫描单个指定目录。"""
        total = 0
        added = 0
        updated = 0
        errors = 0

        if not os.path.isdir(scan_dir):
            raise FileNotFoundError(f'目录不存在: {scan_dir}')

        for root, _, files in os.walk(scan_dir):
            for name in files:
                _, ext = os.path.splitext(name)
                if ext.lower() not in self.supported_formats:
                    continue
                total += 1
                file_path = os.path.abspath(os.path.join(root, name))
                try:
                    movie_info = self._build_movie_info(file_path)
                    result = self.excel_manager.add_or_update_record(
                        movie_info, save=False
                    )
                    if result == 'added':
                        added += 1
                    elif result == 'updated':
                        updated += 1
                except Exception as e:
                    errors += 1
                    if self.logger:
                        self.logger.error(f'扫描文件出错 {file_path}: {e}')

        if total > 0:
            self.excel_manager.save()
            self.excel_manager._invalidate_row_index()

        return {
            'total': total,
            'added': added,
            'updated': updated,
            'errors': errors,
        }

    def _build_movie_info(self, file_path: str) -> dict:
        """根据文件路径构建电影记录信息。"""
        file_name = os.path.basename(file_path)
        file_size = os.path.getsize(file_path)
        mtime = os.path.getmtime(file_path)
        downloaded_at = datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M:%S')

        return {
            'file_name': file_name,
            'movie_name': os.path.splitext(file_name)[0],
            'file_path': file_path,
            'file_size': format_file_size(file_size),
            'status': 'new',
            'downloaded_at': downloaded_at,
        }
