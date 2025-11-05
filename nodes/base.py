"""节点基类

所有节点的抽象基类
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class BaseNode(ABC):
    """节点基类

    所有具体节点类型都必须继承此类并实现 execute 方法
    """

    def __init__(self, id: str, name: str, config: Dict[str, Any]):
        """初始化节点

        Args:
            id: 节点唯一标识
            name: 节点名称
            config: 节点配置字典
        """
        self.id = id
        self.name = name
        self.config = config
        self.type = self.__class__.__name__.replace('Node', '')

    @abstractmethod
    def execute(self, context, **kwargs) -> Dict[str, Any]:
        """执行节点逻辑

        Args:
            context: WorkflowContext 上下文对象
            **kwargs: 额外的执行参数

        Returns:
            节点执行结果字典

        Raises:
            NotImplementedError: 子类必须实现此方法
        """
        raise NotImplementedError(f"{self.__class__.__name__} must implement execute()")

    def _resolve_template(self, template: str, context) -> str:
        """解析模板中的变量引用

        Args:
            template: 包含变量引用的模板字符串
            context: WorkflowContext 上下文对象

        Returns:
            解析后的字符串
        """
        if not template:
            return ""
        return context.resolve_reference_recursive(template)

    def _get_input_params(self, context) -> Dict[str, Any]:
        """获取并解析输入参数

        Args:
            context: WorkflowContext 上下文对象

        Returns:
            解析后的输入参数字典
        """
        input_params = self.config.get('inputParams', [])
        result = {}

        for param in input_params:
            key = param.get('key')
            value_from = param.get('valueFrom', 'input')

            if value_from == 'refer':
                # 从其他节点引用
                value = param.get('value', '')
                result[key] = self._resolve_template(value, context)
            else:
                # 直接输入
                result[key] = param.get('value', '')

        return result

    def _save_outputs(self, context, outputs: Dict[str, Any]) -> None:
        """保存输出到上下文

        Args:
            context: WorkflowContext 上下文对象
            outputs: 输出数据字典
        """
        for key, value in outputs.items():
            context.set_value(self.id, key, value)

    def validate_config(self) -> bool:
        """验证节点配置是否合法

        Returns:
            是否合法
        """
        # 子类可以重写此方法进行自定义验证
        return True

    def __repr__(self) -> str:
        """字符串表示"""
        return f"{self.__class__.__name__}(id={self.id}, name={self.name})"

    def __str__(self) -> str:
        """友好的字符串表示"""
        return f"{self.name} ({self.type})"
