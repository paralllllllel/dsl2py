"""表达式解析器

辅助工具，用于解析和评估表达式
"""

import re
from typing import Any


class ExpressionResolver:
    """表达式解析器

    提供表达式解析和评估的辅助方法
    """

    @staticmethod
    def extract_references(text: str) -> list:
        """提取文本中的所有变量引用

        Args:
            text: 包含变量引用的文本

        Returns:
            引用列表，格式: ['node_id.field', ...]
        """
        pattern = r'\$\{([^}]+)\}'
        matches = re.findall(pattern, text)
        return matches

    @staticmethod
    def has_reference(text: str) -> bool:
        """检查文本是否包含变量引用

        Args:
            text: 文本

        Returns:
            是否包含引用
        """
        pattern = r'\$\{[^}]+\}'
        return re.search(pattern, text) is not None

    @staticmethod
    def format_value(value: Any, value_type: str = 'String') -> str:
        """格式化值为指定类型的字符串表示

        Args:
            value: 原始值
            value_type: 目标类型

        Returns:
            格式化后的字符串
        """
        if value is None:
            return ''

        if value_type == 'Number':
            try:
                return str(float(value))
            except:
                return '0'
        elif value_type == 'Boolean':
            return 'true' if value else 'false'
        else:
            return str(value)
