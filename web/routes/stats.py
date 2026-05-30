"""资源统计 API 蓝图。"""

from flask import Blueprint, jsonify, request

from web.shared import get_excel
from web.server_state import get_state
from web.validation import validate_resource, error_response

stats_bp = Blueprint('stats', __name__, url_prefix='/api/stats')


@stats_bp.route('', methods=['GET'])
def get_stats():
    """获取指定资源类型的基本统计。"""
    resource = request.args.get('resource', 'books')
    if not validate_resource(resource):
        return error_response(f'未知资源类型: {resource}', 400)
    excel = get_excel(resource)
    state = get_state(resource)
    state.ensure_fresh(excel)
    return jsonify(state.stats_cache)


@stats_bp.route('/overview', methods=['GET'])
def get_overview():
    """获取所有资源类型的概览统计。"""
    result = {}
    for rtype in ('books', 'images', 'movies'):
        try:
            excel = get_excel(rtype)
            records = excel.get_all_records()
            result[rtype] = {
                'total': len(records),
                'file_types': _count_file_types(records),
            }
        except Exception:
            result[rtype] = {'total': 0, 'file_types': {}}
    return jsonify(result)


def _count_file_types(records):
    """统计各文件类型的数量。"""
    counts = {}
    for r in records:
        fmt = r.get('format', '') or 'unknown'
        counts[fmt] = counts.get(fmt, 0) + 1
    return dict(sorted(counts.items(), key=lambda x: -x[1]))
