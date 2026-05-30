"""文件操作 API 蓝图 — 导入、打开、搜索等。"""

import os
import subprocess

from flask import Blueprint, jsonify, request

from web.shared import _resolve_path, get_excel
from web.validation import safe_string, error_response

files_bp = Blueprint('files', __name__, url_prefix='/api/files')


@files_bp.route('/open', methods=['POST'])
def open_file():
    """在文件管理器中打开文件或目录。"""
    data = request.get_json()
    if not data or 'path' not in data:
        return error_response('请提供 path', 400)

    path = _resolve_path(safe_string(data.get('path', ''), max_length=500))
    if not os.path.exists(path):
        return jsonify({'error': '路径不存在'}), 404

    if os.name == 'nt':
        subprocess.Popen(['explorer', '/select,', path])
    else:
        subprocess.Popen(['xdg-open', os.path.dirname(path)])

    return jsonify({'success': True})


@files_bp.route('/browse', methods=['POST'])
def browse_directory():
    """浏览指定目录的文件。"""
    data = request.get_json()
    if not data or 'path' not in data:
        return error_response('请提供 path', 400)

    path = _resolve_path(safe_string(data.get('path', ''), max_length=500))
    if not os.path.exists(path):
        return jsonify({'error': '路径不存在'}), 404

    if not os.path.isdir(path):
        path = os.path.dirname(path)

    items = []
    for item in os.listdir(path):
        item_path = os.path.join(path, item)
        try:
            stat = os.stat(item_path)
            items.append({
                'name': item,
                'path': item_path,
                'is_dir': os.path.isdir(item_path),
                'size': stat.st_size,
                'mtime': stat.st_mtime,
            })
        except OSError:
            pass

    items.sort(key=lambda x: (not x['is_dir'], x['name']))
    return jsonify(items)
