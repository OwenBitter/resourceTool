"""JAV 番号前缀 → 类型标签映射。

从 movieTool 移植，用于根据番号前缀自动打标签。
核心数据：CODE_PREFIX_MAP 包含 80+ 厂商/类型映射。
"""

import re


# ── Code prefix → type tags ──────────────────────────────────────────────
# Prefixes are matched case-insensitively. Tags are appended (not replaced).
CODE_PREFIX_MAP = {
    # S1
    'SONE':  ['S1', '偶像'],
    'SSIS':  ['S1', '剧情'],
    'SSNI':  ['S1', '剧情'],
    'SOE':   ['S1', '经典'],
    'SNIS':  ['S1', '剧情'],
    'OAE':   ['S1', '写真'],
    # IdeaPocket
    'IPZZ':  ['IdeaPocket', '美少女'],
    'IPX':   ['IdeaPocket', '美少女'],
    'IPZ':   ['IdeaPocket', '美少女'],
    # MOODYZ
    'MIDV':  ['MOODYZ', '巨乳'],
    'MIDE':  ['MOODYZ', '巨乳'],
    'MIAA':  ['MOODYZ', '美少女'],
    'MIDA':  ['MOODYZ', '巨乳'],
    'MIMK':  ['MOODYZ', '漫改'],
    'MIKR':  ['MOODYZ', '企划'],
    # Madonna
    'JUQ':   ['Madonna', '熟女'],
    'JUL':   ['Madonna', '人妻'],
    'JUR':   ['Madonna', '人妻'],
    'URE':   ['Madonna', '漫改'],
    'ACHJ':  ['Madonna', '熟女'],
    # 溜池
    'MEYD':  ['溜池', '人妻'],
    'MDYD':  ['溜池', '人妻'],
    # OPPAI
    'PPPE':  ['OPPAI', '巨乳'],
    'PPPD':  ['OPPAI', '巨乳'],
    # 痴女系
    'DASS':  ['痴女', '硬核'],
    'CJOD':  ['痴女', '巨乳'],
    # SOD
    'STARS': ['SOD', '剧情'],
    'START': ['SOD', '剧情'],
    'SDDE':  ['SOD', '企划'],
    'SDMU':  ['SOD', '企划'],
    'SDJS':  ['SOD', '素人'],
    # kawaii*
    'CAWD':  ['kawaii', '美少女'],
    'KAWD':  ['kawaii', '美少女'],
    # FALENO
    'FSDSS': ['FALENO', '美少女'],
    # 本中
    'HMN':   ['本中', '企划'],
    'HND':   ['本中', '企划'],
    # 其他厂商
    'ABF':   ['写真', '美体'],
    'ABP':   ['PRESTIGE', '美少女'],
    'ABW':   ['PRESTIGE', '美少女'],
    'EBWH':  ['E-BODY', '巨乳'],
    'ROE':   ['Madonna', '熟女'],
    'ROYD':  ['ROYAL', '美少女'],
    'DLDSS': ['DAHLIA', '美少女'],
    'JUFE':  ['Fitch', '巨乳'],
    'WAAA':  ['WANZ', '硬核'],
    'WANZ':  ['WANZ', '硬核'],
    'PRED':  ['PRESTIGE', '美少女'],
    'ADN':   ['ATTACKERS', '剧情'],
    'RBK':   ['ATTACKERS', '剧情'],
    'MEYD':  ['溜池', '人妻'],
    # 无码
    'FC2':   ['无码', '素人'],
    'CARIB': ['无码', '加勒比'],
    '1PONDO':['无码', '一本道'],
    'HEYZO': ['无码'],
    # 其他
    '259LUXU': ['素人', '高画质'],
    'BLK':    ['kira☆kira', '辣妹'],
    'EBOD':   ['E-BODY', '巨乳'],
    'SAME':   ['ATTACKERS', '剧情'],
    'RBD':    ['ATTACKERS', '剧情'],
    'FCDSS':  ['FALENO', '美少女'],
    'SSPD':   ['ATTACKERS', '剧情'],
    'ATID':   ['ATTACKERS', '剧情'],
    'DASD':   ['痴女', '剧情'],
    'REBD':   ['写真', '美体'],
    'TEK':    ['写真', '偶像'],
    'MUDR':   ['MOODYZ', '漫改'],
    'OFJE':   ['S1', '合集'],
    'MTALL':  ['巨乳', '合集'],
    'CEAD':   ['剧情', '合集'],
    'FNS':    ['素人', '企划'],
    'MMTA':   ['素人', '企划'],
    'HYPN':   ['催眠', '企划'],
    'ION':    ['素人', '美少女'],
    'RKI':    ['剧情', '硬核'],
    'MIRD':   ['MOODYZ', '巨乳'],
    'WO':     ['素人', '企划'],
    'CWPBD':  ['无码', '合集'],
    'SMBD':   ['无码', '合集'],
    'STAR':   ['SOD', '企划'],
    'PGD':    ['PRESTIGE', '美少女'],
    'BF':     ['剧情', '美少女'],
    'SABA':   ['素人', '企划'],
    'PFES':   ['素人', '企划'],
    'HSODA':  ['SOD', '剧情'],
    'HODV':   ['h.m.p', '美少女'],
    'NHDTB':  ['企划', '剧情'],
    'SV':     ['写真', '美体'],
    'LUXU':   ['素人', '高画质'],
    'MIAB':   ['MOODYZ', '美少女'],
    'BDA':    ['企划', '剧情'],
    'NNPJ':   ['企划', '素人'],
    'MBF':    ['美少女', '写真'],
    'GENM':   ['企划', '素人'],
    'SHKD':   ['ATTACKERS', '剧情'],
    'DOM':    ['企划', '素人'],
    'DSVR':   ['企划', '合集'],
    'MIUM':   ['企划', '素人'],
    'USBA':   ['写真', '美体'],
    'MKMP':   ['企划', '美少女'],
    'DVAJ':   ['企划', '剧情'],
    'TSDS':   ['合集', '素人'],
    'AVOP':   ['合集', '企划'],
}


