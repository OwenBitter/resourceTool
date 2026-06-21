#!/usr/bin/env python3
"""修复 Excel 中不完整的书名 — 对 title 明显比 file_name 短的记录重新解析。"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from core.resource_excel_manager import ResourceExcelManager
from web.shared import RESOURCE_TYPES
from books.filename_parser import clean_title


def main():
    excel_dir = os.path.abspath('.')
    type_def = RESOURCE_TYPES['books']
    excel = ResourceExcelManager(
        excel_path=os.path.join(excel_dir, '图书管理.xlsx'),
        headers=type_def['headers'],
        header_labels=type_def['header_labels'],
        id_field=type_def['id_field'],
    )

    records = excel.get_all_records()
    fixed = 0
    for r in records:
        old_title = (r.get('title', '') or '').strip()
        fname = (r.get('file_name', '') or '').strip()
        if not fname:
            continue

        # 解析文件名得到完整书名
        parsed = clean_title(fname)
        if not parsed or parsed == old_title:
            continue

        # 判断旧标题是否过短：
        # 1. 旧标题为空
        # 2. 旧标题 < 5 字但文件名明显更长，且旧标题只是文件名的一部分
        is_too_short = (
            not old_title
            or (len(old_title) < 5 and len(fname) > 10 and old_title in fname)
        )

        if is_too_short:
            excel.update_record(r['book_id'], {'title': parsed})
            print(f'  [{r["book_id"][:8]}] {old_title or "(空)"}  →  {parsed}')
            fixed += 1

    print(f'\n修复了 {fixed} 条记录')


if __name__ == '__main__':
    main()
