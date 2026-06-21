"""Scanner API — 扫描下载目录发现新影片。

端点:
    POST /api/scanner/scan   — 扫描配置中的 movie_dirs（异步，返回 task_id）
    GET  /api/scanner/status — 查询扫描任务状态
"""

import os
import threading
import uuid

from flask import Blueprint, jsonify, request

from core.scanner import Scanner
from web.shared import get_excel, get_task_tracker, invalidate_excel_cache
from web.server_state import invalidate_state

scanner_bp = Blueprint('scanner', __name__, url_prefix='/api/scanner')


def _run_scan(task_id: str, directories: list[str] | None = None):
    """后台执行扫描。"""
    tracker = get_task_tracker()
    try:
        # 加载配置
        from web.shared import _load_config
        config = _load_config()
        excel = get_excel('movies')
        scanner = Scanner(config, excel)

        tracker.update(task_id, total=1, done=0, current='开始扫描...')
        tracker.add_message(task_id, '开始扫描目录...')

        if directories:
            combined = {'total': 0, 'added': 0, 'updated': 0, 'errors': 0}
            for i, d in enumerate(directories):
                if not os.path.isdir(d):
                    tracker.add_message(task_id, f'⚠️ 目录不存在: {d}')
                    continue
                tracker.update(
                    task_id, total=len(directories), done=i,
                    current=f'扫描: {d}'
                )
                result = scanner.scan_directory(d)
                combined['total'] += result['total']
                combined['added'] += result['added']
                combined['updated'] += result['updated']
                combined['errors'] += result['errors']
        else:
            result = scanner.scan_all()
            combined = result

        invalidate_excel_cache('movies')
        invalidate_state('movies')

        msg = (f'扫描完成: 共 {combined["total"]} 个文件, '
               f'新增 {combined["added"]}, 更新 {combined["updated"]}')
        if combined['errors']:
            msg += f', 错误 {combined["errors"]}'
        tracker.update(task_id, total=1, done=1, current=msg)
        tracker.add_message(task_id, msg)

    except ValueError as e:
        tracker.update(task_id, current=str(e))
        tracker.add_message(task_id, f'❌ 配置错误: {e}')
    except Exception as e:
        tracker.update(task_id, current=f'错误: {e}')
        tracker.add_message(task_id, f'❌ 扫描出错: {e}')
    finally:
        tracker.finish(task_id)


@scanner_bp.route('/scan', methods=['POST'])
def api_scan():
    """启动扫描（异步）。"""
    data = request.get_json() or {}
    directories = data.get('directories', None)

    task_id = uuid.uuid4().hex[:12]
    tracker = get_task_tracker()
    tracker.create(task_id)

    thread = threading.Thread(
        target=_run_scan, args=(task_id, directories), daemon=True
    )
    thread.start()

    return jsonify({'task_id': task_id})


@scanner_bp.route('/status')
def api_status():
    """查询扫描任务状态。"""
    task_id = request.args.get('task_id', '')
    tracker = get_task_tracker()
    if not task_id:
        return jsonify({'running': False, 'total': 0, 'done': 0, 'current': ''})
    task = tracker.get(task_id)
    if not task:
        return jsonify({'running': False, 'total': 0, 'done': 0, 'current': ''})
    return jsonify({
        'running': task.get('running', False),
        'total': task.get('total', 0),
        'done': task.get('done', 0),
        'current': task.get('current', ''),
        'messages': task.get('messages', []),
    })
