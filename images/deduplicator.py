"""图片去重模块。

支持两种去重方式：
1. MD5 精确去重 — 文件内容完全一致
2. 感知哈希（pHash）相似去重 — 视觉相似度匹配
"""

import os
import hashlib
from typing import Optional

from PIL import Image


def compute_md5(image_path: str) -> str:
    """计算图片文件的 MD5 哈希值（用于精确去重）。"""
    h = hashlib.md5()
    with open(image_path, 'rb') as f:
        for chunk in iter(lambda: f.read(8192), b''):
            h.update(chunk)
    return h.hexdigest().upper()


def compute_phash(image_path: str, hash_size: int = 8) -> Optional[str]:
    """计算图片的感知哈希（pHash）值（用于相似去重）。

    使用 imagehash 的 phash 算法，返回十六进制字符串。
    如果无法处理图片或未安装 imagehash，返回 None。

    Args:
        image_path: 图片文件路径。
        hash_size: 哈希大小，默认 8（生成 64 位哈希）。

    Returns:
        十六进制哈希字符串，失败返回 None。
    """
    try:
        import imagehash
        with Image.open(image_path) as img:
            h = imagehash.phash(img, hash_size=hash_size)
            return str(h).upper()
    except ImportError:
        # 降级：用简化的平均哈希
        return _avg_hash(image_path, hash_size)
    except Exception:
        return None


def _avg_hash(image_path: str, hash_size: int = 8) -> Optional[str]:
    """简化版平均哈希（无需 imagehash 库）。"""
    try:
        with Image.open(image_path) as img:
            img = img.convert('L').resize((hash_size, hash_size), Image.LANCZOS)
            pixels = list(img.getdata())
            avg = sum(pixels) / len(pixels)
            bits = ''.join('1' if p > avg else '0' for p in pixels)
            # 二进制转十六进制
            hex_str = hex(int(bits, 2))[2:].upper().zfill(hash_size * 2)
            return hex_str
    except Exception:
        return None


def hamming_distance(hash1: str, hash2: str) -> int:
    """计算两个十六进制哈希字符串之间的汉明距离。"""
    # 统一处理前缀
    h1 = hash1.replace('0x', '').upper()
    h2 = hash2.replace('0x', '').upper()

    max_len = max(len(h1), len(h2))
    h1 = h1.zfill(max_len)
    h2 = h2.zfill(max_len)

    distance = 0
    for a, b in zip(h1, h2):
        x = int(a, 16) ^ int(b, 16)
        distance += bin(x).count('1')
    return distance


def find_exact_duplicates(records: list[dict], image_dir: str) -> list[dict]:
    """在记录列表中查找 MD5 重复项。

    Args:
        records: 包含 'md5' 和 'file_path' 字段的记录列表。
        image_dir: 图片所在目录（用于计算 MD5）。

    Returns:
        [{'md5': str, 'duplicates': [record, ...]}] 分组列表。
    """
    md5_groups = {}
    for rec in records:
        file_path = rec.get('file_path', '')
        if not os.path.exists(file_path):
            continue
        md5 = rec.get('md5') or compute_md5(file_path)
        md5_groups.setdefault(md5, []).append(rec)

    return [
        {'md5': md5, 'count': len(group), 'duplicates': group}
        for md5, group in md5_groups.items() if len(group) > 1
    ]


def find_similar_duplicates(records: list[dict],
                            threshold: int = 10) -> list[dict]:
    """通过感知哈希查找相似图片。

    对每对记录的 phash 计算汉明距离，低于 threshold 的视为相似。

    Args:
        records: 包含 'phash' 和 'file_path' 字段的记录列表。
        threshold: 汉明距离阈值，默认 10（越低越严格）。

    Returns:
        [{'distance': int, 'a': record, 'b': record}] 列表。
    """
    # 只取有 phash 的记录
    hashed = [(r, r.get('phash', ''))
              for r in records if r.get('phash')]
    if len(hashed) < 2:
        return []

    similar = []
    for i in range(len(hashed)):
        for j in range(i + 1, len(hashed)):
            r1, h1 = hashed[i]
            r2, h2 = hashed[j]
            if not h1 or not h2:
                continue
            dist = hamming_distance(h1, h2)
            if dist <= threshold:
                # 跳过 MD5 也完全一致的情况（已在精确去重中处理）
                if r1.get('md5') == r2.get('md5'):
                    continue
                similar.append({
                    'distance': dist,
                    'a': r1,
                    'b': r2,
                })
    similar.sort(key=lambda x: x['distance'])
    return similar


def find_all_duplicates(records: list[dict],
                        phash_threshold: int = 10) -> dict:
    """综合去重检测 — 同时返回精确去重和相似去重结果。

    Args:
        records: 记录列表。
        phash_threshold: 感知哈希阈值。

    Returns:
        {'exact': [...], 'similar': [...], 'exact_count': int, 'similar_count': int}
    """
    exact = find_exact_duplicates(records, '')
    similar = find_similar_duplicates(records, phash_threshold)
    return {
        'exact': exact,
        'similar': similar,
        'exact_count': len(exact),
        'similar_count': len(similar),
    }
