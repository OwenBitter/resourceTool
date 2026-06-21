"""图片 CRUD API 蓝图。

提供图片管理、缩略图服务、EXIF 提取、去重检测等功能。
"""

import os

from flask import Blueprint, jsonify, request, send_file

from web.shared import get_excel, invalidate_excel_cache, get_config_dir, filter_records, _resolve_path
from web.server_state import invalidate_state
from web.validation import safe_int, safe_string, safe_str_list, validate_sort, error_response
from images.exif_reader import extract_exif
from images.thumbnail import generate_thumbnail
from images.deduplicator import compute_md5, compute_phash, find_all_duplicates

images_bp = Blueprint('images', __name__, url_prefix='/api/images')

# 允许的图片扩展名
IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff', '.tif'}


def _format(record: dict) -> dict:
    """格式化图片记录为 API 响应格式。"""
    thumb_rel = record.get('_thumb_rel', '')
    return {
        'image_id': record.get('image_id', ''),
        'file_name': record.get('file_name', ''),
        'file_path': record.get('file_path', ''),
        'file_size': record.get('file_size', ''),
        'width': record.get('width', 0),
        'height': record.get('height', 0),
        'camera': record.get('camera', ''),
        'taken_at': record.get('taken_at', ''),
        'gps': record.get('gps', ''),
        'md5': record.get('md5', ''),
        'phash': record.get('phash', ''),
        'tags': record.get('tags', ''),
        'added_at': record.get('added_at', ''),
        'thumb_url': f'/api/images/{record.get("image_id", "")}/thumbnail' if thumb_rel else '',
    }


def _is_image_file(file_path: str) -> bool:
    """判断文件是否为支持的图片格式。"""
    ext = os.path.splitext(file_path)[1].lower()
    return ext in IMAGE_EXTENSIONS


@images_bp.route('', methods=['GET'])
def list_images():
    """获取图片列表。支持分页和筛选。"""
    excel = get_excel('images')
    records = excel.get_all_records()

    # 筛选参数
    search = safe_string(request.args.get('search', ''), max_length=200)
    tags_filter = safe_str_list(request.args.getlist('tags'), max_items=50, max_item_length=50)
    ALLOWED_SORT = ['file_name', 'file_size', 'taken_at', 'added_at']
    sort_by = request.args.get('sort_by', 'added_at')
    sort_order = request.args.get('sort_order', 'desc')
    sort_by, sort_order = validate_sort(sort_by, sort_order, ALLOWED_SORT, default_sort='added_at')

    filtered = filter_records(records, search=search, tags_filter=tags_filter)

    # 排序
    reverse = sort_order == 'desc'
    if sort_by == 'file_name':
        filtered.sort(key=lambda r: r.get('file_name', ''), reverse=reverse)
    elif sort_by == 'file_size':
        filtered.sort(key=lambda r: int(r.get('file_size', 0) or 0), reverse=reverse)
    elif sort_by == 'taken_at':
        filtered.sort(key=lambda r: r.get('taken_at', ''), reverse=reverse)
    elif sort_by == 'added_at':
        filtered.sort(key=lambda r: r.get('added_at', ''), reverse=reverse)

    # 分页
    page = safe_int(request.args.get('page'), 1, min_val=1)
    per_page = safe_int(request.args.get('per_page'), 50, min_val=1, max_val=500)
    total = len(filtered)
    start = (page - 1) * per_page
    end = start + per_page
    page_records = filtered[start:end]

    return jsonify({
        'records': [_format(r) for r in page_records],
        'total': total,
        'page': page,
        'per_page': per_page,
    })


@images_bp.route('/<image_id>', methods=['GET'])
def get_image(image_id: str):
    """获取单张图片详情（含 EXIF 完整信息）。"""
    excel = get_excel('images')
    row = excel.find_row_by_id(image_id)
    if not row:
        return jsonify({'error': '未找到该图片'}), 404

    record = excel._row_to_record([cell.value for cell in row])
    return jsonify(_format(record))


