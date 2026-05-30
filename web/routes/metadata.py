"""元数据扫描 — 使用 ffprobe 分析视频文件并自动打标签。"""

import json
import os
import subprocess
import threading
import uuid

from flask import Blueprint, jsonify, request

from web.shared import get_excel, get_task_tracker, invalidate_excel_cache
from web.server_state import invalidate_state
from web.validation import validate_resource, safe_string, error_response

metadata_bp = Blueprint('metadata', __name__, url_prefix='/api/metadata')

VIDEO_EXTENSIONS = {
    '.mp4', '.mkv', '.avi', '.wmv', '.mov', '.flv',
    '.ts', '.m2ts', '.iso', '.rmvb', '.webm',
}


def _probe_video(file_path: str) -> dict | None:
    """使用 ffprobe 获取视频流信息。"""
    try:
        result = subprocess.run(
            ['ffprobe', '-v', 'quiet', '-print_format', 'json',
             '-show_streams', '-select_streams', 'v:0', file_path],
            capture_output=True, text=True, timeout=15,
        )
        if result.returncode != 0:
            return None
        data = json.loads(result.stdout)
        streams = data.get('streams', [])
        return streams[0] if streams else None
    except (subprocess.TimeoutExpired, json.JSONDecodeError, FileNotFoundError):
        return None


def _classify_resolution(width: int) -> str:
    """根据宽度分类分辨率标签。"""
    if width >= 3840:
        return '4K'
    elif width >= 1920:
        return '1080p'
    elif width >= 1280:
        return '720p'
    return ''


def _extract_frame_rate(stream: dict) -> float:
    """解析帧率字符串 'num/den' → float。"""
    fps_str = stream.get('r_frame_rate', '0/1')
    try:
        num, den = fps_str.split('/')
        return float(num) / float(den)
    except (ValueError, ZeroDivisionError):
        return 0.0


def _run_metadata_scan(task_id: str, resource: str = 'movies'):
    """后台执行元数据扫描。"""
    tracker = get_task_tracker()
    try:
        excel = get_excel(resource)
        records = excel.get_all_records()

        # 只处理有文件路径且存在的视频文件
        videos = []
        for r in records:
            fp = r.get('file_path', '')
            ext = os.path.splitext(fp)[1].lower()
            if fp and os.path.exists(fp) and ext in VIDEO_EXTENSIONS:
                videos.append(r)

        total = len(videos)
        tracker.update(task_id, total=total, done=0, current='准备扫描...')

        tags_added: dict[str, int] = {}
        done = 0

        for r in videos:
            file_path = r.get('file_path', '')
            fname = os.path.basename(file_path)
            tracker.update(task_id, done=done + 1, current=fname)

            stream = _probe_video(file_path)
            if not stream:
                done += 1
                continue

            width = stream.get('width', 0)
            fps = _extract_frame_rate(stream)
            codec = stream.get('codec_name', '')
            color_space = stream.get('color_space', '')

            new_tags = []
            res_tag = _classify_resolution(width)
            if res_tag:
                new_tags.append(res_tag)
            if fps >= 55:
                new_tags.append('60fps')
            if codec in ('hevc', 'h265'):
                new_tags.append('HEVC')
            elif codec == 'av1':
                new_tags.append('AV1')
            if 'bt2020' in str(color_space).lower():
                new_tags.append('HDR')

            if new_tags:
                existing_tags = [t.strip()
                                 for t in r.get('tags', '').split(',') if t.strip()]
                added = [t for t in new_tags if t not in existing_tags]
                if added:
                    r['tags'] = ','.join(existing_tags + added)
                    for t in added:
                        tags_added[t] = tags_added.get(t, 0) + 1

            done += 1

        # 批量保存到 Excel
        tag_col = excel._get_column_index('tags')
        id_col = excel._get_column_index(excel.id_field)
        for row in excel.sheet.iter_rows(min_row=2):
            mid = str(row[id_col].value or '')
            for r in videos:
                if r.get(excel.id_field) == mid and 'tags' in r:
                    row[tag_col].value = r['tags']
                    break

        excel.save()
        invalidate_excel_cache(resource)
        invalidate_state(resource)

        msg = ', '.join(f'{t}:{c}' for t,
                        c in sorted(tags_added.items())) or '无新标签'
        tracker.update(task_id, done=done, current=f'完成: {msg}')
        tracker.add_message(task_id, f'扫描完成: {msg}')
    except Exception as e:
        tracker.update(task_id, current=f'错误: {e}')
        tracker.add_message(task_id, f'错误: {e}')
    finally:
        tracker.finish(task_id)


@metadata_bp.route('/scan', methods=['POST'])
def api_metadata_scan():
    """启动元数据扫描（异步）。"""
    data = request.get_json() or {}
    resource = data.get('resource', 'movies')

    task_id = uuid.uuid4().hex[:12]
    tracker = get_task_tracker()
    tracker.create(task_id)

    thread = threading.Thread(
        target=_run_metadata_scan, args=(task_id, resource), daemon=True)
    thread.start()

    return jsonify({'task_id': task_id, 'resource': resource})


@metadata_bp.route('/status')
def api_metadata_status():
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
    })
