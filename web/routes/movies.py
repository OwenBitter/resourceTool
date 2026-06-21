"""电影 CRUD API 蓝图。

增强版：演员管理、文件操作、高级筛选、快速评分、CSV 导出、路径验证。
"""

import csv
import io
import os
import random
import subprocess

from flask import Blueprint, jsonify, request, send_file

from web.shared import get_excel, invalidate_excel_cache, _resolve_path
from web.server_state import invalidate_state
from web.validation import safe_int, safe_float, safe_string, safe_str_list, validate_sort, error_response
from core.code_tagging import tag_movie_by_code

movies_bp = Blueprint('movies', __name__, url_prefix='/api/movies')

# movieTool 封面和视频目录
_COVERS_DIR = ''


def _get_covers_dir():
    global _COVERS_DIR
    if not _COVERS_DIR:
        from web.shared import _load_config
        from pathlib import Path
        config = _load_config()
        raw = config.get('path_config', {}).get('movie_covers_dir', '')
        if raw:
            # 相对路径基于项目根目录解析
            if not os.path.isabs(raw):
                project_root = Path(__file__).resolve().parent.parent.parent
                raw = str(project_root / raw)
            _COVERS_DIR = raw if os.path.isdir(raw) else ''
    return _COVERS_DIR if _COVERS_DIR and os.path.isdir(_COVERS_DIR) else None


def _format(record: dict) -> dict:
    """格式化影片记录为 API 响应格式。"""
    movie_id = record.get('movie_id', '')
    file_name = record.get('file_name', '')
    code = os.path.splitext(file_name)[0] if file_name else ''
    covers_dir = _get_covers_dir()

    cover_url = ''
    if covers_dir and code:
        for ext in ('.jpg', '.png', '.webp'):
            cover_path = os.path.join(covers_dir, f'{code}{ext}')
            if os.path.exists(cover_path):
                cover_url = f'/api/movies/{movie_id}/cover'
                break

    return {
        'movie_id': movie_id,
        'file_name': file_name,
        'movie_name': record.get('movie_name', ''),
        'actor': record.get('actor', ''),
        'release_year': record.get('release_year', ''),
        'rating': int(record.get('rating', '0') or '0'),
        'file_size': record.get('file_size', ''),
        'file_path': record.get('file_path', ''),
        'status': record.get('status', ''),
        'tags': record.get('tags', ''),
        'downloaded_at': record.get('downloaded_at', ''),
        'cover_url': cover_url,
    }


def _parse_size(size_str: str) -> float:
    """解析文件大小字符串为可排序数值。"""
    try:
        parts = str(size_str).split()
        if len(parts) == 2:
            val = float(parts[0])
            unit = parts[1].upper()
            multipliers = {'TB': 1e12, 'GB': 1e9, 'MB': 1e6, 'KB': 1e3, 'B': 1}
            return val * multipliers.get(unit, 0)
        return float(parts[0]) if parts else 0
    except (ValueError, IndexError):
        return 0


# ── 影片列表（增强筛选） ───────────────────────────────────────────────

