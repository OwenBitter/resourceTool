"""应用上下文 — 持有共享的 ConfigManager、Logger、多资源 Excel 管理器实例。"""


class AppContext:
    """共享的应用上下文，传递给 CLI 和 Web 组件。"""

    def __init__(self, config, logger, excel_managers: dict):
        self.config = config
        self.logger = logger
        self.excel_managers = excel_managers  # {'books': ResourceExcelManager, 'images': ..., 'movies': ...}

    def get_excel(self, resource_type: str):
        return self.excel_managers.get(resource_type)

    def maybe_backup(self, resource_type: str = None):
        """如果 backup_frequency 是 'every_operation'，备份 Excel。"""
        backup_config = self.config.get('backup_config', {})
        if backup_config.get('backup_frequency') == 'every_operation':
            backup_dir = self.config.get('path_config', {}).get('backup_dir')
            if backup_dir:
                if resource_type:
                    excel = self.excel_managers.get(resource_type)
                    if excel:
                        target = excel.backup_excel(backup_dir)
                        self.logger.info(f'已备份 {resource_type} Excel 到 {target}')
                        return target
                else:
                    targets = []
                    for rtype, excel in self.excel_managers.items():
                        target = excel.backup_excel(backup_dir)
                        targets.append(target)
                        self.logger.info(f'已备份 {rtype} Excel 到 {target}')
                    return targets
        return None
