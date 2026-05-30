"""SSE 进度推送端点 — 用于长时间运行的操作。"""

import json
import time

from flask import Blueprint, Response

from web.shared import get_task_tracker

progress_bp = Blueprint('progress', __name__, url_prefix='/api/progress')


@progress_bp.route('/<task_id>')
def api_progress(task_id):
    """Server-Sent Events 流。"""
    tracker = get_task_tracker()

    def generate():
        last_data = None
        while True:
            task = tracker.get(task_id)
            if not task:
                yield f"data: {json.dumps({'error': 'Task not found'})}\n\n"
                return

            current_data = json.dumps({
                'running': task.get('running', False),
                'total': task.get('total', 0),
                'done': task.get('done', 0),
                'current': task.get('current', ''),
                'messages': task.get('messages', []),
            }, ensure_ascii=False)

            if current_data != last_data:
                yield f"data: {current_data}\n\n"
                last_data = current_data

            if not task.get('running'):
                return

            time.sleep(0.5)

    return Response(
        generate(),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',
        },
    )