@movies_bp.route('', methods=['GET'])
def list_movies():
    """获取影片列表。支持分页、筛选、排序。"""
    excel = get_excel('movies')
    records = excel.get_all_records()

    # 筛选参数（安全校验）
    search = safe_string(request.args.get('search', ''), max_length=200)
    tags_filter = safe_str_list(request.args.getlist('tags'), max_items=50, max_item_length=50)
    actor = safe_string(request.args.get('actor', ''), max_length=200)
    rating_min = safe_int(request.args.get('rating_min'), 0, min_val=0, max_val=10)
    rating_max = safe_int(request.args.get('rating_max'), 0, min_val=0, max_val=10)
    status = safe_string(request.args.get('status', ''), max_length=50)
    size_min = safe_float(request.args.get('size_min'), 0, min_val=0)
    size_max = safe_float(request.args.get('size_max'), 0, min_val=0)
    date_from = safe_string(request.args.get('date_from', ''), max_length=20)
    date_to = safe_string(request.args.get('date_to', ''), max_length=20)
    ALLOWED_SORT = ['rating', 'movie_name', 'release_year', 'file_size', 'downloaded_at']
    sort_by = request.args.get('sort_by', 'downloaded_at')
    sort_order = request.args.get('sort_order', 'desc')
    sort_by, sort_order = validate_sort(sort_by, sort_order, ALLOWED_SORT, default_sort='downloaded_at')

    filtered = records

    # 文本搜索
    if search:
        sl = search.lower()
        filtered = [r for r in filtered if
                     sl in r.get('movie_name', '').lower() or
                     sl in r.get('file_name', '').lower() or
                     sl in r.get('actor', '').lower()]

    # 精确筛选
    if actor:
        filtered = [r for r in filtered if actor.lower() in r.get('actor', '').lower()]
    if status:
        filtered = [r for r in filtered if r.get('status', '') == status]
    if tags_filter:
        filtered = [r for r in filtered if
                     all(t in (r.get('tags', '') or '') for t in tags_filter)]

    # 数值筛选
    if rating_min > 0:
        filtered = [r for r in filtered if (int(r.get('rating', '0') or '0')) >= rating_min]
    if rating_max > 0:
        filtered = [r for r in filtered if (int(r.get('rating', '0') or '0')) <= rating_max]

    # 文件大小筛选（GB）
    if size_min > 0 or size_max > 0:
        def _gb(s):
            bytes_val = _parse_size(s)
            return bytes_val / 1e9 if bytes_val > 0 else 0
        if size_min > 0:
            filtered = [r for r in filtered if _gb(r.get('file_size', '0')) >= size_min]
        if size_max > 0:
            filtered = [r for r in filtered if _gb(r.get('file_size', '0')) <= size_max]

    # 日期筛选
    if date_from:
        filtered = [r for r in filtered if (r.get('downloaded_at', '') or '') >= date_from]
    if date_to:
        filtered = [r for r in filtered if (r.get('downloaded_at', '') or '')[:10] <= date_to]

    # 排序
    reverse = sort_order == 'desc'
    if sort_by == 'rating':
        filtered.sort(key=lambda r: int(r.get('rating', '0') or '0'), reverse=reverse)
    elif sort_by == 'movie_name':
        filtered.sort(key=lambda r: r.get('movie_name', ''), reverse=reverse)
    elif sort_by == 'release_year':
        filtered.sort(key=lambda r: r.get('release_year', ''), reverse=reverse)
    elif sort_by == 'file_size':
        filtered.sort(key=lambda r: _parse_size(r.get('file_size', '0')), reverse=reverse)
    else:
        filtered.sort(key=lambda r: r.get('downloaded_at', ''), reverse=reverse)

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


# ── CSV 导出 ────────────────────────────────────────────────────────────

@movies_bp.route('/export', methods=['GET'])
def export_movies_csv():
    """导出筛选后的影片列表为 CSV。"""
    excel = get_excel('movies')
    records = excel.get_all_records()

    # 复用相同的筛选逻辑（简化版，不分页）
    search = safe_string(request.args.get('search', ''), max_length=200)
    actor = safe_string(request.args.get('actor', ''), max_length=200)
    status = safe_string(request.args.get('status', ''), max_length=50)
    rating_min = safe_int(request.args.get('rating_min'), 0, min_val=0, max_val=10)

    filtered = records
    if search:
        sl = search.lower()
        filtered = [r for r in filtered if
                     sl in r.get('movie_name', '').lower() or
                     sl in r.get('file_name', '').lower()]
    if actor:
        filtered = [r for r in filtered if actor.lower() in r.get('actor', '').lower()]
    if status:
        filtered = [r for r in filtered if r.get('status', '') == status]
    if rating_min > 0:
        filtered = [r for r in filtered if (int(r.get('rating', '0') or '0')) >= rating_min]

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['番号', '文件名', '演员', '发行年份', '评分', '文件大小', '状态', '标签', '下载时间'])
    for r in filtered:
        writer.writerow([
            r.get('movie_name', ''),
            r.get('file_name', ''),
            r.get('actor', ''),
            r.get('release_year', ''),
            r.get('rating', '0'),
            r.get('file_size', ''),
            r.get('status', ''),
            r.get('tags', ''),
            r.get('downloaded_at', ''),
        ])

    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8-sig')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'movies_export_{search or "all"}.csv',
    )


