"""批量操作 API 蓝图 — 跨资源类型的批量标签、删除、状态更新、文件移动/复制。"""

import os
import shutil

from flask import Blueprint, jsonify, request

from web.shared import get_excel, invalidate_excel_cache, _resolve_path
from web.server_state import invalidate_state
from web.validation import validate_resource, safe_str_list, error_response
from core.utils import resolve_conflict

batch_bp = Blueprint('batch', __name__, url_prefix='/api/batch')


@batch_bp.route('/tags', methods=['POST'])
def batch_tags():
    """批量添加/移除标签。"""
    data = request.get_json() or {}
    resource = data.get('resource', '')
    ids = data.get('ids', [])

    if not resource or not validate_resource(resource):
        return error_response(f'无效 resource: {resource}', 400)
    if not ids or not isinstance(ids, list) or len(ids) > 500:
        return error_response('请提供有效的 ids 列表（最多 500 条）', 400)

    add_tags = safe_str_list(data.get('add_tags', []), max_items=50, max_item_length=50)
    remove_tags = safe_str_list(data.get('remove_tags', []), max_items=50, max_item_length=50)
    if not add_tags and not remove_tags:
        return jsonify({'error': '请指定 add_tags 或 remove_tags'}), 400

    excel = get_excel(resource)
    updated = 0

    for record_id in ids:
        row = excel.find_row_by_id(record_id)
        if not row:
            continue
        record = excel._row_to_record([cell.value for cell in row])
        current_tags = record.get('tags', '') or ''

        tag_list = [t.strip() for t in current_tags.split(',') if t.strip()]

        for tag in add_tags:
            tag = tag.strip()
            if tag and tag not in tag_list:
                tag_list.append(tag)

        for tag in remove_tags:
            tag = tag.strip()
            tag_list = [t for t in tag_list if t != tag]

        new_tags = ','.join(tag_list)
        if new_tags != current_tags:
            excel.update_record(record_id, {'tags': new_tags})
            updated += 1

    if updated > 0:
        invalidate_excel_cache(resource)
        invalidate_state(resource)

    return jsonify({'success': True, 'updated': updated})


@batch_bp.route('/move', methods=['POST'])
def batch_move():
    """批量移动文件到目标目录，并更新 Excel 中的路径。

    请求体: { resource, ids, target_dir }
    """
    data = request.get_json() or {}
    resource = data.get('resource', '')
    ids = data.get('ids', [])
    target_dir = (data.get('target_dir', '') or '').strip()

    if not resource or not validate_resource(resource):
        return error_response(f'无效 resource: {resource}', 400)
    if not ids or not isinstance(ids, list) or len(ids) > 500:
        return error_response('请提供有效的 ids 列表（最多 500 条）', 400)
    if not target_dir:
        return error_response('请指定 target_dir', 400)

    os.makedirs(target_dir, exist_ok=True)

    excel = get_excel(resource)
    moved = 0
    errors = []

    for record_id in ids:
        row = excel.find_row_by_id(record_id)
        if not row:
            errors.append({'id': record_id, 'error': '未找到记录'})
            continue
        record = excel._row_to_record([cell.value for cell in row])
        source_path = record.get('file_path', '')
        if not source_path or not os.path.exists(source_path):
            errors.append({'id': record_id, 'error': '文件不存在'})
            continue

        file_name = os.path.basename(source_path)
        target_path = os.path.join(target_dir, file_name)
        target_path = resolve_conflict(target_path)

        try:
            shutil.move(source_path, target_path)
            excel.update_record(record_id, {'file_path': target_path})
            moved += 1
        except Exception as e:
            errors.append({'id': record_id, 'error': str(e)})

    if moved > 0:
        invalidate_excel_cache(resource)
        invalidate_state(resource)

    return jsonify({
        'success': True,
        'moved': moved,
        'errors': errors,
    })


