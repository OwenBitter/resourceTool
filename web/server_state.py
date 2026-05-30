"""Flask API 的内存缓存 — 减少每个请求的 Excel 读取。

从 movieTool 移植，适配多资源类型。
"""

import time
from dataclasses import dataclass, field


@dataclass
class ResourceServerState:
    """缓存单个资源类型的聚合数据，仅在脏时重建。"""

    stats_cache: dict = field(default_factory=dict)
    tags_usage: dict = field(default_factory=dict)

    _dirty: bool = True
    _dirty_at: float = 0.0

    def invalidate(self):
        self._dirty = True
        self._dirty_at = time.time()

    def ensure_fresh(self, excel):
        if not self._dirty:
            return

        records = excel.get_all_records()

        # - 基本统计
        total = len(records)
        tagged = sum(1 for r in records if r.get('tags', '').strip())

        self.stats_cache = {
            'total': total,
            'tagged': tagged,
        }

        # - 标签使用计数
        self.tags_usage = {}
        for r in records:
            tags_str = r.get('tags', '')
            if tags_str:
                for t in tags_str.split(','):
                    t = t.strip()
                    if t:
                        self.tags_usage[t] = self.tags_usage.get(t, 0) + 1

        self._dirty = False


class ServerStateManager:
    """管理所有资源类型的 ServerState。"""

    def __init__(self):
        self._states = {}

    def get_state(self, resource_type: str) -> ResourceServerState:
        if resource_type not in self._states:
            self._states[resource_type] = ResourceServerState()
        return self._states[resource_type]

    def invalidate(self, resource_type: str = None):
        if resource_type:
            state = self._states.get(resource_type)
            if state:
                state.invalidate()
        else:
            for state in self._states.values():
                state.invalidate()


# 模块级单例
_state_manager = ServerStateManager()


def get_state(resource_type: str = None) -> ResourceServerState:
    if resource_type:
        return _state_manager.get_state(resource_type)
    return _state_manager.get_state('books')


def invalidate_state(resource_type: str = None):
    _state_manager.invalidate(resource_type)