@images_bp.route('/<image_id>', methods=['PATCH'])
def update_image(image_id: str):
    """更新图片信息。"""
    data = request.get_json()
    if not data:
        return jsonify({'error': '请求体为空'}), 400

    excel = get_excel('images')
    success = excel.update_record(image_id, data)
    if not success:
        return jsonify({'error': '未找到该图片'}), 404

    invalidate_excel_cache('images')
    invalidate_state('images')
    return jsonify({'success': True})


@images_bp.route('/<image_id>', methods=['DELETE'])
def delete_image(image_id: str):
    """删除图片记录（不删除源文件）。"""
    excel = get_excel('images')
    success = excel.delete_record(image_id)
    if not success:
        return jsonify({'error': '未找到该图片'}), 404

    invalidate_excel_cache('images')
    invalidate_state('images')
    return jsonify({'success': True})


@images_bp.route('/<image_id>/thumbnail', methods=['GET'])
def serve_thumbnail(image_id: str):
    """提供缩略图文件。"""
    excel = get_excel('images')
    row = excel.find_row_by_id(image_id)
    if not row:
        return jsonify({'error': '未找到该图片'}), 404

    record = excel._row_to_record([cell.value for cell in row])
    file_path = _resolve_path(record.get('file_path', ''))
    if not file_path or not os.path.exists(file_path):
        return jsonify({'error': '源文件不存在'}), 404

    excel_dir = get_config_dir()
    thumb_rel = generate_thumbnail(file_path, excel_dir)
    if not thumb_rel:
        return jsonify({'error': '生成缩略图失败'}), 500

    thumb_abs = os.path.join(excel_dir, thumb_rel)
    return send_file(thumb_abs, mimetype='image/jpeg')


@images_bp.route('/<image_id>/file', methods=['GET'])
def serve_image_file(image_id: str):
    """提供原始图片文件（用于预览）。"""
    excel = get_excel('images')
    row = excel.find_row_by_id(image_id)
    if not row:
        return jsonify({'error': '未找到该图片'}), 404

    record = excel._row_to_record([cell.value for cell in row])
    file_path = _resolve_path(record.get('file_path', ''))
    if not file_path or not os.path.exists(file_path):
        return jsonify({'error': '源文件不存在'}), 404

    return send_file(file_path)


@images_bp.route('/import', methods=['POST'])
def import_images():
    """批量导入图片文件。

    请求体：{ file_paths: [str, ...] }
    导入时自动提取 EXIF、计算 MD5/pHash、生成缩略图。
    """
    data = request.get_json()
    if not data or 'file_paths' not in data:
        return jsonify({'error': '请提供 file_paths 列表'}), 400

    file_paths = data['file_paths']
    if isinstance(file_paths, str):
        file_paths = [file_paths]

    excel = get_excel('images')
    excel_dir = get_config_dir()
    results = []

    for fp in file_paths:
        fp = os.path.abspath(fp)
        if not os.path.exists(fp):
            results.append({'file_path': fp, 'status': 'not_found'})
            continue

        if not _is_image_file(fp):
            results.append({'file_path': fp, 'status': 'skipped', 'reason': '不支持的图片格式'})
            continue

        file_name = os.path.basename(fp)
        file_size = os.path.getsize(fp)

        # 计算哈希
        md5 = compute_md5(fp)
        phash = compute_phash(fp)

        # 提取 EXIF
        exif = extract_exif(fp)

        # 生成缩略图
        thumb_rel = generate_thumbnail(fp, excel_dir)

        record = {
            'file_name': file_name,
            'file_path': fp,
            'file_size': str(file_size),
            'width': exif.get('width', 0),
            'height': exif.get('height', 0),
            'camera': exif.get('camera', ''),
            'taken_at': exif.get('taken_at', ''),
            'gps': exif.get('gps', ''),
            'md5': md5,
            'phash': phash or '',
            '_thumb_rel': thumb_rel or '',
        }

        status = excel.add_or_update_record(record, save=False)
        results.append({
            'file_path': fp,
            'file_name': file_name,
            'width': record['width'],
            'height': record['height'],
            'md5': md5,
            'status': status,
        })

    excel.save()
    invalidate_excel_cache('images')
    invalidate_state('images')

    return jsonify({'results': results, 'total': len(results)})


