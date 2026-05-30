"""请求参数校验工具 — 为所有 API 端点提供统一的输入校验。

用法:
    from web.validation import (
        require_json, safe_int, safe_float,
        validate_pagination, validate_string,
        validate_required, safe_str_list,
    )

    data = require_json(request)          # 确保有 JSON body，否则 400
    page = safe_int(args.get('page'), 1, min_val=1, max_val=1000)
    tags = safe_str_list(args.getlist('tags'), max_items=50)
"""

import math

from flask import jsonify


# ── 响应辅助 ─────────────────────────────────────────────────────────────

def error_response(message: str, status: int = 400):
    """返回统一格式的错误响应。"""
    return jsonify({'error': message}), status


# ── JSON body 校验 ───────────────────────────────────────────────────────

def require_json(request, required_fields: list = None):
    """确保请求包含有效的 JSON body，可选检查必填字段。

    返回 (data, error_response)。
    - 成功时 error_response 为 None
    - 失败时直接返回 Flask 响应元组
    """
    data = request.get_json()
    if data is None:
        return None, error_response('请求体必须是有效的 JSON', 400)

    if required_fields:
        missing = [f for f in required_fields if f not in data]
        if missing:
            return None, error_response(f'缺少必填字段: {", ".join(missing)}', 400)

    return data, None


# ── 数值校验 ─────────────────────────────────────────────────────────────

def safe_int(value, default=0, min_val=None, max_val=None):
    """安全地将值转为 int，失败时返回 default。

    >>> safe_int('42', min_val=1, max_val=100) → 42
    >>> safe_int('abc', default=1) → 1
    >>> safe_int('999', max_val=100) → 100
    """
    if value is None:
        return default
    try:
        v = int(value)
    except (ValueError, TypeError):
        return default

    if min_val is not None and v < min_val:
        v = min_val
    if max_val is not None and v > max_val:
        v = max_val
    return v


def safe_float(value, default=0.0, min_val=None, max_val=None):
    """安全地将值转为 float，失败时返回 default。"""
    if value is None:
        return default
    try:
        v = float(value)
    except (ValueError, TypeError):
        return default

    if min_val is not None and v < min_val:
        v = min_val
    if max_val is not None and v > max_val:
        v = max_val
    return v


# ── 分页参数校验 ─────────────────────────────────────────────────────────

def validate_pagination(args, default_page=1, default_per_page=50):
    """统一校验分页参数 page 和 per_page。

    返回 (page, per_page, error)。
    - 成功时 error 为 None
    - 失败时 error 为 Flask 响应元组
    """
    page = safe_int(args.get('page'), default_page, min_val=1, max_val=10000)
    per_page = safe_int(args.get('per_page'), default_per_page, min_val=1, max_val=500)

    if per_page > 500:
        return page, 500, None

    return page, per_page, None


# ── 字符串校验 ───────────────────────────────────────────────────────────

def safe_string(value, default='', max_length=None):
    """安全地获取字符串值，可选限制长度。"""
    if value is None:
        return default
    s = str(value).strip()
    if max_length is not None and len(s) > max_length:
        s = s[:max_length]
    return s


def safe_str_list(values, max_items=None, max_item_length=None):
    """安全地获取字符串列表。"""
    if not values:
        return []
    result = []
    for v in values:
        s = str(v).strip()
        if s:
            if max_item_length is not None and len(s) > max_item_length:
                s = s[:max_item_length]
            result.append(s)
    if max_items is not None and len(result) > max_items:
        result = result[:max_items]
    return result


# ── 排序参数校验 ─────────────────────────────────────────────────────────

SORT_ORDERS = {'asc', 'desc'}

def validate_sort(sort_by, sort_order, allowed_fields: list, default_sort='added_at'):
    """校验排序参数，返回 (sort_by, sort_order)。"""
    if sort_by not in allowed_fields:
        sort_by = default_sort
    if sort_order not in SORT_ORDERS:
        sort_order = 'desc'
    return sort_by, sort_order


# ── 资源类型校验 ─────────────────────────────────────────────────────────

VALID_RESOURCES = {'books', 'images', 'movies'}

def validate_resource(resource_type: str) -> bool:
    """校验资源类型是否合法。"""
    return resource_type in VALID_RESOURCES
