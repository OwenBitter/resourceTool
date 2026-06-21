"""图书 CRUD API 蓝图。"""

import os

from flask import Blueprint, jsonify, request

from web.shared import get_excel, invalidate_excel_cache, filter_records, _resolve_path
from web.server_state import invalidate_state
from web.validation import safe_int, safe_string, safe_str_list, validate_sort, error_response
from books.filename_parser import parse_filepath, clean_title
from books.cross_folder_searcher import find_books, find_duplicates, collect_to_directory
import shutil

books_bp = Blueprint('books', __name__, url_prefix='/api/books')


def _format(record):
    title = record.get('title', '')
    file_name = record.get('file_name', '')
    # 标题为空时自动用文件名解析回退，避免前端显示原始文件名
    if not title:
        title = clean_title(file_name)
    return {
        'book_id': record.get('book_id', ''),
        'title': title,
        'author': record.get('author', ''),
        'isbn': record.get('isbn', ''),
        'publisher': record.get('publisher', ''),
        'category': record.get('category', ''),
        'volume': record.get('volume', ''),
        'file_name': file_name,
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
    category = safe_string(request.args.get('category', ''), max_length=100)

    # 排序
    ALLOWED_SORT = ['title', 'author', 'added_at', 'category']
    sort_by = request.args.get('sort_by', 'added_at')
    sort_order = request.args.get('sort_order', 'desc')
    sort_by, sort_order = validate_sort(sort_by, sort_order, ALLOWED_SORT, default_sort='added_at')

    filtered = filter_records(records, search=search, tags_filter=tags_filter, status=status)

    # 分类筛选
    if category:
        filtered = [r for r in filtered if r.get('category', '') == category]

    # 排序
    reverse = sort_order == 'desc'
    if sort_by == 'title':
        filtered.sort(key=lambda r: r.get('title', ''), reverse=reverse)
    elif sort_by == 'author':
        filtered.sort(key=lambda r: r.get('author', ''), reverse=reverse)
    elif sort_by == 'added_at':
        filtered.sort(key=lambda r: r.get('added_at', ''), reverse=reverse)
    elif sort_by == 'category':
        filtered.sort(key=lambda r: r.get('category', ''), reverse=reverse)

    # 分页
    page = safe_int(request.args.get('page'), 1, min_val=1)
    per_page = safe_int(request.args.get('per_page'), 50, min_val=1, max_val=5000)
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


@books_bp.route('/validate-paths', methods=['POST'])
def validate_book_paths():
    """验证所有图书记录的 file_path 是否存在。"""
    excel = get_excel('books')
    records = excel.get_all_records()
    missing = []
    valid = 0
    for r in records:
        fp = _resolve_path(r.get('file_path', ''))
        if fp and os.path.exists(fp):
            valid += 1
        else:
            missing.append({
                'book_id': r.get('book_id', ''),
                'title': r.get('title', ''),
                'file_name': r.get('file_name', ''),
                'file_path': fp,
            })
    return jsonify({
        'total': len(records),
        'valid': valid,
        'missing_count': len(missing),
        'missing': missing,
    })


@books_bp.route('/repair-path', methods=['POST'])
def repair_book_path():
    """通过搜索 book_dirs 目录修复丢失的图书路径。"""
    data = request.get_json() or {}
    book_id = data.get('book_id', '')
    if not book_id:
        return jsonify({'error': '请提供 book_id'}), 400

    excel = get_excel('books')
    row = excel.find_row_by_id(book_id)
    if not row:
        return jsonify({'error': '未找到该图书'}), 404

    record = excel._row_to_record([cell.value for cell in row])
    file_name = record.get('file_name', '')

    if not file_name:
        return jsonify({'error': '无法从记录中提取文件名'}), 400

    # 搜索 book_dirs 配置中的目录
    from web.shared import _load_config
    config = _load_config()
    search_dirs = config.get('path_config', {}).get('book_dirs', [])

    found_path = None
    for d in search_dirs:
        d_resolved = _resolve_path(d)
        if not os.path.isdir(d_resolved):
            continue
        for root, _, files in os.walk(d_resolved):
            for f in files:
                if f.lower() == file_name.lower():
                    found_path = os.path.join(root, f)
                    break
            if found_path:
                break
        if found_path:
            break

    if found_path:
        excel.update_record(book_id, {'file_path': found_path})
        invalidate_excel_cache('books')
        invalidate_state('books')
        return jsonify({'success': True, 'file_path': found_path})

    return jsonify({'error': '未找到匹配文件', 'searched_dirs': search_dirs}), 404


@books_bp.route('/scan-and-import', methods=['POST'])
def scan_and_import_books():
    """从 config.book_dirs 扫描并批量导入图书。"""
    from web.shared import _load_config
    config = _load_config()
    book_dirs = config.get('path_config', {}).get('book_dirs', [])

    excel = get_excel('books')
    existing_paths = set(r.get('file_path', '') for r in excel.get_all_records())

    imported = 0
    updated = 0
    errors = []
    by_category = {}

    for book_dir in book_dirs:
        book_dir = _resolve_path(book_dir)
        if not os.path.isdir(book_dir):
            continue

        dir_name = os.path.basename(book_dir)
        is_baidu = 'BaiduNetdiskDownload' in book_dir

        if is_baidu:
            # BaiduNetdiskDownload 只扫第一层
            items = [os.path.join(book_dir, item) for item in os.listdir(book_dir)]
            items = [i for i in items if os.path.isfile(i)]
        else:
            items = []
            for root, _, files in os.walk(book_dir):
                for f in files:
                    items.append(os.path.join(root, f))

        for fp in items:
            fp = os.path.abspath(fp)
            ext = os.path.splitext(fp)[1].lower()
            if ext not in {'.txt', '.epub', '.pdf', '.mobi', '.azw3', '.doc', '.docx', '.rtf', '.chm', '.djvu'}:
                continue

            try:
                file_name = os.path.basename(fp)
                file_size = os.path.getsize(fp)
                file_ext = ext.lstrip('.')

                parsed = parse_filepath(fp)
                title = parsed.get('title', '') or clean_title(file_name)
                author = parsed.get('author', '')
                isbn_val = parsed.get('isbn', '')

                # 合并标签：目录分类 + 解析标签 + 站点来源
                tags_list = list(parsed.get('tags', []))
                if is_baidu:
                    tags_list.append('新增')
                # 从文件名提取站点标识
                site_match = __import__('re').search(r'[\[【]([^\]】]+?)(?:\.(?:org|com|net|cn|cc))?[\]】]', file_name)
                if site_match and site_match.group(1) not in tags_list:
                    tags_list.append(site_match.group(1))

                record = {
                    'file_name': file_name,
                    'file_path': fp,
                    'file_size': str(file_size),
                    'format': file_ext,
                    'title': title,
                    'author': author,
                    'isbn': isbn_val,
                    'tags': ','.join(tags_list),
                    'status': '新增' if is_baidu else 'new',
                }

                if fp in existing_paths:
                    status = excel.add_or_update_record(record, save=False)
                    if status == 'updated':
                        updated += 1
                else:
                    excel.add_or_update_record(record, save=False)
                    imported += 1
                    existing_paths.add(fp)

                # 统计分类
                category = parsed.get('category', '未分类')
                if category:
                    by_category[category] = by_category.get(category, 0) + 1
            except Exception as e:
                errors.append({'file_path': fp, 'error': str(e)})

    excel.save()
    invalidate_excel_cache('books')
    invalidate_state('books')

    return jsonify({
        'total_found': imported + updated,
        'imported': imported,
        'updated': updated,
        'errors': errors,
        'by_category': by_category,
    })


@books_bp.route('/organize-new', methods=['POST'])
def organize_new_books():
    """整理新增图书的书名 — 只处理 Excel 中标记「新增」的记录。

    流程：查询所有 tags 含「新增」的图书记录 → 逐个清理书名 → 重命名文件。
    """
    data = request.get_json() or {}
    dry_run = data.get('dry_run', True)

    excel = get_excel('books')
    all_records = excel.get_all_records()
    results = []

    # 只处理 tags 中包含「新增」的图书记录
    new_records = [
        r for r in all_records
        if '新增' in [t.strip() for t in r.get('tags', '').split(',') if t.strip()]
    ]

    for rec in new_records:
        fp = rec.get('file_path', '')
        if not fp:
            continue
        resolved_fp = _resolve_path(fp)
        if not os.path.exists(resolved_fp):
            results.append({
                'book_id': rec.get('book_id', ''),
                'original_path': resolved_fp,
                'error': '文件不存在',
                'status': 'missing',
            })
            continue

        f = os.path.basename(resolved_fp)
        ext = os.path.splitext(f)[1].lower()
        if ext not in {'.txt', '.epub', '.pdf', '.mobi', '.azw3', '.doc', '.docx', '.rtf', '.chm', '.djvu'}:
            continue

        clean = clean_title(f)
        if not clean or clean == os.path.splitext(f)[0]:
            # 无需清理，但标记为已处理（去掉「新增」标签）
            if not dry_run:
                current_tags = [t.strip() for t in rec.get('tags', '').split(',') if t.strip()]
                if '新增' in current_tags:
                    current_tags.remove('新增')
                    excel.update_record(rec.get('book_id'), {
                        'title': clean or os.path.splitext(f)[0],
                        'tags': ','.join(current_tags),
                    })
            results.append({
                'book_id': rec.get('book_id', ''),
                'original_path': resolved_fp,
                'original_name': f,
                'clean_title': clean,
                'status': 'no_change',
            })
            continue

        new_name = clean + ext
        new_path = os.path.join(os.path.dirname(resolved_fp), new_name)

        result = {
            'book_id': rec.get('book_id', ''),
            'original_path': resolved_fp,
            'original_name': f,
            'clean_title': clean,
            'proposed_name': new_name,
            'proposed_path': new_path,
        }

        if not dry_run:
            try:
                if resolved_fp != new_path and not os.path.exists(new_path):
                    shutil.move(resolved_fp, new_path)
                    # 去掉「新增」标签，更新文件信息
                    current_tags = [t.strip() for t in rec.get('tags', '').split(',') if t.strip()]
                    if '新增' in current_tags:
                        current_tags.remove('新增')
                    excel.update_record(rec.get('book_id'), {
                        'file_name': new_name,
                        'file_path': new_path,
                        'title': clean,
                        'tags': ','.join(current_tags),
                    })
                    result['status'] = 'moved'
                else:
                    result['status'] = 'skipped'
            except (shutil.Error, OSError) as e:
                result['status'] = f'error: {e}'
        else:
            result['status'] = 'preview'

        results.append(result)

    if not dry_run:
        invalidate_excel_cache('books')
        invalidate_state('books')

    return jsonify({
        'total': len(results),
        'dry_run': dry_run,
        'results': results,
    })


@books_bp.route('/rename-new', methods=['POST'])
def rename_new_books():
    """在 BaiduNetdiskDownload 目录内批量重命名文件（不移动、不入库）。"""
    data = request.get_json() or {}
    renames = data.get('renames', {})  # {"原文件名.txt": "新文件名.txt"}
    if not renames:
        return jsonify({'error': '请提供 renames 映射'}), 400

    from web.shared import _load_config
    config = _load_config()
    book_dirs = config.get('path_config', {}).get('book_dirs', [])
    baidu_dir = None
    for d in book_dirs:
        d_resolved = _resolve_path(d)
        if 'BaiduNetdiskDownload' in d:
            baidu_dir = d_resolved
            break
    if not baidu_dir or not os.path.isdir(baidu_dir):
        return jsonify({'error': '未找到 BaiduNetdiskDownload 目录'}), 400

    # 同步更新 DB 中 pending（status=新增）记录的 file_name/file_path
    excel = get_excel('books')
    all_records = excel.get_all_records()
    pending_by_name = {}
    for r in all_records:
        if r.get('status') == '新增':
            pending_by_name[r.get('file_name', '')] = r

    results = []
    for old_name, new_name in renames.items():
        old_path = os.path.join(baidu_dir, old_name)
        ext = os.path.splitext(old_name)[1]
        if not new_name.endswith(ext):
            new_name += ext
        new_path = os.path.join(baidu_dir, new_name)
        if not os.path.exists(old_path):
            results.append({'old_name': old_name, 'new_name': new_name, 'status': 'error', 'error': '源文件不存在'})
            continue
        if os.path.exists(new_path):
            results.append({'old_name': old_name, 'new_name': new_name, 'status': 'error', 'error': '目标文件已存在'})
            continue
        try:
            os.rename(old_path, new_path)
            # 同步更新 DB
            pending_rec = pending_by_name.get(old_name)
            if pending_rec:
                excel.update_record(pending_rec.get('book_id'), {
                    'file_name': new_name,
                    'file_path': new_path,
                })
            results.append({'old_name': old_name, 'new_name': new_name, 'status': 'ok'})
        except OSError as e:
            results.append({'old_name': old_name, 'new_name': new_name, 'status': 'error', 'error': str(e)})

    if any(r['status'] == 'ok' for r in results):
        excel.save()
        invalidate_excel_cache('books')
        invalidate_state('books')

    return jsonify({'results': results, 'total': len(results), 'ok_count': sum(1 for r in results if r['status'] == 'ok')})


@books_bp.route('/find-and-collect', methods=['POST'])
def find_and_collect_books():
    """扫描 BaiduNetdiskDownload 第一层 .txt 文件，归集 + 自动整理书名。

    流程：查重 → 移动到小说目录 → 自动清理文件名 → 入库。
    """
    data = request.get_json() or {}
    dry_run = data.get('dry_run', True)
    renames = data.get('renames', {})
    overwrites = data.get('overwrites', [])  # 用户勾选的覆盖路径列表
    if not isinstance(overwrites, list):
        overwrites = []
    overwrites_set = set(overwrites)
    target_dir_param = data.get('target_dir', None)  # 用户指定的目标目录

    from web.shared import _load_config
    config = _load_config()
    book_dirs = config.get('path_config', {}).get('book_dirs', [])

    baidu_dir = None
    novel_dir = None
    for d in book_dirs:
        d_resolved = _resolve_path(d)
        if 'BaiduNetdiskDownload' in d:
            baidu_dir = d_resolved
        else:
            novel_dir = d_resolved

    if not baidu_dir or not os.path.isdir(baidu_dir):
        return jsonify({'error': '未找到 BaiduNetdiskDownload 目录'}), 400

    # 优先使用用户指定的目标目录
    if target_dir_param:
        novel_dir = _resolve_path(target_dir_param)

    if not novel_dir:
        novel_dir = _resolve_path(book_dirs[0]) if book_dirs else None
    if not novel_dir or not os.path.isdir(novel_dir):
        return jsonify({
            'error': '未找到目标归集目录',
            'need_target_dir': True,
        }), 400

    # 扫描 BaiduNetdiskDownload 第一层 .txt
    txt_files = []
    for item in os.listdir(baidu_dir):
        item_path = os.path.join(baidu_dir, item)
        if os.path.isfile(item_path) and item.lower().endswith('.txt'):
            txt_files.append(item_path)

    # 获取已有图书信息
    excel = get_excel('books')
    existing = excel.get_all_records()

    # 待归集记录映射：clean_title → record（status=新增的即是尚未归集的）
    pending_by_clean = {}
    for r in existing:
        status = r.get('status', '') or ''
        if status == '新增':
            key = clean_title(r.get('file_name', ''))
            if key:
                pending_by_clean[key] = r

    # 已归集记录的 文件名/标题 集合（用于严格查重）
    existing_names = set()
    existing_titles = {}  # title → record（保留记录以对比文件大小）
    for r in existing:
        status = r.get('status', '') or ''
        if status == '新增':
            continue
        existing_names.add(r.get('file_name', ''))
        t = r.get('title', '')
        if t:
            existing_titles[t] = r

    results = []
    for fp in txt_files:
        file_name = os.path.basename(fp)
        file_size = os.path.getsize(fp)
        cleaned = clean_title(file_name)
        parsed = parse_filepath(fp)
        title = parsed.get('title', '') or cleaned

        # ── 查重检测（增强版：支持按大小决定是否覆盖） ──
        is_duplicate = False
        can_overwrite = False
        existing_size = 0
        duplicate_type = None  # 'filename' | 'title' | None

        if file_name in existing_names:
            is_duplicate = True
            duplicate_type = 'filename'
        elif title in existing_titles:
            existing_rec = existing_titles[title]
            try:
                existing_size = int(existing_rec.get('file_size', 0) or 0)
            except (ValueError, TypeError):
                existing_size = 0
            if existing_size > 0 and file_size > existing_size:
                can_overwrite = True  # 新文件更大 → 允许覆盖
            elif existing_size > 0:
                # 已知旧文件大小且不比新文件小 → 重复
                is_duplicate = True
                duplicate_type = 'title'
            else:
                # 旧文件大小未知（空值/无效），无法判断 → 不拦截，允许覆盖
                can_overwrite = True

        # 用户强制覆盖 → 绕过查重
        can_collect = not is_duplicate or fp in overwrites_set

        # ── 计算最终目标目录 ──
        # 覆盖旧文件时，新文件应放到旧文件所在目录
        item_target_dir = novel_dir
        if title in existing_titles and (can_overwrite or fp in overwrites_set):
            old_fp = existing_titles[title].get('file_path', '')
            if old_fp:
                resolved_old = _resolve_path(old_fp)
                old_dir = os.path.dirname(resolved_old)
                if os.path.isdir(old_dir):
                    item_target_dir = old_dir

        result = {
            'file_path': fp,
            'file_name': file_name,
            'clean_title': cleaned,
            'title': title,
            'size': file_size,
            'is_duplicate': is_duplicate,
            'can_overwrite': can_overwrite,
            'existing_size': existing_size,
            'duplicate_type': duplicate_type,
            'moved_to': os.path.join(item_target_dir, file_name),
        }

        # ── 执行归集 ──
        if not dry_run and can_collect:
            existing_pending = pending_by_clean.get(cleaned)  # 待归集旧记录（如有）

            try:
                # 1. 覆盖：删除旧记录文件（含用户强制覆盖）
                if (can_overwrite or fp in overwrites_set) and title in existing_titles:
                    old_fp = existing_titles[title].get('file_path', '')
                    if old_fp:
                        resolved_old = _resolve_path(old_fp)
                        if os.path.exists(resolved_old):
                            os.remove(resolved_old)

                # 2. 确保目标目录存在并移动到目标目录
                raw_target = os.path.join(item_target_dir, file_name)
                os.makedirs(item_target_dir, exist_ok=True)
                shutil.move(fp, raw_target)
                result['status'] = 'moved'

                # 3. 清理文件名
                ext = os.path.splitext(file_name)[1]
                user_rename = renames.get(file_name, '')
                if user_rename:
                    user_name = user_rename.strip()
                    if not user_name.endswith(ext):
                        user_name += ext
                    new_file_name = user_name
                    new_file_path = os.path.join(item_target_dir, new_file_name)
                    if not os.path.exists(new_file_path):
                        os.rename(raw_target, new_file_path)
                        final_path = new_file_path
                        final_name = new_file_name
                        result['cleaned_name'] = new_file_name
                    else:
                        final_path = raw_target
                        final_name = file_name
                elif cleaned and cleaned != os.path.splitext(file_name)[0]:
                    new_file_name = cleaned + ext
                    new_file_path = os.path.join(item_target_dir, new_file_name)
                    if not os.path.exists(new_file_path):
                        os.rename(raw_target, new_file_path)
                        final_path = new_file_path
                        final_name = new_file_name
                        result['cleaned_name'] = new_file_name
                    else:
                        final_path = raw_target
                        final_name = file_name
                else:
                    final_path = raw_target
                    final_name = file_name

                result['moved_to'] = final_path

                # 4. 入库（如有待归集旧记录则更新之，否则新建）
                parsed = parse_filepath(final_path)
                tags_list = list(parsed.get('tags', []))
                record = {
                    'file_name': final_name,
                    'file_path': final_path,
                    'file_size': str(file_size),
                    'format': 'txt',
                    'title': cleaned or title,
                    'author': parsed.get('author', ''),
                    'tags': ','.join(tags_list),
                    'status': 'new',
                }
                if existing_pending:
                    record['book_id'] = existing_pending.get('book_id', '')
                excel.add_or_update_record(record, save=False)
                result['imported'] = True
                result['updated_existing'] = existing_pending is not None

            except (shutil.Error, OSError) as e:
                result['status'] = f'error: {e}'
                result['imported'] = False
        elif not dry_run:
            result['status'] = 'duplicate_skipped'
        else:
            result['status'] = 'preview'

        results.append(result)

    if not dry_run:
        excel.save()
        invalidate_excel_cache('books')
        invalidate_state('books')

    return jsonify({
        'total_found': len(txt_files),
        'duplicates': sum(1 for r in results if r.get('is_duplicate')),
        'dry_run': dry_run,
        'results': results,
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
    """删除图书记录，同时删除原始文件。"""
    excel = get_excel('books')
    row = excel.find_row_by_id(book_id)
    if not row:
        return jsonify({'error': '未找到该图书'}), 404

    record = excel._row_to_record([cell.value for cell in row])
    file_path = record.get('file_path', '')

    success = excel.delete_record(book_id)
    if not success:
        return jsonify({'error': '删除记录失败'}), 500

    # 同时删除原始文件
    file_deleted = False
    if file_path:
        resolved = _resolve_path(file_path)
        if os.path.exists(resolved):
            try:
                os.remove(resolved)
                file_deleted = True
            except OSError as e:
                invalidate_excel_cache('books')
                invalidate_state('books')
                return jsonify({
                    'success': True,
                    'warning': f'记录已删除，但文件删除失败：{e}',
                    'file_path': resolved,
                }), 200

    invalidate_excel_cache('books')
    invalidate_state('books')
    return jsonify({
        'success': True,
        'file_deleted': file_deleted,
        'file_path': file_path,
    })


@books_bp.route('/<book_id>/rename', methods=['POST'])
def rename_book_file(book_id):
    """重命名图书文件 — 修改文件名 + 更新 Excel 记录。"""
    data = request.get_json()
    if not data or 'new_name' not in data:
        return jsonify({'error': '请提供 new_name'}), 400

    new_name = data['new_name'].strip()
    if not new_name:
        return jsonify({'error': '文件名不能为空'}), 400

    # 禁止修改扩展名以外的路径信息
    if '/' in new_name or '\\' in new_name:
        return jsonify({'error': '文件名不能包含路径分隔符'}), 400

    excel = get_excel('books')
    row = excel.find_row_by_id(book_id)
    if not row:
        return jsonify({'error': '未找到该图书'}), 404

    record = excel._row_to_record([cell.value for cell in row])
    old_path = _resolve_path(record.get('file_path', ''))
    old_name = record.get('file_name', '')

    if not old_path or not os.path.exists(old_path):
        return jsonify({'error': '原始文件不存在', 'file_path': old_path}), 404

    old_dir = os.path.dirname(old_path)
    old_ext = os.path.splitext(old_name)[1]
    # 如果新文件名没有扩展名，自动补上原扩展名
    if '.' not in new_name:
        new_name = new_name + old_ext
    else:
        # 禁止改扩展名
        new_ext = os.path.splitext(new_name)[1]
        if new_ext.lower() != old_ext.lower():
            return jsonify({'error': f'不能修改文件扩展名（{old_ext}）'}), 400

    new_path = os.path.join(old_dir, new_name)

    if os.path.exists(new_path) and new_path != old_path:
        return jsonify({'error': f'目标文件已存在：{new_name}'}), 409

    try:
        os.rename(old_path, new_path)
    except OSError as e:
        return jsonify({'error': f'文件重命名失败：{e}'}), 500

    # 更新 Excel 记录
    excel.update_record(book_id, {
        'file_name': new_name,
        'file_path': new_path,
        'title': record.get('title', '') or os.path.splitext(new_name)[0],
    })

    invalidate_excel_cache('books')
    invalidate_state('books')

    return jsonify({
        'success': True,
        'old_name': old_name,
        'new_name': new_name,
        'file_path': new_path,
    })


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
    # 额外返回激进清理后的干净标题（用于重命名建议）
    result['clean_title'] = clean_title(data['filename'])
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
