"""JSON 配置加载/验证/持久化 — 从 movieTool 移植，适配多资源类型。"""

import json
import os
import shutil


class ConfigManager:
    DEFAULT_CONFIG = {
        'path_config': {
            'excel_dir': './',
            'backup_dir': './backups',
            'book_dirs': [],
            'image_dirs': [],
            'movie_dirs': [],
        },
        'tag_config': {
            'delimiter': ',',
            'allow_custom': True,
        },
        'backup_config': {
            'backup_frequency': 'every_operation',
            'backup_retention': 10,
        },
        'log_config': {
            'log_path': './logs',
            'log_level': 'info',
            'log_retention_days': 30,
        },
    }

    def __init__(self, config_path='config.json'):
        self.config_path = config_path
        self.config = {}
        self.load_config()
        self.validate_config()
        self.ensure_paths()

    def load_config(self):
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as handle:
                    self.config = json.load(handle)
            except (ValueError, OSError):
                bak = self.config_path + '.bak'
                shutil.copy2(self.config_path, bak)
                self.config = self.DEFAULT_CONFIG.copy()
                self.save_config()
        else:
            self.config = self.DEFAULT_CONFIG.copy()
            self.save_config()

    def save_config(self):
        with open(self.config_path, 'w', encoding='utf-8') as handle:
            json.dump(self.config, handle, ensure_ascii=False, indent=2)

    def get(self, key, default=None):
        return self.config.get(key, default)

    def get_path_config(self):
        return self.config.get('path_config', {})

    def update_config(self, section, key, value):
        if section in self.config and isinstance(self.config[section], dict):
            self.config[section][key] = value
            self.save_config()
            return True
        return False

    def validate_config(self):
        for section in ('path_config', 'tag_config', 'backup_config', 'log_config'):
            if section not in self.config:
                self.config[section] = self.DEFAULT_CONFIG[section].copy()

        path_config = self.config['path_config']
        defaults = self.DEFAULT_CONFIG['path_config']
        for key, value in defaults.items():
            if key not in path_config:
                path_config[key] = value

        backup_config = self.config['backup_config']
        if backup_config.get('backup_frequency') not in ('every_operation', 'daily', 'weekly'):
            backup_config['backup_frequency'] = self.DEFAULT_CONFIG['backup_config']['backup_frequency']
        if not isinstance(backup_config.get('backup_retention'), int):
            backup_config['backup_retention'] = self.DEFAULT_CONFIG['backup_config']['backup_retention']

        log_config = self.config['log_config']
        if log_config.get('log_level') not in ('debug', 'info', 'warning', 'error'):
            log_config['log_level'] = self.DEFAULT_CONFIG['log_config']['log_level']
        if not isinstance(log_config.get('log_retention_days'), int):
            log_config['log_retention_days'] = self.DEFAULT_CONFIG['log_config']['log_retention_days']

    def ensure_paths(self):
        path_config = self.config['path_config']
        for key in ('backup_dir',):
            value = self.expand_path(path_config.get(key))
            if value and not os.path.exists(value):
                os.makedirs(value, exist_ok=True)

        log_path = self.expand_path(self.config['log_config'].get('log_path'))
        if log_path and not os.path.exists(log_path):
            os.makedirs(log_path, exist_ok=True)
            self.config['log_config']['log_path'] = log_path

    @staticmethod
    def expand_path(path_value):
        if not path_value:
            return path_value
        expanded = os.path.expandvars(path_value)
        expanded = os.path.expanduser(expanded)
        return os.path.abspath(expanded)
