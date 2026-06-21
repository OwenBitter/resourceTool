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
    # ── 以下为小说网文增强规则（优先级低于正式图书规则） ──
    # 9. 作者(2-6字)-书名 / 短名-长名 格式
    (r'^([\u4e00-\u9fff]{2,6})[-—]([\u4e00-\u9fff\w\u3000-\u303f\uff00-\uffef]{2,30})$', 'author_title'),
    # 10. 书名-作者(2-6字) 格式
    (r'^([\u4e00-\u9fff\w\u3000-\u303f\uff00-\uffef]{2,30})[-—]([\u4e00-\u9fff]{2,6})$', 'title_author'),
    # 11. 小说后缀标记（从原文提取）
    (r'(加料|精校版|全本|完结|无删减)', 'novel_tag'),
]


# ── 需要去除的噪声关键词 ────────────────────────────────────────────────

NOISE_WORDS = [
    '连载中', '加料', '加料版', '精校版', '全本', '完结', '校对版',
    '无删减', '完整版', '文字版', '修改版', 'TXT', 'txt',
]

# 需要去除的站点标识
SITE_PATTERNS = [
    r'搜书吧', r'sxsy\.org', r'万卷书屋', r'全本小说网',
    r'飘逸文学', r'69书吧', r'笔趣阁',
]


# ── 超强清理模式（用于 clean_title，比 clean_noise 更激进） ────────────

_CLEAN_PATTERNS = [
    # 括号包围的元数据（先处理，避免干扰后续匹配）
    r'\s*\([^)]*\d+[-_]\d+[-_]\d+\)',
    r'\s*\([^)]*\d+[-_]\d+\)',
    r'\s*\([^)]*\)',
    r'\s*[（][^）]*[）]',
    r'\s*\[[^\]]*\]',
    r'\s*【[^】]*】',
    r'\s*\[连载中[^\]]*\]',
    # 数字章节（安全模式，要求前有空白或位于末尾）
    r'\s*第\s*\d+\s*卷',
    r'\s*\d+\s*卷',
    r'\s*第\s*\d+[-_]\d+\s*章',
    r'\s*第\s*\d+\s*章',
    r'\s*\d+\s*章',
    r'\s*\d+\s*集',
    r'\s*去广\d+',
    # 残留的站点/域名片段（如 .org .com .net .cc .cn）
    r'[.\s]*(?:org|com|net|cc|cn|me|top)\s*$',
    # 尾部 _数字 / -数字（_123 -456 等）
    r'[-_]\d+$',
    # 连续数字组合（123-456、2021_2022 等元数据）
    r'\s*\d+[-_]\d+(?:[-_]\d+)?',
    # 版本号 v1.0 v2.1 等
    r'\s*v\d+(?:\.\d+)?\s*$',
    # 版本标记 v2 等（尾部独立）
    r'\s*v\d+\s*$',
    # 数字版本号 (1.0) (2.1) 等
    r'\s*\d+\.\d+\s*$',
    # 番外章节
    r'\s*番外\d*(?:章|篇|集)?',
    # 版本/状态标记（要求前有空白或 \s*）
    r'\s*加料完结版',
    r'\s*加料版',
    r'\s*精校版',
    r'\s*校对版',
    r'\s*修改版',
    r'\s*完整版',
    r'\s*文字版',
    r'\s*无删减',
    r'\s*完结版',
    r'\s*完结',
    r'\s*全本',
    r'\s*连载',
    r'\s*（完本）',
    r'\s*加料',         # 零或更多空白 + 加料（只去料，保留AI等标题内容）
    r'\s+完',           # 尾部"完"字（要求前有空白）
    r'\s+话',           # "话"字（要求前有空白）
    # 合成/技术标记
    r'\s*[Aa][Ii]\s*',  # AI / ai / Ai 合成语音版
    r'\s*TTS\s*',       # 语音合成
    r'\s*\[TTS\]',
    # 清理后收拾残局 — 连续分隔符、首尾垃圾
    r'[_-]{2,}',         # 多重重叠分隔符 → 后面会 unified 为空格
    r'^[^一-鿿A-Za-z0-9]+',   # 行首非中英文数字字符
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
        'tags': [],
        'sites': [],
    }

    if not base_name.strip():
        return result

    # 新增：从原文提取站点来源 [xxx]
    site_match = re.match(r'^\[([^\]]+?)\]', base_name)
    if site_match:
        site = site_match.group(1).strip()
        if site not in result['sites']:
            result['sites'].append(site)

    # 新增：从原文提取小说标记（clean 之前，避免被去除）
    for tag in re.findall(r'(加料|精校版|全本|完结|无删减)', base_name):
        if tag not in result['tags']:
            result['tags'].append(tag)

    # 新增：从原文提取作者-书名 dash 格式（clean 会将 dash 转为空格）
    # 尝试两种方向，用长度启发式判断: 作者名通常比书名短
    m_author_title = re.match(r'^([\u4e00-\u9fff]{2,6})[-—]([\u4e00-\u9fff\w\u3000-\u303f\uff00-\uffef]{2,30})$', base_name)
    m_title_author = re.match(r'^([\u4e00-\u9fff\w\u3000-\u303f\uff00-\uffef]{2,30})[-—]([\u4e00-\u9fff]{2,6})$', base_name)

    if m_author_title or m_title_author:
        if m_author_title and m_title_author:
            # 两种方向都匹配 → 用长度启发式
            p1, p2 = m_author_title.group(1).strip(), m_author_title.group(2).strip()
            l1, l2 = len(p1), len(p2)
            if l1 <= l2:
                # p1(短)-p2(长) → 默认作者-书名（最常见格式）
                result['author'] = p1
                result['title'] = p2
            else:
                # p1(长)-p2(短) → 书名-作者
                result['title'] = p1
                result['author'] = p2
        elif m_author_title:
            # 作者(短)-书名(长)
            result['author'] = m_author_title.group(1).strip()
            result['title'] = m_author_title.group(2).strip()
        else:  # m_title_author
            # 书名(长)-作者(短)
            result['title'] = m_title_author.group(1).strip()
            result['author'] = m_title_author.group(2).strip()
        result['confidence'] = max(result['confidence'], 0.75)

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
            elif field == 'author_title' and value:
                # 作者(短)-书名(长) dash 格式
                result['author'] = value
                result['title'] = match.group(2).strip()
                result['confidence'] = max(result['confidence'], 0.75)
            elif field == 'title_author' and value:
                # 书名(长)-作者(短) dash 格式
                result['title'] = value
                result['author'] = match.group(2).strip()
                result['confidence'] = max(result['confidence'], 0.75)
            elif field == 'novel_tag' and value:
                if value not in result['tags']:
                    result['tags'].append(value)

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

    # 新增：纯中文无标点 4-20 字 → 小说标题，置信度 0.7
    if re.match(r'^[\u4e00-\u9fff]{4,20}$', cleaned):
        if not result['title']:
            result['title'] = cleaned
            result['confidence'] = 0.7
        elif result['confidence'] < 0.7:
            result['confidence'] = 0.7

    return result


