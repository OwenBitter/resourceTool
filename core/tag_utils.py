"""共享标签操作工具。从 movieTool 移植。"""


def merge_tags(existing_str, add_tags=None, remove_tags=None):
    """合并标签：现有逗号分隔字符串 + 添加列表 - 移除列表。"""
    current = set(t.strip() for t in existing_str.split(',') if t.strip())
    if add_tags:
        current.update(t.strip() for t in add_tags if t.strip())
    if remove_tags:
        current.difference_update(t.strip() for t in remove_tags if t.strip())
    return ','.join(sorted(current))
