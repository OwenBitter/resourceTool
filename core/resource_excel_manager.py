"""泛化版 Excel CRUD — 从 movieTool 移植并适配多资源类型。

核心改动：HEADERS 和 HEADER_LABELS 改为构造参数，不再硬编码。
"""

import hashlib
import os
import shutil
import threading
from datetime import datetime

from openpyxl import Workbook, load_workbook


class ResourceExcelManager:
    """支持任意资源类型的泛化 Excel 管理器。

    用法:
        book_excel = ResourceExcelManager(
            excel_path='./图书管理.xlsx',
            headers=['book_id', 'title', 'author', ...],
            header_labels={'book_id': '编号', 'title': '书名', ...},
            logger=logger,
            path_resolver=resolve_path_fn,  # 可选：统一路径格式转换（WSL ↔ Windows）
        )

    注意事项:
        - `delete_record()` 会自动 `save()` 持久化到文件
        - 传入 `path_resolver` 后，所有 `_row_to_record()` 读取的 `file_path`
          字段会自动进行路径格式转换
    """

    def __init__(self, excel_path, headers, header_labels, logger=None, id_field='book_id', path_resolver=None):
        self.excel_path = os.path.abspath(excel_path)
        self.headers = headers
        self.header_labels = header_labels
        self.logger = logger
        self.id_field = id_field
        self.path_resolver = path_resolver  # optional: fn(path)->path 用于统一路径格式转换
        self._label_to_key = {}
        self._lock = threading.RLock()  # 保护所有 Excel I/O 操作

        if not os.path.exists(self.excel_path):
            self.init_excel()
        self.load_workbook()

    def load_workbook(self):
        with self._lock:
            self.wb = load_workbook(self.excel_path)
            self.sheet = self.wb.active
            self._build_label_mapping()
            self._build_row_index()

    def _build_label_mapping(self):
        """将 Excel 标题行（中文标签）映射回内部英文键。"""
        self._label_to_key = {}
        header_row = [cell.value for cell in self.sheet[1]]
        for idx, label in enumerate(header_row):
            if label is None:
                continue
            for key, cn_label in self.header_labels.items():
                if cn_label == str(label).strip():
                    self._label_to_key[idx] = key
                    break
            else:
                if str(label).strip() in self.headers:
                    self._label_to_key[idx] = str(label).strip()

    def save(self):
        with self._lock:
            self.wb.save(self.excel_path)

    def init_excel(self):
        with self._lock:
            workbook = Workbook()
            sheet = workbook.active
            chinese_headers = [self.header_labels[h] for h in self.headers]
            sheet.append(chinese_headers)
            parent = os.path.dirname(self.excel_path)
            if parent and not os.path.exists(parent):
                os.makedirs(parent, exist_ok=True)
            workbook.save(self.excel_path)
            if self.logger:
                self.logger.info(f'创建 Excel 文件：{self.excel_path}')

    def backup_excel(self, backup_dir):
        with self._lock:
            if not backup_dir:
                raise ValueError('需要提供备份目录。')
            backup_dir = os.path.abspath(backup_dir)
            os.makedirs(backup_dir, exist_ok=True)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = os.path.basename(self.excel_path)
            target = os.path.join(backup_dir, f'{timestamp}_{filename}')
            shutil.copy2(self.excel_path, target)
            if self.logger:
                self.logger.info(f'备份 Excel 到：{target}')
            return target

    def generate_id(self, file_path: str) -> str:
        """使用 SHA-1 哈希生成 12 字符 ID。"""
        digest = hashlib.sha1(file_path.encode('utf-8')).hexdigest()
        return digest[:12].upper()

    @staticmethod
    def _normalize(value):
        if value is None:
            return ''
        return str(value).strip()

    def _get_column_index(self, key):
        return self.headers.index(key)

    def _row_to_record(self, values):
        """将行单元格值转换为 {key: value} 字典。"""
        record = {}
        for col_idx, value in enumerate(values):
            key = self._label_to_key.get(col_idx)
            if key:
                record[key] = self._normalize(value)
        for key in self.headers:
            if key not in record:
                record[key] = ''
        # 统一路径格式转换（如 WSL /mnt/e/... → Windows E:\...）
        if self.path_resolver and 'file_path' in record and record['file_path']:
            record['file_path'] = self.path_resolver(record['file_path'])
        return record

    def find_row_by_path(self, file_path):
        with self._lock:
            file_path = os.path.abspath(file_path)
            fp_idx = self._get_column_index('file_path')
            for row in self.sheet.iter_rows(min_row=2):
                cell_path = self._normalize(row[fp_idx].value)
                if os.path.abspath(cell_path) == file_path:
                    return row
            return None

    def _build_row_index(self):
        """构建 O(1) 查找：id → 基于 1 的行号。"""
        self._row_index: dict[str, int] = {}
        id_idx = self._get_column_index(self.id_field)
        for row in self.sheet.iter_rows(min_row=2):
            rid = self._normalize(row[id_idx].value)
            if rid:
                self._row_index[rid] = row[0].row

    def _invalidate_row_index(self):
        self._build_row_index()

    def find_row_by_id(self, resource_id):
        with self._lock:
            row_num = self._row_index.get(resource_id)
            if row_num is None:
                return None
            return self.sheet[row_num]

    def delete_record(self, resource_id):
        """按 ID 删除一行并保存到文件。返回 True 表示已删除。"""
        with self._lock:
            row_num = self._row_index.get(resource_id)
            if row_num is None:
                return False
            self.sheet.delete_rows(row_num)
            self._invalidate_row_index()
            self.save()
            return True

    def get_all_records(self):
        """返回所有记录的字典列表。"""
        with self._lock:
            records = []
            for row in self.sheet.iter_rows(min_row=2, values_only=True):
                if not any(row):
                    continue
                records.append(self._row_to_record(row))
            return records

    def get_filtered_records(self, field_name, field_value):
        with self._lock:
            if field_name not in self.headers:
                return []
            col_idx = self._get_column_index(field_name)
            results = []
            for row in self.sheet.iter_rows(min_row=2, values_only=True):
                value = row[col_idx]
                if value is not None and str(value).strip() == str(field_value).strip():
                    results.append(self._row_to_record(row))
            return results

    def _get_file_mod_time(self, file_path):
        try:
            if os.path.exists(file_path):
                mtime = os.path.getmtime(file_path)
                return datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M:%S')
        except OSError:
            pass
        return datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    def add_or_update_record(self, record_info, save=True):
        """添加或更新一条记录。基于 file_path 去重。"""
        with self._lock:
            file_path = os.path.abspath(record_info.get('file_path', ''))
            if not file_path:
                raise ValueError('record_info 必须包含 file_path。')

            row = self.find_row_by_path(file_path)
            data = {key: self._normalize(record_info.get(key, '')) for key in self.headers}
            data['file_path'] = file_path

            # 自动生成 ID
            id_field = self.id_field
            if not data.get(id_field):
                data[id_field] = self.generate_id(file_path)

            # 自动填充添加时间
            if 'added_at' in self.headers and not data.get('added_at'):
                data['added_at'] = self._get_file_mod_time(file_path)

            if row:
                for key in self.headers:
                    if data[key]:
                        col_idx = self._get_column_index(key)
                        row[col_idx].value = data[key]
                if save:
                    self.save()
                return 'updated'

            sheet_row = [data.get(key, '') for key in self.headers]
            self.sheet.append(sheet_row)
            if save:
                self._invalidate_row_index()
                self.save()
            else:
                self._row_index[data[id_field]] = self.sheet.max_row
            return 'added'

    def update_record(self, resource_id, update_data):
        """按 ID 更新记录的指定字段。"""
        with self._lock:
            row = self.find_row_by_id(resource_id)
            if not row:
                return False
            for key, value in update_data.items():
                if key in self.headers:
                    col_idx = self._get_column_index(key)
                    row[col_idx].value = self._normalize(value)
            self.save()
            return True