# ── 演员管理 ──────────────────────────────────────────────────────────

@movies_bp.route('/actors', methods=['GET'])
def list_actors():
    """获取所有演员及其影片数量。"""
    excel = get_excel('movies')
    records = excel.get_all_records()
    actors: dict[str, int] = {}
    for r in records:
        a = (r.get('actor', '') or '').strip()
        if not a:
            a = '未分类'
        actors[a] = actors.get(a, 0) + 1
    result = [{'name': n, 'count': c} for n, c in actors.items()]
    result.sort(key=lambda x: (-x['count'], x['name']))
    return jsonify(result)


@movies_bp.route('/actress/<path:name>', methods=['GET'])
def actress_detail(name: str):
    """获取演员详细信息（影片列表、评分分布、热门标签等）。"""
    excel = get_excel('movies')
    records = excel.get_all_records()
    records = [r for r in records if (r.get('actor', '') or '').strip() == name]

    if not records:
        return jsonify({'error': '未找到该演员'}), 404

    movies = [_format(r) for r in records]
    tag_counts: dict[str, int] = {}
    rating_dist: dict[int, int] = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
    rated = 0
    total_size = 0

    for r in records:
        tags_str = r.get('tags', '')
        if tags_str:
            for t in tags_str.split(','):
                t = t.strip()
                if t:
                    tag_counts[t] = tag_counts.get(t, 0) + 1
        rating = r.get('rating', '0')
        if rating and rating != '0':
            r_int = int(rating)
            if 1 <= r_int <= 5:
                rating_dist[r_int] += 1
                rated += 1
        total_size += _parse_size(r.get('file_size', '0'))

    top_tags = dict(sorted(tag_counts.items(), key=lambda x: -x[1])[:15])
    avg_rating = round(
        sum(k * v for k, v in rating_dist.items()) / max(rated, 1), 1
    )

    return jsonify({
        'name': name,
        'total': len(records),
        'rated': rated,
        'avg_rating': avg_rating,
        'total_size': _format_size(total_size),
        'rating_distribution': rating_dist,
        'top_tags': top_tags,
        'movies': sorted(movies, key=lambda x: x['downloaded_at'], reverse=True),
    })


def _format_size(bytes_val: float) -> str:
    """格式化字节数为可读字符串。"""
    if bytes_val >= 1e12:
        return f'{bytes_val / 1e12:.2f} TB'
    elif bytes_val >= 1e9:
        return f'{bytes_val / 1e9:.2f} GB'
    elif bytes_val >= 1e6:
        return f'{bytes_val / 1e6:.2f} MB'
    return f'{bytes_val:.0f} B'


# ── 文件操作 ──────────────────────────────────────────────────────────

@movies_bp.route('/<movie_id>/play', methods=['POST'])
def play_movie(movie_id: str):
    """在系统默认播放器中打开影片文件。"""
    excel = get_excel('movies')
    row = excel.find_row_by_id(movie_id)
    if not row:
        return jsonify({'error': '未找到该影片'}), 404

    record = excel._row_to_record([cell.value for cell in row])
    file_path = _resolve_path(record.get('file_path', ''))
    if not file_path or not os.path.exists(file_path):
        return jsonify({'error': '文件不存在'}), 404

    try:
        if os.name == 'nt':
            os.startfile(file_path)
        else:
            subprocess.Popen(['xdg-open', file_path])
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@movies_bp.route('/<movie_id>/open-folder', methods=['POST'])
def open_movie_folder(movie_id: str):
    """在文件管理器中定位并选中影片文件。"""
    excel = get_excel('movies')
    row = excel.find_row_by_id(movie_id)
    if not row:
        return jsonify({'error': '未找到该影片'}), 404

    record = excel._row_to_record([cell.value for cell in row])
    file_path = _resolve_path(record.get('file_path', ''))
    if not file_path or not os.path.exists(file_path):
        return jsonify({'error': '文件不存在'}), 404

    try:
        if os.name == 'nt':
            subprocess.Popen(['explorer', '/select,', os.path.normpath(file_path)])
        else:
            subprocess.Popen(['xdg-open', os.path.dirname(file_path)])
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@movies_bp.route('/validate-paths', methods=['POST'])
def validate_paths():
    """验证所有影片文件路径，报告丢失的文件。"""
    excel = get_excel('movies')
    records = excel.get_all_records()
    missing = []
    valid = 0
    for r in records:
        fp = _resolve_path(r.get('file_path', ''))
        if fp and os.path.exists(fp):
            valid += 1
        else:
            missing.append({
                'movie_id': r.get('movie_id', ''),
                'file_name': r.get('file_name', ''),
                'file_path': fp,
                'movie_name': r.get('movie_name', ''),
            })
    return jsonify({
        'total': len(records),
        'valid': valid,
        'missing_count': len(missing),
        'missing': missing,
    })


