"""备份管理 API — 支持按资源类型备份/恢复。"""

import json
import os
import shutil
import time

from flask import Blueprint, jsonify, request

from web.shared import (
    _load_config, get_excel, get_config_dir, invalidate_excel_cache,
    format_file_size, RESOURCE_TYPES,
)
from web.server_state import get_state, invalidate_state
from web.validation import validate_resource, safe_string, error_response

backups_bp = Blueprint('backups', __name__, url_prefix='/api/backups')

VALID_RESOURCES = ['books', 'images', 'movies']


@backups_bp.route('', methods=['GET'])
def api_backups():
    """获取指定资源类型的备份列表。"""
    resource = request.args.get('resource', 'books')
    if not validate_resource(resource):
        return error_response(f'未知资源类型: {resource}', 400)

    config = _load_config()
    backup_dir = config.get('path_config', {}).get('backup_dir', '')
    if not backup_dir or not os.path.exists(backup_dir):
        return jsonify({'backups': [], 'dir': backup_dir, 'resource': resource})

    type_def = RESOURCE_TYPES.get(resource, {})
    filename = type_def.get('filename', '')

    files = []
    for f in sorted(os.listdir(backup_dir), reverse=True):
        if not f.endswith('.xlsx'):
            continue
        # 按资源类型过滤备份文件
        if filename and filename in f:
            path = os.path.join(backup_dir, f)
            if os.path.isfile(path):
                stat = os.stat(path)
                files.append({
                    'name': f,
                    'size': format_file_size(stat.st_size),
                    'mtime': int(stat.st_mtime),
                    'mtime_str': time.strftime('%Y-%m-%d %H:%M:%S',
                                               time.localtime(stat.st_mtime)),
                    'resource': resource,
                })
    return jsonify({'backups': files, 'dir': backup_dir, 'resource': resource})


@backups_bp.route('/create', methods=['POST'])
def api_backup_create():
    """创建指定资源类型的备份。"""
    data = request.get_json() or {}
    resource = data.get('resource', 'books')
    if not validate_resource(resource):
        return error_response(f'未知资源类型: {resource}', 400)

    config = _load_config()
    backup_dir = config.get('path_config', {}).get('backup_dir', '')
    if not backup_dir:
        return jsonify({'error': '未配置备份目录'}), 400

    try:
        excel = get_excel(resource)
        target = excel.backup_excel(backup_dir)
        invalidate_excel_cache(resource)
        return jsonify({
            'success': True, 'path': target, 'resource': resource,
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@backups_bp.route('/restore/<filename>', methods=['POST'])
def api_backup_restore(filename):
    """恢复指定资源类型的备份。"""
    if '..' in filename or '/' in filename or '\\' in filename or not filename.endswith('.xlsx'):
        return error_response('非法文件名', 400)

    resource = request.args.get('resource', 'books')
    if not validate_resource(resource):
        return error_response(f'未知资源类型: {resource}', 400)

    config = _load_config()
    backup_dir = config.get('path_config', {}).get('backup_dir', '')
    src = os.path.join(backup_dir, filename)
    if not os.path.exists(src):
        return jsonify({'success': False, 'error': '备份文件不存在'}), 404

    real_backup = os.path.realpath(backup_dir)
    real_src = os.path.realpath(src)
    if not real_src.startswith(real_backup):
        return jsonify({'success': False, 'error': '非法文件路径'}), 400

    try:
        excel = get_excel(resource)
        dst = excel.excel_path
        shutil.copy2(src, dst)
        invalidate_excel_cache(resource)
        invalidate_state(resource)
        return jsonify({
            'success': True, 'restored': filename, 'resource': resource,
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@backups_bp.route('/<filename>', methods=['DELETE'])
def api_backup_delete(filename):
    """删除备份文件。"""
    if '..' in filename or '/' in filename or '\\' in filename or not filename.endswith('.xlsx'):
        return error_response('非法文件名', 400)

    config = _load_config()
    backup_dir = config.get('path_config', {}).get('backup_dir', '')
    path = os.path.join(backup_dir, filename)
    if not os.path.exists(path):
        return jsonify({'success': False, 'error': '文件不存在'}), 404

    real_backup = os.path.realpath(backup_dir)
    real_path = os.path.realpath(path)
    if not real_path.startswith(real_backup):
        return jsonify({'success': False, 'error': '非法文件路径'}), 400

    try:
        os.unlink(path)
        return jsonify({'success': True, 'deleted': filename})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