@images_bp.route('/preview', methods=['POST'])
def preview_import():
    """预览导入效果（不保存，仅分析文件）。

    请求体：{ file_paths: [str, ...] }
    返回每个文件的分析结果（EXIF、MD5、是否为重复）。
    """
    data = request.get_json()
    if not data or 'file_paths' not in data:
        return jsonify({'error': '请提供 file_paths 列表'}), 400

    file_paths = data['file_paths']
    if isinstance(file_paths, str):
        file_paths = [file_paths]

    # 获取现有记录的 MD5 集合
    excel = get_excel('images')
    existing_records = excel.get_all_records()
    existing_md5s = {r.get('md5', '') for r in existing_records if r.get('md5')}

    results = []
    for fp in file_paths:
        fp = os.path.abspath(fp)
        if not os.path.exists(fp):
            results.append({'file_path': fp, 'status': 'not_found'})
            continue

        if not _is_image_file(fp):
            results.append({'file_path': fp, 'status': 'skipped', 'reason': '不支持的图片格式'})
            continue

        file_name = os.path.basename(fp)
        file_size = os.path.getsize(fp)

        md5 = compute_md5(fp)
        phash_val = compute_phash(fp)
        exif = extract_exif(fp)

        is_duplicate = md5 in existing_md5s

        results.append({
            'file_path': fp,
            'file_name': file_name,
            'file_size': file_size,
            'width': exif.get('width', 0),
            'height': exif.get('height', 0),
            'camera': exif.get('camera', ''),
            'taken_at': exif.get('taken_at', ''),
            'md5': md5,
            'phash': phash_val,
            'is_duplicate': is_duplicate,
        })

    return jsonify({'results': results, 'total': len(results)})


@images_bp.route('/duplicates', methods=['GET'])
def get_duplicates():
    """获取所有图片的重复检测结果。"""
    excel = get_excel('images')
    records = excel.get_all_records()

    phash_threshold = safe_int(request.args.get('threshold'), 10, min_val=1, max_val=100)
    result = find_all_duplicates(records, phash_threshold)

    return jsonify(result)


@images_bp.route('/scan', methods=['POST'])
def scan_directories():
    """扫描目录，查找所有图片文件。"""
    data = request.get_json() or {}
    search_dirs = data.get('search_dirs', [])
    if not search_dirs:
        return jsonify({'error': '请提供 search_dirs 目录列表'}), 400

    found = []
    for directory in search_dirs:
        directory = os.path.abspath(directory)
        if not os.path.isdir(directory):
            continue
        for root, _, files in os.walk(directory):
            for fname in files:
                if _is_image_file(fname):
                    found.append(os.path.join(root, fname))

    # 检查哪些已经在数据库中
    excel = get_excel('images')
    existing_records = excel.get_all_records()
    existing_paths = {r.get('file_path', '') for r in existing_records}

    items = []
    for fp in sorted(found):
        fname = os.path.basename(fp)
        items.append({
            'file_path': fp,
            'file_name': fname,
            'size': os.path.getsize(fp),
            'already_imported': fp in existing_paths,
        })

    return jsonify({
        'found': len(items),
        'items': items,
    })


@images_bp.route('/validate-paths', methods=['POST'])
def validate_paths():
    """验证所有图片文件路径，报告丢失的文件。"""
    excel = get_excel('images')
    records = excel.get_all_records()
    missing = []
    valid = 0
    for r in records:
        fp = _resolve_path(r.get('file_path', ''))
        if fp and os.path.exists(fp):
            valid += 1
        else:
            missing.append({
                'image_id': r.get('image_id', ''),
                'file_name': r.get('file_name', ''),
                'file_path': fp,
            })
    return jsonify({
        'total': len(records),
        'valid': valid,
        'missing_count': len(missing),
        'missing': missing,
    })