def clean_title(filename: str) -> str:
    """从文件名中提取真正的标题（比 parse_filename 更激进的清理）。

    按照以下优先级进行清理：
    1. 优先匹配「返回」关键词后的标题
    2. 匹配《》中的书名
    3. 处理 @ 符号后的内容
    4. 去除站点前缀 [sxsy.org]、[69书吧] 等
    5. 去除【】里的分类标记
    6. 去除版本标记：加料版、精校版、全本、完结版、修改版、AI加料 等
    7. 去除数字章节：第X卷、第X章、1-XXX等
    8. 去除作者信息标记
    9. 去除括号包围的元数据
    10. 清理后去除多余空白和尾部标点
    11. 返回清理后的标题（不含扩展名）

    Args:
        filename: 文件名（含扩展名，如 'xxx.txt'）

    Returns:
        str: 清理后的干净标题（不含扩展名）
    """
    name = os.path.splitext(filename)[0]
    if not name.strip():
        return ''

    # ── 1. 优先匹配「返回」关键词后的标题 ──
    return_match = re.search(r'返回\s+([^\[\]]+?)(?:\.|$)', name)
    if return_match:
        title = return_match.group(1).strip()
        title = re.sub(r'[\\/*?"<>|]', '', title)
        return title.strip()

    # ── 2. 匹配《》中的书名 ──
    bracket_match = re.search(r'《([^》]+)》', name)
    if bracket_match:
        title = bracket_match.group(1).strip()
        title = re.sub(r'[\\/*?"<>|]', '', title)
        return title.strip()

    # ── 3. 处理 @ 符号后的内容 ──
    if '@' in name:
        prefix = name.split('@', 1)[0].strip()
        content = name.split('@', 1)[1]
        # 去除站点后缀
        content = re.sub(r'\[搜书吧\].*$', '', content)
        content = re.sub(r'\[sxsy.org\]*$', '', content)
        # 去除特殊符号
        content = re.sub(r'[⊙★☆◆◇□■▲▼♠♣♥♦♪♫♬♭]', '', content)
        # 去除作者标记
        content = re.sub(r'\s*[（(][^）)]*作者[^）)]*[）)]', '', content)
        content = re.sub(r'\s*作者[:：_][^,\s\[\]]+', '', content)
        content = re.sub(r'\s+作者[^,\s\[\]]+', '', content)
        content = re.sub(r'\s*\([^)]*作者[^)]*\)', '', content)
        # 应用清理模式
        for pattern in _CLEAN_PATTERNS:
            content = re.sub(pattern, '', content)
        content = ' '.join(content.split())
        title = re.sub(r'[\\/*?"<>|]', '', content)
        if title:
            return title.strip()
        # @ 侧全是元数据 → 用 @ 前的部分继续清理
        name = prefix

    # ── 4~11. 通用清理（无条件应用所有规则） ──
    cleaned = name

    # 4. 去除站点前缀 [xxx]
    while True:
        m = re.match(r'^\[[^\]]*\]\s*', cleaned)
        if m:
            cleaned = cleaned[m.end():]
        else:
            break

    # 5. 去除【】分类标记 — 仿照原 extract_title 逻辑
    m = re.match(r'^【([^】]+)】\s*(.*)', cleaned)
    if m:
        inner = m.group(1)
        rest = m.group(2).strip()
        if rest and re.match(r'^[（(【\[《\d]', rest):
            # rest 是章节/作者等元数据 → 从 【】 内提取书名
            inner_clean = re.sub(r'[（(][^）)]*[）)]', '', inner).strip()
            cleaned = inner_clean if inner_clean else inner
        elif rest:
            # rest 是实际书名
            cleaned = rest
        else:
            # 【】 后无内容，直接从 【】 内提取
            inner_clean = re.sub(r'[（(][^）)]*[）)]', '', inner).strip()
            cleaned = inner_clean if inner_clean else inner

    # 8. 去除作者信息标记
    cleaned = re.sub(r'\s*[（(][^）)]*作者[^）)]*[）)]', '', cleaned)
    cleaned = re.sub(r'\s*作者[:：_][^,\s\[\]]+', '', cleaned)
    cleaned = re.sub(r'\s+作者[^,\s\[\]]+', '', cleaned)

    # 6+7+9. 应用完整清理模式
    for pattern in _CLEAN_PATTERNS:
        cleaned = re.sub(pattern, '', cleaned)

    # 10. 清理多余空白和尾部标点
    cleaned = ' '.join(cleaned.split())
    cleaned = cleaned.strip('_-—· ')
    cleaned = cleaned.rstrip('.')
    cleaned = cleaned.lstrip('.· ')


    # 处理 dash 格式：作者-书名 / 书名-作者 → 提取书名部分
    m_at = re.match(r"^([一-鿿]{2,6})[-—](.+)$", cleaned)
    m_ta = re.match(r"^(.+)[-—]([一-鿿]{2,6})$", cleaned)
    if m_at and m_ta:
        # 两种方向都匹配 → 用长度启发：较长的一方更可能是书名
        p1, p2 = m_at.group(1).strip(), m_at.group(2).strip()
        return (p2 if len(p2) >= len(p1) else p1).strip()
    elif m_at:
        # 仅匹配 短-长 → 短为作者，长为书名
        return m_at.group(2).strip()
    elif m_ta:
        # 仅匹配 长-短 → 长为书名，短为作者
        return m_ta.group(1).strip()
    # 如果还有 dash/underscore，取最长的一段作为标题（最可能是书名）
    if re.search(r'[-—_]', cleaned):
        parts = re.split(r'[-—_]', cleaned)
        parts = [p.strip() for p in parts if p.strip()]
        if parts:
            cleaned = max(parts, key=len)

    title = re.sub(r'[\\/*?"<>|]', '', cleaned)
    title = title.strip()
    return title if title else name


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

    # 新增：从完整路径中提取分类信息（E:\小说 下的子目录名）
    parts = filepath.replace('\\', '/').split('/')
    try:
        novel_idx = parts.index('小说')
        if novel_idx + 1 < len(parts):
            subdir = parts[novel_idx + 1]
            # 解析子目录名，提取分类标签
            # 例如：仙侠-玄幻仙侠H → tags: ['仙侠', '玄幻仙侠H']
            #       动漫-动漫同人H → tags: ['动漫', '动漫同人H']
            categories = re.split(r'[-—]', subdir)
            for cat in categories:
                cat = cat.strip()
                if cat:
                    if cat not in result['tags']:
                        result['tags'].append(cat)
            # category 字段取第一个分类
            if categories:
                result['category'] = categories[0].strip()
    except ValueError:
        pass

    return result