def extract_code_prefix(movie_name: str) -> str | None:
    """从影片名提取 JAV 番号前缀。

    示例:
        SONE-912       → SONE
        ssis-280       → SSIS
        EBWH-063CX     → EBWH
        DASD623        → DASD
        carib-120614-753 → CARIB
        FC2-PPV-123456 → FC2
        259LUXU-123    → 259LUXU
    """
    if not movie_name:
        return None

    name = movie_name.strip()

    # 移除括号后缀和常见标签
    name = re.sub(r'[（(][^)）]*[)）]', '', name)
    name = re.sub(r'\[.*?\]', '', name)
    name = re.sub(r'(-UC|-HD|-C)(\b|$)', '', name, flags=re.IGNORECASE)
    name = re.sub(r'(QQ4K\.CC|\.(?:com|cc|net|xyz))', '', name, flags=re.IGNORECASE)
    name = name.strip()

    # 检测嵌入在名字中的 carib/1pondo/HEYZO
    for keyword in ('CARIB', '1PONDO', 'HEYZO'):
        m = re.search(rf'(?:^|-)({keyword})(?:-|$)', name, re.IGNORECASE)
        if m:
            return m.group(1).upper()

    # FC2 / FC 特殊处理
    m = re.match(r'^(FC2|FC)', name, re.IGNORECASE)
    if m:
        if m.group(1).upper() == 'FC':
            if re.match(r'^FC[-.]?\d', name, re.IGNORECASE):
                return 'FC2'
        else:
            return 'FC2'

    # 字母前缀 + 数字 + 连字符 (e.g. "DASD623" → "DASD")
    m = re.match(r'^([A-Za-z]+)\d*-', name)
    if m:
        return m.group(1).upper()

    # 字母数字前缀 + 连字符 (e.g. "259LUXU-123")
    m = re.match(r'^([A-Za-z\d]+)-', name)
    if m:
        return m.group(1).upper()

    # 无连字符 (e.g. "DASD623")
    m = re.match(r'^([A-Za-z]+)(\d+)', name)
    if m:
        return m.group(1).upper()

    # 回退：第一个字母数字 token
    m = re.match(r'^([A-Za-z\d]+)', name)
    if m:
        token = m.group(1).upper()
        if len(token) >= 2 and not token.isdigit():
            return token

    return None


def tag_movie_by_code(movie_name: str, existing_tags: str = '') -> list[str]:
    """根据番号前缀生成新标签，返回需要添加的标签列表。"""
    prefix = extract_code_prefix(movie_name)
    if not prefix:
        return []

    new_tags = CODE_PREFIX_MAP.get(prefix)
    if not new_tags:
        return []

    existing = set(t.strip() for t in existing_tags.split(',') if t.strip())
    return [t for t in new_tags if t not in existing]
