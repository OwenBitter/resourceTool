"""EXIF 元数据提取模块。

支持通过 Pillow 和 exifread 两种方式提取图片 EXIF 数据。
优先使用 exifread（提取更完整），降级到 Pillow。
"""

import io
import os
from datetime import datetime
from typing import Optional

from PIL import Image
from PIL.ExifTags import TAGS as PIL_TAGS


def extract_exif(image_path: str) -> dict:
    """从图片文件中提取 EXIF 元数据。

    Args:
        image_path: 图片文件绝对路径。

    Returns:
        包含 EXIF 字段的字典：
        {
            'camera': str,          # 相机型号
            'lens': str,            # 镜头型号
            'taken_at': str,        # 拍摄时间 (ISO format)
            'gps': str,             # GPS 坐标 "lat,lng"
            'iso': int,             # ISO 感光度
            'focal_length': str,    # 焦距 (mm)
            'aperture': str,        # 光圈 (F值)
            'shutter_speed': str,   # 快门速度
            'width': int,           # 图片宽度
            'height': int,          # 图片高度
            'orientation': int,     # 旋转方向
            'software': str,        # 处理软件
        }
        不存在的字段值为空字符串或 0。
    """
    result = {
        'camera': '',
        'lens': '',
        'taken_at': '',
        'gps': '',
        'iso': 0,
        'focal_length': '',
        'aperture': '',
        'shutter_speed': '',
        'width': 0,
        'height': 0,
        'orientation': 0,
        'software': '',
    }

    if not os.path.exists(image_path):
        return result

    # 首先尝试 exifread（提取更完整）
    try:
        _extract_exifread(image_path, result)
    except ImportError:
        pass
    except Exception:
        pass

    # 用 Pillow 补充基础信息
    try:
        _extract_pillow(image_path, result)
    except Exception:
        pass

    return result


def _extract_exifread(image_path: str, result: dict):
    """使用 exifread 库提取 EXIF。"""
    import exifread

    with open(image_path, 'rb') as f:
        tags = exifread.process_file(f, details=False)

    # 相机型号
    if 'Image Make' in tags and 'Image Model' in tags:
        make = str(tags['Image Make']).strip()
        model = str(tags['Image Model']).strip()
        result['camera'] = f'{make} {model}' if make not in model else model
    elif 'Image Model' in tags:
        result['camera'] = str(tags['Image Model']).strip()

    # 镜头信息
    if 'EXIF LensModel' in tags:
        result['lens'] = str(tags['EXIF LensModel']).strip()

    # 拍摄时间
    for tag_name in ('EXIF DateTimeOriginal', 'EXIF DateTimeDigitized', 'Image DateTime'):
        if tag_name in tags:
            date_str = str(tags[tag_name]).strip()
            try:
                dt = datetime.strptime(date_str, '%Y:%m:%d %H:%M:%S')
                result['taken_at'] = dt.isoformat()
            except ValueError:
                result['taken_at'] = date_str
            break

    # GPS 坐标
    gps_info = _extract_gps_exifread(tags)
    if gps_info:
        result['gps'] = gps_info

    # ISO
    if 'EXIS ISOSpeedRatings' in tags:
        try:
            result['iso'] = int(str(tags['EXIF ISOSpeedRatings']))
        except ValueError:
            pass
    elif 'EXIF PhotographicSensitivity' in tags:
        try:
            result['iso'] = int(str(tags['EXIF PhotographicSensitivity']))
        except ValueError:
            pass

    # 焦距
    if 'EXIF FocalLength' in tags:
        result['focal_length'] = str(tags['EXIF FocalLength'])

    # 光圈
    if 'EXIF FNumber' in tags:
        result['aperture'] = str(tags['EXIF FNumber'])

    # 快门速度
    if 'EXIF ExposureTime' in tags:
        result['shutter_speed'] = str(tags['EXIF ExposureTime'])

    # 软件
    if 'Image Software' in tags:
        result['software'] = str(tags['Image Software']).strip()

    # 方向
    if 'Image Orientation' in tags:
        try:
            result['orientation'] = int(str(tags['Image Orientation']))
        except ValueError:
            pass


def _extract_gps_exifread(tags: dict) -> str:
    """从 exifread 标签中提取 GPS 坐标，返回 'lat,lng' 字符串。"""
    try:
        lat_ref = str(tags.get('GPS GPSLatitudeRef', 'N'))
        lat_vals = tags.get('GPS GPSLatitude')
        lon_ref = str(tags.get('GPS GPSLongitudeRef', 'E'))
        lon_vals = tags.get('GPS GPSLongitude')

        if lat_vals and lon_vals:
            lat = _dms_to_decimal(lat_vals.values if hasattr(lat_vals, 'values') else lat_vals)
            lon = _dms_to_decimal(lon_vals.values if hasattr(lon_vals, 'values') else lon_vals)

            if lat_ref in ('S', 's'):
                lat = -lat
            if lon_ref in ('W', 'w'):
                lon = -lon
            return f'{lat:.6f},{lon:.6f}'
    except Exception:
        pass
    return ''


def _dms_to_decimal(dms) -> float:
    """将度分秒 (度, 分, 秒) 转换为十进制。"""
    try:
        dms = list(dms)
        degrees = float(dms[0])
        minutes = float(dms[1]) / 60.0
        seconds = float(dms[2]) / 3600.0
        return round(degrees + minutes + seconds, 6)
    except (IndexError, ValueError, TypeError):
        return 0.0


def _extract_pillow(image_path: str, result: dict):
    """使用 Pillow 补充基础信息和 EXIF。"""
    with Image.open(image_path) as img:
        result['width'] = img.width
        result['height'] = img.height

        exif_data = img.getexif()
        if not exif_data:
            return

        # 如果 exifread 没找到相机，尝试从 Pillow 获取
        if not result['camera']:
            make = exif_data.get(271, '')   # Make
            model = exif_data.get(272, '')  # Model
            if make and model:
                result['camera'] = f'{make} {model}' if str(make) not in str(model) else str(model)
            elif model:
                result['camera'] = str(model)

        # 如果 exifread 没找到拍摄时间
        if not result['taken_at']:
            date_str = exif_data.get(36867, '') or exif_data.get(36868, '')  # DateTimeOriginal / DateTimeDigitized
            if date_str:
                try:
                    dt = datetime.strptime(str(date_str), '%Y:%m:%d %H:%M:%S')
                    result['taken_at'] = dt.isoformat()
                except ValueError:
                    result['taken_at'] = str(date_str)

        # 如果 exifread 没找到方向
        if not result['orientation']:
            result['orientation'] = exif_data.get(274, 0)

        # 如果 exifread 没找到 ISO
        if not result['iso']:
            try:
                result['iso'] = int(exif_data.get(34855, 0))
            except (ValueError, TypeError):
                pass
