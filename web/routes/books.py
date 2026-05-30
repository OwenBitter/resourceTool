"""图书 CRUD API 蓝图。"""

import os

from flask import Blueprint, jsonify, request

from web.shared import get_excel, invalidate_excel_cache, filter_records
from web.server_state import invalidate_state
from web.validation import safe_int, safe_string, safe_str_list, validate_sort, error_response
from books.filename_parser import parse_filepath
from books.cross_folder_searcher import find_books, find_duplicates, collect_to_directory

books_bp = Blueprint('books', __name__, url_prefix='/api/books')


def _format(record):
    return {
        'book_id': record.get('book_id', ''),
        'title': record.get('title', ''),
        'author': record.get('author', ''),
        'isbn': record.get('isbn', ''),
        'publisher': record.get('publisher', ''),
        'category': record.get('category', ''),
        'volume': record.get('volume', ''),
        'file_name': record.get('file_name', ''),
        'file_path': record.get('file_path', ''),
        'file_size': record.get('file_size', ''),
        'format': record.get('format', ''),
        'tags': record.get('tags', ''),
        'status': record.get('status', ''),
        'added_at': record.get('added_at', ''),
    }


@books_bp.route('', methods=['GET'])
def list_books():
    """获取图书列表。支持分页和筛选。"""
    excel = get_excel('books')
    records = excel.get_all_records()

    # 筛选参数
    search = safe_string(request.args.get('search', ''), max_length=200)
    tags_filter = safe_str_list(request.args.getlist('tags'), max_items=50, max_item_length=50)
    status = safe_string(request.args.get('status', ''), max_length=50)

    # 排序
    ALLOWED_SORT = ['title', 'author', 'added_at']
    sort_by = request.args.get('sort_by', 'added_at')
    sort_order = request.args.get('sort_order', 'desc')
    sort_by, sort_order = validate_sort(sort_by, sort_order, ALLOWED_SORT, default_sort='added_at')

    filtered = filter_records(records, search=search, tags_filter=tags_filter, status=status)

    # 排序
    reverse = sort_order == 'desc'
    if sort_by == 'title':
        filtered.sort(key=lambda r: r.get('title', ''), reverse=reverse)
    elif sort_by == 'author':
        filtered.sort(key=lambda r: r.get('author', ''), reverse=reverse)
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


@books_bp.route('/<book_id>', methods=['GET'])
def get_book(book_id):
    """获取单本图书详情。"""
    excel = get_excel('books')
    row = excel.find_row_by_id(book_id)
    if not row:
        return jsonify({'error': '未找到该图书'}), 404

    record = excel._row_to_record([cell.value for cell in row])
    return jsonify(_format(record))


@books_bp.route('/<book_id>', methods=['PATCH'])
def update_book(book_id):
    """更新图书信息。"""
    data = request.get_json()
    if not data:
        return jsonify({'error': '请求体为空'}), 400

    excel = get_excel('books')
    success = excel.update_record(book_id, data)
    if not success:
        return jsonify({'error': '未找到该图书'}), 404

    invalidate_excel_cache('books')
    invalidate_state('books')
    return jsonify({'success': True})


@books_bp.route('/<book_id>', methods=['DELETE'])
def delete_book(book_id):
    """删除图书记录。"""
    excel = get_excel('books')
    success = excel.delete_record(book_id)
    if not success:
        return jsonify({'error': '未找到该图书'}), 404

    invalidate_excel_cache('books')
    invalidate_state('books')
    return jsonify({'success': True})


@books_bp.route('/import', methods=['POST'])
def import_books():
    """从文件路径列表导入图书（扫描已有文件）。"""
    data = request.get_json()
    if not data or 'file_paths' not in data:
        return jsonify({'error': '请提供 file_paths 列表'}), 400

    file_paths = data['file_paths']
    if isinstance(file_paths, str):
        file_paths = [file_paths]

    excel = get_excel('books')
    results = []

    for fp in file_paths:
        fp = os.path.abspath(fp)
        if not os.path.exists(fp):
            results.append({'file_path': fp, 'status': 'not_found'})
            continue

        file_name = os.path.basename(fp)
        file_size = os.path.getsize(fp)
        file_ext = os.path.splitext(file_name)[1].lstrip('.')

        # 文件名智能解析
        parsed = parse_filepath(fp)

        record = {
            'file_name': file_name,
            'file_path': fp,
            'file_size': str(file_size),
            'format': file_ext,
            'title': parsed.get('title', ''),
            'author': parsed.get('author', ''),
            'isbn': parsed.get('isbn', ''),
            'volume': parsed.get('volume', ''),
            'status': 'new',
        }

        status = excel.add_or_update_record(record, save=False)
        results.append({
            'file_path': fp,
            'file_name': file_name,
            'title': record['title'],
            'author': record['author'],
            'status': status,
        })

    excel.save()
    invalidate_excel_cache('books')
    invalidate_state('books')

    return jsonify({'results': results, 'total': len(results)})


@books_bp.route('/scan', methods=['POST'])
def scan_directories():
    """扫描配置的目录查找图书文件。"""
    data = request.get_json() or {}
    search_dirs = data.get('search_dirs', [])
    if not search_dirs:
        return jsonify({'error': '请提供 search_dirs 目录列表'}), 400

    books_found = find_books(search_dirs)
    duplicates = find_duplicates(books_found)

    return jsonify({
        'found': len(books_found),
        'books': books_found,
        'duplicates_count': len(duplicates),
        'duplicates': duplicates,
    })


@books_bp.route('/parse', methods=['POST'])
def parse_filename():
    """解析文件名的智能分析（不保存，仅预览结果）。"""
    data = request.get_json()
    if not data or 'filename' not in data:
        return jsonify({'error': '请提供 filename'}), 400

    result = parse_filepath(data['filename'])
    return jsonify(result)


@books_bp.route('/duplicates', methods=['GET'])
def get_duplicates():
    """获取图书中的重复文件。"""
    excel = get_excel('books')
    records = excel.get_all_records()

    # 按 (file_name, file_size) 分组
    groups = {}
    for r in records:
        key = (r.get('file_name', ''), r.get('file_size', ''))
        groups.setdefault(key, []).append(r)

    duplicates = [g for g in groups.values() if len(g) > 1]
    return jsonify({
        'duplicates_count': len(duplicates),
        'groups': duplicates,
    })
