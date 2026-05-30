"""文件名智能解析引擎 — 从图书文件名中提取书名、作者、卷册等信息。

基于优先级的规则链解析，参考了《终极文件名批量处理工具.py》的处理模式。
支持中英文常见图书文件命名格式。
"""

import os
import re


# ── 规则链（按优先级顺序） ─────────────────────────────────────────────

PATTERNS = [
    # 1. 《书名》格式 — 最明确的标识
    (r'[《（(]\s*(.+?)\s*[》）)]', 'title'),
    # 2. 【书名】格式
    (r'[【\[]\s*(.+?)\s*[】\]]', 'title'),
    # 3. 作者：xxx / 作者 xxx
    (r'作者[：:]\s*(.+?)(?:[，,。.\s]|$)', 'author'),
    # 4. 作者名 in [] 或 ()
    (r'[\[（(]\s*作者\s*[：:]\s*(.+?)[\]）)]', 'author'),
    # 5. 第X卷 / 第X册 / Vol.X
    (r'第\s*(\d+)\s*[卷册部]', 'volume'),
    (r'[Vv][Oo][Ll]\s*\.?\s*(\d+)', 'volume'),
    # 6. ISBN
    (r'(\d{13}|\d{10}(?:\d{3})?)', 'isbn'),
    # 7. 提取站点标识去除
    (r'[\[【]\s*([^\]】]+?)(?:\.(?:org|com|net|cn|cc))?\s*[\]】]', 'site_tag'),
    # 8. 提取 .txt / .epub 等扩展名前的名称
    (r'^(.+?)(?:\.(?:txt|epub|pdf|mobi|azw3|docx?))$', 'basename'),
]


# ── 需要去除的噪声关键词 ────────────────────────────────────────────────

NOISE_WORDS = [
    '连载中', '加料版', '精校版', '全本', '完结', '校对版',
    '无删减', '完整版', '文字版', 'TXT', 'txt',
]

# 需要去除的站点标识
SITE_PATTERNS = [
    r'搜书吧', r'sxsy\.org', r'万卷书屋', r'全本小说网',
    r'飘逸文学', r'69书吧', r'笔趣阁',
]


def clean_noise(name: str) -> str:
    """去除文件名中的噪声关键词。"""
    for word in NOISE_WORDS:
        name = name.replace(word, '')
    for pattern in SITE_PATTERNS:
        name = re.sub(pattern, '', name, flags=re.IGNORECASE)
    # 去除多余空白和分隔符
    name = re.sub(r'[\s_\-—]+', ' ', name).strip()
    name = re.sub(r'[\[【].*?[\]】]', '', name).strip()
    return name


def parse_filename(filename: str) -> dict:
    """解析文件名，返回结构化信息。

    返回:
        {
            'title': str,       # 提取的书名
            'author': str,      # 提取的作者
            'volume': str,      # 卷册号
            'isbn': str,        # ISBN 号
            'original': str,    # 原始文件名（不含扩展名）
            'cleaned': str,     # 去除噪声后的名称
            'confidence': float, # 置信度 0.0 ~ 1.0
        }
    """
    # 去掉扩展名
    base_name = os.path.splitext(filename)[0]

    result = {
        'title': '',
        'author': '',
        'volume': '',
        'isbn': '',
        'original': base_name,
        'cleaned': '',
        'confidence': 0.0,
    }

    if not base_name.strip():
        return result

    cleaned = clean_noise(base_name)
    result['cleaned'] = cleaned

    # 逐条应用规则
    for pattern, field in PATTERNS:
        match = re.search(pattern, cleaned)
        if match:
            value = match.group(1).strip()
            if field == 'title' and value:
                result['title'] = value
                result['confidence'] = max(result['confidence'], 0.9)
            elif field == 'author' and value:
                result['author'] = value
                result['confidence'] = max(result['confidence'], 0.8)
            elif field == 'volume' and value:
                result['volume'] = value
            elif field == 'isbn' and value:
                # ISBN 13 位或 10 位
                if len(value) in (10, 13):
                    result['isbn'] = value
                    result['confidence'] = max(result['confidence'], 0.7)

    # 如果还没提取到书名，尝试用书名号外的第一部分
    if not result['title']:
        # 去掉作者标记后的文本
        text = re.sub(r'[\[（(].*?[\]）)]', '', cleaned).strip()
        text = re.sub(r'作者[：:].*$', '', text).strip()
        # 取第一部分作为候选
        parts = re.split(r'[_\s\-—]+', text)
        if parts and parts[0]:
            candidate = parts[0].strip()
            if candidate and len(candidate) >= 2:
                result['title'] = candidate
                result['confidence'] = max(result['confidence'], 0.3)

    return result


def parse_filepath(filepath: str) -> dict:
    """解析完整文件路径（含目录），尝试从目录名获取额外信息。"""
    result = parse_filename(os.path.basename(filepath))
    parent_dir = os.path.basename(os.path.dirname(filepath))
    if parent_dir and parent_dir not in ('.', '..'):
        # 如果文件名解析出置信度不高，用目录名辅助
        if result['confidence'] < 0.5:
            dir_result = parse_filename(parent_dir)
            if dir_result['title'] and dir_result['confidence'] > result['confidence']:
                result['title'] = dir_result['title'] or result['title']
                result['author'] = dir_result['author'] or result['author']
    return result
