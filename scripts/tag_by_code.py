#!/usr/bin/env python3
"""自动打标签 — 根据番号前缀匹配厂商/类型标签。

基于 core/code_tagging.py 中的 CODE_PREFIX_MAP（80+ 映射规则）。

用法:
    cd e:/tools/_dev/resourceTool
    python scripts/tag_by_code.py              # 预览模式
    python scripts/tag_by_code.py --apply       # 写入 Excel
    python scripts/tag_by_code.py --apply --ids SSIS-280,IPX-123  # 指定影片
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.code_tagging import tag_movie_by_code, extract_code_prefix, CODE_PREFIX_MAP
from web.shared import get_excel, invalidate_excel_cache
from web.server_state import invalidate_state


def main():
    parser = argparse.ArgumentParser(description='根据番号前缀自动打标签')
    parser.add_argument('--apply', action='store_true', help='写入 Excel')
    parser.add_argument('--ids', type=str, default='',
                        help='指定 movie_id (逗号分隔)，不指定则处理全部')
    args = parser.parse_args()

    excel = get_excel('movies')
    records = excel.get_all_records()

    if args.ids:
        id_set = set(i.strip() for i in args.ids.split(','))
        records = [r for r in records if r.get('movie_id', '') in id_set]

    tag_col = excel._get_column_index('tags')
    matched = 0
    no_prefix = 0
    no_map = 0
    tag_counts: dict[str, int] = {}

    for r in records:
        movie_id = r.get('movie_id', '')
        movie_name = (r.get('movie_name', '') or
                      os.path.splitext(r.get('file_name', ''))[0])
        existing_tags = r.get('tags', '') or ''

        prefix = extract_code_prefix(movie_name)
        if not prefix:
            no_prefix += 1
            continue

        new_tags = tag_movie_by_code(movie_name, existing_tags)
        if not new_tags:
            no_map += 1
            continue

        matched += 1
        for t in new_tags:
            tag_counts[t] = tag_counts.get(t, 0) + 1

        if args.apply:
            row = excel.find_row_by_id(movie_id)
            if row:
                merged = ','.join(
                    sorted(set(
                        t.strip() for t in existing_tags.split(',') if t.strip()
                    ) | set(new_tags))
                )
                row[tag_col].value = merged

    if args.apply:
        excel.save()
        invalidate_excel_cache('movies')
        invalidate_state('movies')

    print(f'=== 番号标签分析 ===')
    print(f'总影片数:   {len(records)}')
    print(f'匹配成功:   {matched}')
    print(f'无番号前缀: {no_prefix}')
    print(f'未匹配映射: {no_map}')
    print()

    if tag_counts:
        print(f'标签分布:')
        for tag, cnt in sorted(tag_counts.items(), key=lambda x: -x[1]):
            print(f'  {tag:20s} {cnt}')

    print()
    if args.apply:
        print(f'✅ 已写入 Excel')
    else:
        print(f'💡 预览模式。使用 --apply 实际写入。')


if __name__ == '__main__':
    main()
