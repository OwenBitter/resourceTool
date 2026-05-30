"""跨文件夹搜索与归集工具。

参考《跨文件夹文件查找与覆盖工具.py》的功能模式：
- 在多个目录中递归搜索图书文件
- 按文件类型/扩展名过滤
- 自动检测重复文件
- 支持归集到目标目录
"""

import os
import shutil
from pathlib import Path


# 支持的图书文件扩展名
BOOK_EXTENSIONS = {
    '.txt', '.epub', '.pdf', '.mobi', '.azw3',
    '.doc', '.docx', '.rtf', '.chm', '.djvu',
}


def find_books(search_dirs, extensions=None, recursive=True):
    """在指定目录中搜索图书文件。

    Args:
        search_dirs: 要搜索的目录列表
        extensions: 文件扩展名集合，默认 BOOK_EXTENSIONS
        recursive: 是否递归搜索子目录

    Returns:
        list[dict]: 每个文件的信息字典
    """
    if extensions is None:
        extensions = BOOK_EXTENSIONS

    found = []
    seen_paths = set()

    for search_dir in search_dirs:
        search_path = Path(search_dir).expanduser().resolve()
        if not search_path.exists():
            continue

        if recursive:
            iterator = search_path.rglob('*')
        else:
            iterator = search_path.glob('*')

        for item in iterator:
            if not item.is_file():
                continue
            ext = item.suffix.lower()
            if ext not in extensions:
                continue

            abs_path = str(item.resolve())
            if abs_path in seen_paths:
                continue
            seen_paths.add(abs_path)

            stat = item.stat()
            found.append({
                'file_name': item.name,
                'file_path': abs_path,
                'file_size': stat.st_size,
                'format': ext.lstrip('.'),
                'parent_dir': str(item.parent),
            })

    return found


def find_duplicates(books):
    """在图书列表中检测重复文件（基于文件名 + 大小）。

    Args:
        books: find_books() 返回的列表

    Returns:
        list[list[dict]]: 每组重复文件
    """
    # 按 (文件名, 大小) 分组
    groups = {}
    for book in books:
        key = (book['file_name'], book['file_size'])
        groups.setdefault(key, []).append(book)

    return [group for group in groups.values() if len(group) > 1]


def collect_to_directory(books, target_dir, copy=True, resolve_conflict=True):
    """将图书文件归集到目标目录。

    Args:
        books: find_books() 返回的列表
        target_dir: 目标目录
        copy: True=复制, False=移动
        resolve_conflict: 是否自动解决冲突

    Returns:
        list[dict]: 操作结果列表，每项含 {file_name, source, target, status}
    """
    target_path = Path(target_dir).expanduser().resolve()
    target_path.mkdir(parents=True, exist_ok=True)

    results = []
    for book in books:
        source = Path(book['file_path'])
        target = target_path / source.name

        status = 'skipped'
        if target.exists():
            if resolve_conflict:
                # 追加 _1, _2 等
                stem = target.stem
                ext = target.suffix
                counter = 1
                while target.exists():
                    target = target_path / f'{stem}_{counter}{ext}'
                    counter += 1
                status = 'resolved'
            else:
                results.append({
                    'file_name': source.name,
                    'source': str(source),
                    'target': str(target),
                    'status': 'conflict',
                })
                continue

        try:
            if copy:
                shutil.copy2(str(source), str(target))
                status = status if status != 'skipped' else 'copied'
            else:
                shutil.move(str(source), str(target))
                status = status if status != 'skipped' else 'moved'
        except (shutil.Error, OSError) as e:
            status = f'error: {e}'

        results.append({
            'file_name': source.name,
            'source': str(source),
            'target': str(target),
            'status': status,
        })

    return results
