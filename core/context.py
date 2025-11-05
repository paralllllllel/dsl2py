"""工作流上下文管理器

负责存储和解析节点之间的数据传递
"""

import re
from typing import Any, Dict, Optional


class WorkflowContext:
    """工作流上下文管理器

    用于存储所有节点的输出结果，并支持变量引用解析
    """

    def __init__(self):
        """初始化上下文"""
        self._data: Dict[str, Dict[str, Any]] = {}  # {node_id: {field: value}}
        self._system_vars: Dict[str, Any] = {
            'historyList': []  # 对话历史
        }
        self._end_results: Dict[str, Dict[str, Any]] = {}  # 记录实际执行的 End 节点输出
        self._last_end_id: Optional[str] = None

    def set_value(self, node_id: str, field: str, value: Any) -> None:
        """存储节点输出值

        Args:
            node_id: 节点ID
            field: 字段名
            value: 值
        """
        if node_id not in self._data:
            self._data[node_id] = {}
        self._data[node_id][field] = value

    def get_value(self, node_id: str, field: str) -> Optional[Any]:
        """获取节点输出值

        Args:
            node_id: 节点ID
            field: 字段名

        Returns:
            字段值，如果不存在返回 None
        """
        return self._data.get(node_id, {}).get(field)

    def get_node_output(self, node_id: str) -> Dict[str, Any]:
        """获取节点的所有输出

        Args:
            node_id: 节点ID

        Returns:
            节点输出字典
        """
        return self._data.get(node_id, {})

    def has_node_output(self, node_id: str) -> bool:
        """检查节点是否已执行并有输出

        Args:
            node_id: 节点ID

        Returns:
            是否有输出
        """
        return node_id in self._data

    def set_system_var(self, key: str, value: Any) -> None:
        """设置系统变量

        Args:
            key: 变量名
            value: 值
        """
        self._system_vars[key] = value

    def get_system_var(self, key: str) -> Optional[Any]:
        """获取系统变量

        Args:
            key: 变量名

        Returns:
            变量值
        """
        return self._system_vars.get(key)

    def resolve_reference(self, template: str) -> str:
        """解析模板中的变量引用

        支持的格式:
        - ${node_id.field} - 节点输出引用
        - ${sys.variable} - 系统变量引用

        Args:
            template: 包含变量引用的模板字符串

        Returns:
            解析后的字符串
        """
        if not isinstance(template, str):
            return template

        pattern = r'\$\{([^}]+)\}'

        def replacer(match):
            ref = match.group(1)  # 例如: Start_bYxoRU.imageurl 或 sys.historyList

            # 处理系统变量
            if ref.startswith('sys.'):
                var_name = ref[4:]  # 去掉 'sys.'
                value = self.get_system_var(var_name)
                if value is not None:
                    return str(value)
                return match.group(0)  # 保持原样

            # 处理节点输出引用
            parts = ref.split('.', 1)
            if len(parts) < 2:
                return match.group(0)  # 无法解析，保持原样

            node_id = parts[0]
            field = parts[1]

            value = self.get_value(node_id, field)
            if value is not None:
                return str(value)

            # 检查节点是否存在（是否已执行）
            if self.has_node_output(node_id):
                # 节点已执行，但字段不存在，保持原样
                return match.group(0)
            else:
                # 节点未执行（可能是分支未选中），返回空字符串
                return ''

        return re.sub(pattern, replacer, template)

    def resolve_reference_recursive(self, template: str, max_depth: int = 10) -> str:
        """递归解析变量引用，支持嵌套引用

        Args:
            template: 包含变量引用的模板字符串
            max_depth: 最大递归深度，防止循环引用

        Returns:
            解析后的字符串
        """
        if not isinstance(template, str):
            return template

        for _ in range(max_depth):
            resolved = self.resolve_reference(template)
            if resolved == template:  # 没有新的替换
                break
            template = resolved

        return template

    def record_end_result(self, node_id: str, result: Dict[str, Any]) -> None:
        """记录 End 节点的执行结果"""
        self._end_results[node_id] = dict(result)
        self._last_end_id = node_id

    def get_end_results(self) -> Dict[str, Dict[str, Any]]:
        """获取所有已记录的 End 节点结果"""
        return dict(self._end_results)

    def get_last_end_id(self) -> Optional[str]:
        """获取最后执行的 End 节点 ID"""
        return self._last_end_id

    def resolve_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """递归解析字典中的所有变量引用

        Args:
            data: 包含变量引用的字典

        Returns:
            解析后的字典
        """
        result = {}
        for key, value in data.items():
            if isinstance(value, str):
                result[key] = self.resolve_reference_recursive(value)
            elif isinstance(value, dict):
                result[key] = self.resolve_dict(value)
            elif isinstance(value, list):
                result[key] = [
                    self.resolve_reference_recursive(item) if isinstance(item, str) else item
                    for item in value
                ]
            else:
                result[key] = value
        return result

    def clear(self) -> None:
        """清空所有数据（用于测试或重新执行）"""
        self._data.clear()
        self._system_vars['historyList'] = []
        self._end_results.clear()
        self._last_end_id = None

    def __repr__(self) -> str:
        """字符串表示"""
        return f"WorkflowContext(nodes={len(self._data)}, data={self._data})"
