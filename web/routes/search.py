"""跨类型搜索 API 蓝图 — 同时搜索图书/图片/电影。"""

from flask import Blueprint, jsonify, request

from web.shared import get_excel
from web.validation import safe_int, safe_string

search_bp = Blueprint('search', __name__, url_prefix='/api/search')


def _search_books(q: str, limit: int = 10) -> list:
    """搜索图书。"""
    try:
        excel = get_excel('books')
    except ValueError:
        return []
    records = excel.get_all_records()
    ql = q.lower()
    results = []
    for r in records:
        text = (
            r.get('title', '') + ' ' +
            r.get('author', '') + ' ' +
            r.get('file_name', '') + ' ' +
            r.get('tags', '')
        ).lower()
        if ql in text:
            results.append({
                'type': 'book',
                'id': r.get('book_id', ''),
                'title': r.get('title', '') or r.get('file_name', ''),
                'subtitle': r.get('author', '') or r.get('format', ''),
                'tags': r.get('tags', ''),
            })
            if len(results) >= limit:
                break
    return results


def _search_images(q: str, limit: int = 10) -> list:
    """搜索图片。"""
    try:
        excel = get_excel('images')
    except ValueError:
        return []
    records = excel.get_all_records()
    ql = q.lower()
    results = []
    for r in records:
        text = (
            r.get('file_name', '') + ' ' +
            r.get('camera', '') + ' ' +
            r.get('tags', '')
        ).lower()
        if ql in text:
            results.append({
                'type': 'image',
                'id': r.get('image_id', ''),
                'title': r.get('file_name', ''),
                'subtitle': r.get('camera', '') or f"{r.get('width', '')}×{r.get('height', '')}",
                'tags': r.get('tags', ''),
            })
            if len(results) >= limit:
                break
    return results


def _search_movies(q: str, limit: int = 10) -> list:
    """搜索电影。"""
    try:
        excel = get_excel('movies')
    except ValueError:
        return []
    records = excel.get_all_records()
    ql = q.lower()
    results = []
    for r in records:
        text = (
            r.get('movie_name', '') + ' ' +
            r.get('file_name', '') + ' ' +
            r.get('actor', '') + ' ' +
            r.get('tags', '')
        ).lower()
        if ql in text:
            results.append({
                'type': 'movie',
                'id': r.get('movie_id', ''),
                'title': r.get('movie_name', '') or r.get('file_name', ''),
                'subtitle': r.get('actor', '') or r.get('release_year', ''),
                'tags': r.get('tags', ''),
                'rating': int(r.get('rating', '0') or '0'),
            })
            if len(results) >= limit:
                break
    return results


@search_bp.route('', methods=['GET'])
def search_all():
    """跨类型搜索。"""
    q = safe_string(request.args.get('q', ''), max_length=200)
    limit = safe_int(request.args.get('limit'), 10, min_val=1, max_val=50)

    if not q:
        return jsonify({'books': [], 'images': [], 'movies': [], 'total': 0})

    books = _search_books(q, limit)
    images = _search_images(q, limit)
    movies = _search_movies(q, limit)

    return jsonify({
        'books': books,
        'images': images,
        'movies': movies,
        'total': len(books) + len(images) + len(movies),
    })
