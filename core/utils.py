"""共享工具函数 — 文件操作、冲突处理、格式化。从 movieTool 移植。"""

import os


def resolve_conflict(path):
    """如果路径已存在，追加 _1, _2, ... 直到找到空闲名称。"""
    if not os.path.exists(path):
        return path
    base, ext = os.path.splitext(path)
    index = 1
    while os.path.exists(path):
        path = f'{base}_{index}{ext}'
        index += 1
    return path


def format_file_size(size_bytes: int) -> str:
    """将字节数格式化为人类可读字符串 (例如 '6.27 GB')。"""
    if size_bytes < 1024:
        return f'{size_bytes} B'
    if size_bytes < 1024 ** 2:
        return f'{size_bytes / 1024:.2f} KB'
    if size_bytes < 1024 ** 3:
        return f'{size_bytes / (1024 ** 2):.2f} MB'
    if size_bytes < 1024 ** 4:
        return f'{size_bytes / (1024 ** 3):.2f} GB'
    return f'{size_bytes / (1024 ** 4):.2f} TB'


def parse_size_to_bytes(size_str: str) -> int:
    """解析 '6.27 GB' 格式字符串为整数字节数。失败返回 0。"""
    try:
        parts = size_str.strip().split()
        if len(parts) == 2:
            val = float(parts[0])
            unit = parts[1].upper()
            multipliers = {'TB': 1024**4, 'GB': 1024**3, 'MB': 1024**2, 'KB': 1024}
            return int(val * multipliers.get(unit, 1))
    except (ValueError, IndexError):
        pass
    return 0


def generate_file_id(file_path: str, prefix_len: int = 12) -> str:
    """使用 SHA-1 哈希生成稳定的文件 ID。"""
    import hashlib
    digest = hashlib.sha1(file_path.encode('utf-8')).hexdigest()
    return digest[:prefix_len].upper()