@movies_bp.route('/repair-path', methods=['POST'])
def repair_path():
    """通过番号搜索下载目录来修复丢失的文件路径。"""
    data = request.get_json() or {}
    movie_id = data.get('movie_id', '')
    if not movie_id:
        return jsonify({'error': '请提供 movie_id'}), 400

    excel = get_excel('movies')
    row = excel.find_row_by_id(movie_id)
    if not row:
        return jsonify({'error': '未找到该影片'}), 404

    record = excel._row_to_record([cell.value for cell in row])
    file_name = record.get('file_name', '')
    code = os.path.splitext(file_name)[0]

    if not code:
        return jsonify({'error': '无法从文件名提取番号'}), 400

    # 搜索 movie_dirs 配置中的目录
    from web.shared import _load_config
    config = _load_config()
    search_dirs = config.get('path_config', {}).get('movie_dirs', [])

    found_path = None
    for d in search_dirs:
        d_resolved = _resolve_path(d)
        if not os.path.isdir(d_resolved):
            continue
        for root, _, files in os.walk(d_resolved):
            for f in files:
                f_code = os.path.splitext(f)[0]
                if f_code.upper() == code.upper():
                    found_path = os.path.join(root, f)
                    break
            if found_path:
                break
        if found_path:
            break

    if found_path:
        excel.update_record(movie_id, {'file_path': found_path})
        invalidate_excel_cache('movies')
        invalidate_state('movies')
        return jsonify({'success': True, 'file_path': found_path})

    return jsonify({'error': '未找到匹配文件', 'searched_dirs': search_dirs}), 404


# ── 快速评分 ──────────────────────────────────────────────────────────

@movies_bp.route('/quick-rate', methods=['GET'])
def quick_rate():
    """获取一部随机未评分影片用于快速评分。"""
    excel = get_excel('movies')
    records = excel.get_all_records()
    unrated = [r for r in records if not (int(r.get('rating', '0') or '0') > 0)]
    if not unrated:
        return jsonify({'error': '所有影片都已评分'}), 404

    movie = _format(random.choice(unrated))
    return jsonify(movie)


# ── 单条记录 CRUD ────────────────────────────────────────────────────

@movies_bp.route('/<movie_id>', methods=['GET'])
def get_movie(movie_id: str):
    """获取单部影片详情。"""
    excel = get_excel('movies')
    row = excel.find_row_by_id(movie_id)
    if not row:
        return jsonify({'error': '未找到该影片'}), 404

    record = excel._row_to_record([cell.value for cell in row])
    return jsonify(_format(record))


@movies_bp.route('/<movie_id>', methods=['PATCH'])
def update_movie(movie_id: str):
    """更新影片信息（支持评分、标签、状态、番号、演员等）。"""
    data = request.get_json()
    if not data:
        return jsonify({'error': '请求体为空'}), 400

    excel = get_excel('movies')
    success = excel.update_record(movie_id, data)
    if not success:
        return jsonify({'error': '未找到该影片'}), 404

    invalidate_excel_cache('movies')
    invalidate_state('movies')
    return jsonify({'success': True})


# ── 封面服务 ──────────────────────────────────────────────────────────

