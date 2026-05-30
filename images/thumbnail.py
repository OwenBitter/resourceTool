"""缩略图生成模块。

使用 Pillow 生成图片缩略图，缓存到 thumbnails/ 目录。
支持按需生成和批量预热。
"""

import os
import hashlib
from pathlib import Path
from typing import Optional

from PIL import Image

# 缩略图配置
MAX_SIZE = 300          # 最大边长 (px)
QUALITY = 85            # JPEG 质量
THUMB_DIR = 'thumbnails'  # 缩略图缓存目录（相对于 excel_dir）


def get_thumb_dir(excel_dir: str) -> str:
    """获取缩略图缓存目录，不存在则创建。"""
    thumb_dir = os.path.join(excel_dir, THUMB_DIR)
    os.makedirs(thumb_dir, exist_ok=True)
    return thumb_dir


def _thumb_filename(image_path: str) -> str:
    """根据源文件路径生成唯一的缩略图文件名。"""
    digest = hashlib.md5(image_path.encode('utf-8')).hexdigest()[:16]
    return f'{digest}.jpg'


def generate_thumbnail(image_path: str, excel_dir: str,
                       max_size: int = MAX_SIZE, quality: int = QUALITY) -> Optional[str]:
    """为指定图片生成缩略图，返回缩略图相对路径（相对于 excel_dir）。

    如果缩略图已缓存，直接返回已有路径。
    如果生成失败，返回 None。

    Args:
        image_path: 原始图片的绝对路径。
        excel_dir: Excel 存储目录（缩略图存放于此目录下的 thumbnails/）。
        max_size: 最大边长，默认 300px。
        quality: JPEG 压缩质量，默认 85。

    Returns:
        缩略图的相对路径 (如 'thumbnails/abc123.jpg')，失败返回 None。
    """
    if not os.path.exists(image_path):
        return None

    thumb_dir = get_thumb_dir(excel_dir)
    thumb_name = _thumb_filename(image_path)
    thumb_path = os.path.join(thumb_dir, thumb_name)

    # 如果已缓存，直接返回
    if os.path.exists(thumb_path):
        return os.path.join(THUMB_DIR, thumb_name)

    try:
        with Image.open(image_path) as img:
            # 处理方向信息
            try:
                exif = img.getexif()
                orientation = exif.get(274, 1)
                if orientation == 3:
                    img = img.rotate(180, expand=True)
                elif orientation == 6:
                    img = img.rotate(270, expand=True)
                elif orientation == 8:
                    img = img.rotate(90, expand=True)
            except Exception:
                pass

            # 转换到 RGB（处理 RGBA/调色板图）
            if img.mode in ('RGBA', 'P', 'LA'):
                img = img.convert('RGB')

            # 生成缩略图（保持宽高比）
            img.thumbnail((max_size, max_size), Image.LANCZOS)

            # 保存
            img.save(thumb_path, 'JPEG', quality=quality)

        return os.path.join(THUMB_DIR, thumb_name)

    except Exception as e:
        print(f'[thumbnail] 生成失败: {image_path} — {e}')
        return None


def generate_batch(image_paths: list[str], excel_dir: str,
                   max_size: int = MAX_SIZE, quality: int = QUALITY) -> dict[str, str]:
    """批量生成缩略图。

    Args:
        image_paths: 原始图片路径列表。
        excel_dir: Excel 存储目录。
        max_size: 最大边长。
        quality: JPEG 质量。

    Returns:
        {源路径: 缩略图相对路径} 的字典，失败项值为空字符串。
    """
    results = {}
    for path in image_paths:
        thumb = generate_thumbnail(path, excel_dir, max_size, quality)
        results[path] = thumb or ''
    return results


def get_thumbnail_abspath(thumb_rel_path: str, excel_dir: str) -> Optional[str]:
    """根据缩略图相对路径获取绝对路径。"""
    if not thumb_rel_path:
        return None
    full = os.path.join(excel_dir, thumb_rel_path)
    return full if os.path.exists(full) else None
