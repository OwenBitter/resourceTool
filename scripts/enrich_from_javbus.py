#!/usr/bin/env python3
"""Batch enrich movie data from javbus.com — release dates, genre tags, cover images.

适配 resourceTool 版本。使用 core.javbus_fetcher 和 web.shared。

Usage:
    cd /mnt/e/tools/_dev/resourceTool
    python3 scripts/enrich_from_javbus.py          # dry-run: preview only
    python3 scripts/enrich_from_javbus.py --apply   # write to Excel + download covers
"""

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.javbus_fetcher import search, get_detail, download_cover, translate_tag, is_actress_tag, extract_code
from web.shared import get_excel, invalidate_excel_cache, _load_config
from web.server_state import invalidate_state


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Batch enrich movies from javbus.com")
    parser.add_argument("--apply", action="store_true", help="Write to Excel and download covers")
    parser.add_argument("--delay", type=float, default=0.8, help="Delay between requests (seconds)")
    parser.add_argument("--limit", type=int, default=0, help="Limit to N movies (0=all)")
    args = parser.parse_args()

    # Load config for covers dir
    config = _load_config()
    cover_dir = config.get('path_config', {}).get('movie_covers_dir', './covers')
    os.makedirs(cover_dir, exist_ok=True)

    excel = get_excel('movies')
    records = excel.get_all_records()
    if args.limit:
        records = records[:args.limit]

    # Build code → record map
    todos = []
    for r in records:
        name = r.get('movie_name', '') or r.get('file_name', '')
        code = extract_code(name)
        if code:
            todos.append((code, r))

    total = len(todos)
    print(f"📊 {total} 部影片可查询 javbus")
    print(f"📁 封面目录: {cover_dir}")
    print()

    # Stats
    dates_added = 0
    tags_added = 0
    covers_downloaded = 0
    not_found = 0
    errors = 0
    total_new_tags: dict[str, int] = {}

    date_col = excel._get_column_index('release_year')
    tags_col = excel._get_column_index('tags')

    for i, (code, record) in enumerate(todos):
        row = excel.find_row_by_id(record['movie_id'])
        if not row:
            continue

        if (i + 1) % 20 == 0:
            print(f"  ... {i + 1}/{total}  (日期+{dates_added}  标签+{tags_added}  封面+{covers_downloaded})")

        try:
            results = search(code)
            if not results:
                not_found += 1
                continue

            movie = get_detail(results[0].detail_url, code)

            if not args.apply:
                if movie.release_date and not record.get('release_year', '').strip():
                    dates_added += 1
                    print(f"  {code}: 日期 {movie.release_date}")
                if movie.genres:
                    existing = set(t.strip() for t in record.get('tags', '').split(',') if t.strip())
                    actress_names = set(movie.actresses)
                    new = []
                    for g in movie.genres:
                        translated = translate_tag(g)
                        if translated == g:
                            continue  # skip untranslatable
                        if translated in existing:
                            continue  # skip duplicates
                        if is_actress_tag(translated, list(actress_names)):
                            continue  # skip actress names
                        new.append(translated)
                    if new:
                        tags_added += len(new)
                        for g in new:
                            total_new_tags[g] = total_new_tags.get(g, 0) + 1
                        print(f"  {code}: +标签 {', '.join(new[:8])}")
                continue

            # === Apply mode ===
            changed = False

            # 1. Release date
            if movie.release_date:
                year = movie.release_date[:4]
                existing_year = (row[date_col].value or '').strip()
                if not existing_year or existing_year == '0':
                    row[date_col].value = year
                    dates_added += 1
                    changed = True

            # 2. Genre tags (translated, no actresses, no duplicates)
            existing_tags = set(t.strip() for t in (row[tags_col].value or '').split(',') if t.strip())
            actress_names = set(movie.actresses)
            new_tags = []
            for g in movie.genres:
                translated = translate_tag(g)
                if translated == g:
                    continue
                if translated in existing_tags:
                    continue
                if is_actress_tag(translated, list(actress_names)):
                    continue
                new_tags.append(translated)
                total_new_tags[translated] = total_new_tags.get(translated, 0) + 1

            if new_tags:
                merged = ','.join(sorted(existing_tags | set(new_tags)))
                row[tags_col].value = merged
                tags_added += len(new_tags)
                changed = True

            # 3. Cover image
            cover_path = os.path.join(cover_dir, f"{code}.jpg")
            if not os.path.exists(cover_path):
                try:
                    download_cover(movie.cover_url, cover_dir, f"{code}.jpg",
                                   referer=movie.detail_url)
                    covers_downloaded += 1
                except Exception:
                    pass

            if changed or (i + 1) % 20 == 0:
                excel.save()

            time.sleep(args.delay)

        except Exception as e:
            errors += 1
            if errors <= 5:
                print(f"  ⚠️ {code}: {e}")

    excel.save()
    invalidate_excel_cache('movies')
    invalidate_state('movies')

    print(f"\n{'='*50}")
    print(f"✅ {'已应用' if args.apply else '预览'}完成!")
    print(f"  查询: {total}")
    print(f"  未找到: {not_found}")
    print(f"  新增日期: {dates_added}")
    print(f"  新增标签: {tags_added}  ({len(total_new_tags)} 种)")
    print(f"  下载封面: {covers_downloaded}")
    if errors:
        print(f"  错误: {errors}")

    if total_new_tags:
        print(f"\n新标签分布:")
        for tag, cnt in sorted(total_new_tags.items(), key=lambda x: -x[1])[:30]:
            print(f"  {tag:20s} {cnt}")

    if not args.apply:
        print(f"\n💡 使用 --apply 实际写入 Excel 和下载封面")


if __name__ == '__main__':
    main()
