#!/usr/bin/env python3
"""resourceTool - 本地资源管理平台 (Flask 后端)

启动:
    cd e:/tools/_dev/resourceTool && python web/app.py
"""

import os
import re
import sys
from pathlib import Path

# 确保项目根目录在 Python 路径中
_project_root = str(Path(__file__).resolve().parent.parent)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from flask import Flask, request, send_from_directory
from flask_cors import CORS

from web.routes.books import books_bp
from web.routes.tags import tags_bp
from web.routes.files import files_bp
from web.routes.stats import stats_bp
from web.routes.images import images_bp
from web.routes.movies import movies_bp
from web.routes.batch import batch_bp
from web.routes.search import search_bp
from web.routes.backups import backups_bp
from web.routes.progress import progress_bp
from web.routes.metadata import metadata_bp
from web.routes.scanner import scanner_bp

app = Flask(__name__)
CORS(app)

# 注册蓝图
app.register_blueprint(books_bp)
app.register_blueprint(tags_bp)
app.register_blueprint(files_bp)
app.register_blueprint(stats_bp)
app.register_blueprint(images_bp)
app.register_blueprint(movies_bp)
app.register_blueprint(batch_bp)
app.register_blueprint(search_bp)
app.register_blueprint(backups_bp)
app.register_blueprint(progress_bp)
app.register_blueprint(metadata_bp)
app.register_blueprint(scanner_bp)


# ─── SPA 静态文件服务 ─────────────────────────────────────────────────

DIST_DIR = Path(__file__).resolve().parent / 'static' / 'dist'


@app.route('/assets/<path:filename>')
def serve_assets(filename):
    """提供 JS/CSS 等静态资源。"""
    if DIST_DIR.exists():
        return send_from_directory(str(DIST_DIR / 'assets'), filename)
    return '', 404


@app.route('/')
def index():
    """SPA 入口页。"""
    if DIST_DIR.exists() and (DIST_DIR / 'index.html').exists():
        return send_from_directory(str(DIST_DIR), 'index.html')
    return '<h1>🏝️ resourceTool API</h1><p>Frontend not built yet. Run: cd frontend && npm run dev</p>'


@app.errorhandler(404)
def not_found(e):
    """对非 API 的 404 返回 SPA 入口，让 React Router 处理。"""
    if not request.path.startswith('/api/'):
        if DIST_DIR.exists() and (DIST_DIR / 'index.html').exists():
            return send_from_directory(str(DIST_DIR), 'index.html')
    return '', 404


if __name__ == '__main__':
    host = os.environ.get('FLASK_HOST', '0.0.0.0')
    port = int(os.environ.get('FLASK_PORT', '5001'))

    # 使用 werkzeug 启动（比 app.run() 更可靠，避免 Windows 端口重用问题）
    from werkzeug.serving import run_simple
    print(f'[resourceTool] 启动: http://{host}:{port}')
    run_simple(host, port, app, use_reloader=True, use_debugger=True)
