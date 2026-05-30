"""标签管理 API 蓝图。"""

import json

from flask import Blueprint, jsonify, request

from web.shared import get_excel, invalidate_excel_cache, get_tag_config, CONFIG_PATH
from web.server_state import get_state, invalidate_state
from web.validation import safe_string, safe_str_list, validate_resource, error_response
from core.tag_utils import merge_tags

tags_bp = Blueprint('tags', __name__, url_prefix='/api/tags')

RESOURCE_TYPES = ['books', 'images', 'movies']


def _load_config():
    try:
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _save_config(config: dict):
    with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


@tags_bp.route('', methods=['GET'])
def list_tags():
    """获取指定资源类型的标签及其使用计数。"""
    resource = request.args.get('resource', 'books')
    if not validate_resource(resource):
        return error_response(f'未知资源类型: {resource}', 400)
    excel = get_excel(resource)
    state = get_state(resource)
    state.ensure_fresh(excel)

    usage = state.tags_usage
    tag_config = get_tag_config()
    available = tag_config.get('available_tags', [])

    predefined = []
    for tag in available:
        predefined.append({'name': tag, 'count': usage.get(tag, 0)})
    predefined.sort(key=lambda t: (-t['count'], t['name']))

    custom_tags = [{'name': t, 'count': c} for t, c in usage.items() if t not in available]
    custom_tags.sort(key=lambda t: (-t['count'], t['name']))

    return jsonify({
        'predefined': predefined,
        'custom': custom_tags,
        'total_tags': len(usage),
    })


@tags_bp.route('/usage', methods=['GET'])
def tags_usage_all():
    """获取所有资源类型的标签使用统计。"""
    result = {}
    all_tags = set()
    for rt in RESOURCE_TYPES:
        try:
            excel = get_excel(rt)
            state = get_state(rt)
            state.ensure_fresh(excel)
            usage = state.tags_usage
            result[rt] = dict(usage)
            for t in usage:
                all_tags.add(t)
        except ValueError:
            result[rt] = {}

    # 聚合所有资源的标签使用
    aggregated = {}
    for t in all_tags:
        aggregated[t] = sum(result[rt].get(t, 0) for rt in RESOURCE_TYPES)

    # 预定义标签
    tag_config = get_tag_config()
    available = tag_config.get('available_tags', [])

    predefined = []
    for tag in available:
        predefined.append({
            'name': tag,
            'count': aggregated.get(tag, 0),
            'per_resource': {rt: result[rt].get(tag, 0) for rt in RESOURCE_TYPES},
        })

    custom_tags = [{
        'name': t,
        'count': c,
        'per_resource': {rt: result[rt].get(t, 0) for rt in RESOURCE_TYPES},
    } for t, c in sorted(aggregated.items(), key=lambda x: -x[1]) if t not in available]

    return jsonify({
        'predefined': predefined,
        'custom': custom_tags,
        'total_tags': len(aggregated),
        'by_resource': {rt: len(result[rt]) for rt in RESOURCE_TYPES},
    })


@tags_bp.route('/predefined', methods=['POST'])
def add_predefined_tag():
    """添加预定义标签。"""
    from web.validation import require_json
    data, err = require_json(request, required_fields=['tag'])
    if err:
        return err

    tag = safe_string(data['tag'], max_length=50)
    if not tag:
        return error_response('标签名称不能为空', 400)
    config = _load_config()
    available = config.setdefault('tag_config', {}).setdefault('available_tags', [])

    if tag in available:
        return jsonify({'error': '标签已存在'}), 409

    available.append(tag)
    _save_config(config)
    return jsonify({'success': True, 'tag': tag, 'tags': available})


@tags_bp.route('/predefined', methods=['DELETE'])
def remove_predefined_tag():
    """移除预定义标签。"""
    tag = safe_string(request.args.get('tag', ''), max_length=50)
    if not tag:
        return error_response('请提供标签名称', 400)

    config = _load_config()
    available = config.get('tag_config', {}).get('available_tags', [])

    if tag not in available:
        return jsonify({'error': '标签不存在'}), 404

    available.remove(tag)
    _save_config(config)
    return jsonify({'success': True, 'tag': tag, 'tags': available})