@movies_bp.route('/<movie_id>/cover', methods=['GET'])
def serve_cover(movie_id: str):
    """提供影片封面图片。"""
    excel = get_excel('movies')
    row = excel.find_row_by_id(movie_id)
    if not row:
        return jsonify({'error': '未找到该影片'}), 404

    record = excel._row_to_record([cell.value for cell in row])
    file_name = record.get('file_name', '')
    code = os.path.splitext(file_name)[0]
    covers_dir = _get_covers_dir()

    if not covers_dir or not code:
        return jsonify({'error': '封面不存在'}), 404

    for ext in ('.jpg', '.png', '.webp'):
        cover_path = os.path.join(covers_dir, f'{code}{ext}')
        if os.path.exists(cover_path):
            return send_file(cover_path)

    return jsonify({'error': '封面不存在'}), 404


# ── 番号标签 ──────────────────────────────────────────────────────────

@movies_bp.route('/tag-by-code', methods=['POST'])
def api_tag_by_code():
    """根据番号前缀为所有影片自动打标签（异步）。"""
    data = request.get_json() or {}
    ids = data.get('ids', None)  # None = 全部

    excel = get_excel('movies')
    records = excel.get_all_records()

    if ids:
        id_set = set(ids)
        records = [r for r in records if r.get('movie_id', '') in id_set]

    tag_col = excel._get_column_index('tags')
    id_col = excel._get_column_index(excel.id_field)
    matched = 0
    tag_counts: dict[str, int] = {}

    for r in records:
        movie_id = r.get('movie_id', '')
        movie_name = (r.get('movie_name', '') or
                      os.path.splitext(r.get('file_name', ''))[0])
        existing_tags = r.get('tags', '') or ''

        new_tags = tag_movie_by_code(movie_name, existing_tags)
        if not new_tags:
            continue

        matched += 1
        for t in new_tags:
            tag_counts[t] = tag_counts.get(t, 0) + 1

        row = excel.find_row_by_id(movie_id)
        if row:
            merged = ','.join(
                sorted(set(
                    t.strip() for t in existing_tags.split(',') if t.strip()
                ) | set(new_tags))
            )
            row[tag_col].value = merged

    excel.save()
    invalidate_excel_cache('movies')
    invalidate_state('movies')

    return jsonify({
        'matched': matched,
        'total': len(records),
        'tags_added': dict(sorted(tag_counts.items(), key=lambda x: -x[1])),
    })


# ── 统计 ──────────────────────────────────────────────────────────────

@movies_bp.route('/stats', methods=['GET'])
def movie_stats():
    """获取影片统计信息。"""
    excel = get_excel('movies')
    records = excel.get_all_records()

    total = len(records)
    rated = sum(1 for r in records if int(r.get('rating', '0') or '0') > 0)
    status_count = {}
    tag_count = {}
    year_count = {}

    for r in records:
        s = r.get('status', 'unknown')
        status_count[s] = status_count.get(s, 0) + 1

        year = r.get('release_year', '')
        if year:
            year_count[year] = year_count.get(year, 0) + 1

        tags_str = r.get('tags', '')
        if tags_str:
            for t in tags_str.split(','):
                t = t.strip()
                if t:
                    tag_count[t] = tag_count.get(t, 0) + 1

    return jsonify({
        'total': total,
        'rated': rated,
        'unrated': total - rated,
        'status': dict(sorted(status_count.items(), key=lambda x: -x[1])),
        'top_tags': dict(sorted(tag_count.items(), key=lambda x: -x[1])[:20]),
        'year_distribution': dict(sorted(year_count.items())),
    })


# ── 批量文件操作 ──────────────────────────────────────────────────────

@movies_bp.route('/batch/delete', methods=['POST'])
def batch_delete_movies():
    """批量删除影片记录。"""
    data = request.get_json() or {}
    ids = data.get('ids', [])
    if not ids or not isinstance(ids, list) or len(ids) > 500:
        return jsonify({'error': '请提供有效的 ids 列表（最多 500 条）'}), 400

    excel = get_excel('movies')
    deleted = 0
    for rid in ids:
        if excel.delete_record(rid):
            deleted += 1

    if deleted > 0:
        invalidate_excel_cache('movies')
        invalidate_state('movies')

    return jsonify({'success': True, 'deleted': deleted})