@batch_bp.route('/copy', methods=['POST'])
def batch_copy():
    """批量复制文件到目标目录。

    请求体: { resource, ids, target_dir }
    """
    data = request.get_json() or {}
    resource = data.get('resource', '')
    ids = data.get('ids', [])
    target_dir = (data.get('target_dir', '') or '').strip()

    if not resource or not validate_resource(resource):
        return error_response(f'无效 resource: {resource}', 400)
    if not ids or not isinstance(ids, list) or len(ids) > 500:
        return error_response('请提供有效的 ids 列表（最多 500 条）', 400)
    if not target_dir:
        return error_response('请指定 target_dir', 400)

    os.makedirs(target_dir, exist_ok=True)

    excel = get_excel(resource)
    copied = 0
    errors = []

    for record_id in ids:
        row = excel.find_row_by_id(record_id)
        if not row:
            errors.append({'id': record_id, 'error': '未找到记录'})
            continue
        record = excel._row_to_record([cell.value for cell in row])
        source_path = record.get('file_path', '')
        if not source_path or not os.path.exists(source_path):
            errors.append({'id': record_id, 'error': '文件不存在'})
            continue

        file_name = os.path.basename(source_path)
        target_path = os.path.join(target_dir, file_name)
        target_path = resolve_conflict(target_path)

        try:
            shutil.copy2(source_path, target_path)
            copied += 1
        except Exception as e:
            errors.append({'id': record_id, 'error': str(e)})

    return jsonify({
        'success': True,
        'copied': copied,
        'errors': errors,
    })


@batch_bp.route('/delete', methods=['POST'])
def batch_delete():
    """批量删除记录，同时删除原始文件。

    请求体: { resource, ids }
    支持 resource: books, images, movies
    """
    data = request.get_json() or {}
    resource = data.get('resource', '')
    ids = data.get('ids', [])

    if not resource or not validate_resource(resource):
        return error_response(f'无效 resource: {resource}', 400)
    if not ids or not isinstance(ids, list) or len(ids) > 500:
        return error_response('请提供有效的 ids 列表（最多 500 条）', 400)

    excel = get_excel(resource)
    deleted = 0
    file_errors = []

    for record_id in ids:
        # 删除前先获取文件路径
        row = excel.find_row_by_id(record_id)
        file_path = ''
        if row:
            record = excel._row_to_record([cell.value for cell in row])
            file_path = record.get('file_path', '')

        if excel.delete_record(record_id):
            deleted += 1
            # 同时删除原始文件
            if file_path:
                resolved = _resolve_path(file_path)
                if os.path.exists(resolved):
                    try:
                        os.remove(resolved)
                    except OSError as e:
                        file_errors.append({
                            'id': record_id,
                            'file_path': resolved,
                            'error': str(e),
                        })

    if deleted > 0:
        invalidate_excel_cache(resource)
        invalidate_state(resource)

    return jsonify({
        'success': True,
        'deleted': deleted,
        'file_errors': file_errors,
    })


@batch_bp.route('/status', methods=['POST'])
def batch_status():
    """批量更新状态。"""
    data = request.get_json() or {}
    resource = data.get('resource', '')
    ids = data.get('ids', [])

    if not resource or not validate_resource(resource):
        return error_response(f'无效 resource: {resource}', 400)
    if not ids or not isinstance(ids, list) or len(ids) > 500:
        return error_response('请提供有效的 ids 列表（最多 500 条）', 400)

    status = (data.get('status', '') or '').strip()
    if not status:
        return jsonify({'error': '请指定 status'}), 400
    if len(status) > 50:
        return error_response('status 长度不能超过 50 字符', 400)

    excel = get_excel(resource)
    updated = 0

    for record_id in ids:
        if excel.update_record(record_id, {'status': status}):
            updated += 1

    if updated > 0:
        invalidate_excel_cache(resource)
        invalidate_state(resource)

    return jsonify({'success': True, 'updated': updated})