@tags_bp.route('/predefined/<tagname>', methods=['PUT'])
def rename_predefined_tag(tagname):
    """重命名预定义标签（跨所有资源类型更新记录）。"""
    data = request.get_json() or {}
    new_name = safe_string(data.get('new_name', ''), max_length=50)
    if not new_name:
        return error_response('新标签名不能为空', 400)

    config = _load_config()
    available = config.get('tag_config', {}).get('available_tags', [])
    if tagname not in available:
        return jsonify({'error': f'标签「{tagname}」不存在'}), 404
    if new_name in available:
        return jsonify({'error': f'标签「{new_name}」已存在'}), 409

    # 更新 config
    idx = available.index(tagname)
    available[idx] = new_name
    _save_config(config)

    # 跨所有资源类型更新记录
    total_updated = 0
    for rt in RESOURCE_TYPES:
        try:
            excel = get_excel(rt)
            tag_col = excel._get_column_index('tags')
            for row in excel.get_all_rows():
                tags_str = (row[tag_col].value or '')
                current = [t.strip() for t in tags_str.split(',') if t.strip()]
                if tagname in current:
                    current[current.index(tagname)] = new_name
                    row[tag_col].value = ','.join(current)
                    total_updated += 1
            excel.save()
            invalidate_excel_cache(rt)
            invalidate_state(rt)
        except ValueError:
            continue

    return jsonify({
        'success': True, 'old': tagname, 'new': new_name,
        'updated_records': total_updated,
    })


@tags_bp.route('/predefined/<tagname>', methods=['DELETE'])
def delete_predefined_tag_records(tagname):
    """删除预定义标签，并从所有资源类型记录中清理。"""
    data = request.get_json() or {}
    clean_records = bool(data.get('clean_records', True))

    config = _load_config()
    available = config.get('tag_config', {}).get('available_tags', [])
    if tagname not in available:
        return jsonify({'error': f'标签「{tagname}」不存在'}), 404

    available.remove(tagname)
    _save_config(config)

    cleaned = 0
    if clean_records:
        for rt in RESOURCE_TYPES:
            try:
                excel = get_excel(rt)
                tag_col = excel._get_column_index('tags')
                for row in excel.get_all_rows():
                    tags_str = (row[tag_col].value or '')
                    current = [t.strip() for t in tags_str.split(',') if t.strip()]
                    if tagname in current:
                        current.remove(tagname)
                        row[tag_col].value = ','.join(current)
                        cleaned += 1
                excel.save()
                invalidate_excel_cache(rt)
                invalidate_state(rt)
            except ValueError:
                continue

    return jsonify({
        'success': True, 'removed': tagname, 'cleaned_records': cleaned,
    })


@tags_bp.route('/batch', methods=['POST'])
def batch_tag():
    """批量添加/移除标签。"""
    from web.validation import require_json
    data, err = require_json(request)
    if err:
        return err

    resource = data.get('resource', 'books')
    ids = data.get('ids', [])
    if not ids or not isinstance(ids, list) or len(ids) > 500:
        return error_response('请提供有效的 ids 列表（最多 500 条）', 400)
    add_tags = safe_str_list(data.get('add_tags', []), max_items=50, max_item_length=50)
    remove_tags = safe_str_list(data.get('remove_tags', []), max_items=50, max_item_length=50)

    if not ids:
        return jsonify({'error': '请提供 ids 列表'}), 400

    excel = get_excel(resource)
    updated = 0

    for rid in ids:
        row = excel.find_row_by_id(rid)
        if not row:
            continue
        current_tags = (row[excel._get_column_index('tags')].value or '')
        new_tags = merge_tags(current_tags, add_tags=add_tags, remove_tags=remove_tags)
        excel.update_record(rid, {'tags': new_tags})
        updated += 1

    invalidate_excel_cache(resource)
    invalidate_state(resource)

    return jsonify({'success': True, 'updated': updated})
