#!/usr/bin/env python3
"""检测重复影片（通过清洗后的番号进行分组）。

URL 前缀（xxx.com@）和质量后缀（-UC, -HD, -C）会被去除后再比较。
支持交互式去重：选择保留哪部，其余自动删除。

用法:
    cd /mnt/e/tools/_dev/resourceTool
    python3 scripts/detect_dupes.py                    # 仅预览
    python3 scripts/detect_dupes.py --interactive      # 交互式去重
"""

import argparse
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from web.shared import get_excel, invalidate_excel_cache
from web.server_state import invalidate_state


def extract_code(filename: str) -> str:
    """提取并清洗番号用于去重。

    去除 URL 前缀（xxx.com@）和质量后缀（-UC, -HD, -C）。
    """
    code = re.sub(r'^[a-zA-Z0-9.-]+\.(com|net|org|cn|cc|to)@', '', filename)
    code = re.sub(r'-(UC|HD|C|FHD|4K|SD|RAW)$', '', code, flags=re.IGNORECASE)
    code = re.sub(r'\.(mp4|mkv|avi|wmv|ts)$', '', code, flags=re.IGNORECASE)
    code = code.strip().rstrip('.- ').strip()
    return code


def main():
    parser = argparse.ArgumentParser(description='检测重复影片')
    parser.add_argument('--interactive', action='store_true',
                        help='交互模式：选择保留哪个重复项')
    args = parser.parse_args()

    excel = get_excel('movies')
    records = excel.get_all_records()

    # 按清洗后的番号分组
    code_map: dict[str, list[dict]] = {}
    for r in records:
        movie_name = r.get('movie_name', '') or r.get('file_name', '')
        code = extract_code(movie_name)
        if code:
            code_map.setdefault(code, []).append(r)

    dupes = {code: entries for code, entries in code_map.items() if len(entries) > 1}

    if not dupes:
        print("✅ 没有发现重复影片！")
        return

    print(f"🔍 发现 {len(dupes)} 组重复影片 (共 {sum(len(v) for v in dupes.values())} 部):\n")

    for code, entries in sorted(dupes.items()):
        print(f"  📼 {code} ({len(entries)} 部)")
        for e in entries:
            fname = e.get('file_name', '?')
            fsize = e.get('file_size', '?')
            fpath = e.get('file_path', '?')
            rating = e.get('rating', '0')
            dtime = e.get('downloaded_at', '?')
            print(f"     ├─ {fname}")
            print(f"     │  📦 {fsize}  ⭐ {rating}  🕐 {dtime}")
            print(f"     │  📁 {fpath}")
        print()

    if args.interactive and dupes:
        total_deleted = _interactive_dedup(dupes, excel)
        print(f"\n✅ 已删除 {total_deleted} 个重复记录。")
        invalidate_excel_cache('movies')
        invalidate_state('movies')


def _interactive_dedup(dupes: dict, excel) -> int:
    """交互模式：用户选择每组保留哪个。"""
    deleted = 0
    tag_col = excel._get_column_index('tags')
    for code, entries in sorted(dupes.items()):
        print(f"\n{'='*60}")
        print(f"📼 番号: {code} ({len(entries)} 个重复)")
        print(f"{'='*60}")
        for i, e in enumerate(entries, 1):
            fname = e.get('file_name', '?')
            fsize = e.get('file_size', '?')
            fpath = e.get('file_path', '?')
            rating = e.get('rating', '0')
            status = e.get('status', '?')
            tags = e.get('tags', '')
            print(f"  [{i}] {fname}")
            print(f"      大小: {fsize} | 评分: {rating} | 状态: {status}")
            if tags:
                print(f"      标签: {tags}")
            print(f"      路径: {fpath}")

        print(f"\n  保留哪个？输入编号 1-{len(entries)}，或 s=跳过: ", end='')
        try:
            choice = input().strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\n已取消。")
            break

        if choice == 's' or not choice:
            print("  ⏭ 已跳过。")
            continue

        try:
            keep_idx = int(choice) - 1
            if keep_idx < 0 or keep_idx >= len(entries):
                print("  ❌ 无效编号，已跳过。")
                continue
        except ValueError:
            print("  ❌ 无效输入，已跳过。")
            continue

        for i, e in enumerate(entries):
            if i == keep_idx:
                continue
            fp = e.get('file_path', '')
            mid = e.get('movie_id', '')
            if fp and os.path.exists(fp):
                try:
                    os.remove(fp)
                    print(f"  🗑 已删除文件: {os.path.basename(fp)}")
                except OSError as exc:
                    print(f"  ❌ 删除文件失败: {exc}")
            if mid:
                excel.delete_record(mid)
                deleted += 1

    excel.save()
    return deleted


if __name__ == '__main__':
    main()
