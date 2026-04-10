"""VariableHandle 节点

变量处理节点，支持模板渲染和 JSON 转换
"""

from typing import Dict, Any
import logging
import json
from .base import BaseNode
from backend.core.registry import NodeRegistry

logger = logging.getLogger(__name__)


@NodeRegistry.register('VariableHandle')
class VariableHandleNode(BaseNode):
    """VariableHandle 节点

    处理变量转换、模板渲染和分组策略
    """

    def execute(self, context, **kwargs) -> Dict[str, Any]:
        """执行 VariableHandle 节点

        Args:
            context: WorkflowContext 上下文对象

        Returns:
            处理后的结果
        """
        logger.info(f"[{self.id}] VariableHandle node executing")

        node_param = self.config.get('nodeParam', {})
        handle_type = node_param.get('type') or node_param.get('mode', 'template')

        if handle_type == 'template':
            result = self._handle_template(node_param, context)
        elif handle_type == 'json':
            result = self._handle_json(node_param, context)
        else:
            logger.warning(f"[{self.id}] Unknown handle type: {handle_type}")
            result = {}

        # 保存结果到上下文
        context.set_value(self.id, 'result', result.get('result', ''))

        logger.info(f"[{self.id}] VariableHandle node completed")
        return result

    def _handle_template(self, node_param: Dict[str, Any], context) -> Dict[str, Any]:
        """处理模板类型

        Args:
            node_param: 节点参数
            context: 上下文对象

        Returns:
            处理结果
        """
        template_content = node_param.get('templateContent') or node_param.get('template', '')
        groups = node_param.get('groups', [])
        group_strategy = node_param.get('groupStrategy') or node_param.get('group_strategy', 'firstNotNull')

        # 如果有模板内容，直接渲染
        if template_content:
            result = self._resolve_template(template_content, context)
            logger.debug(f"[{self.id}] Template result: {result}")
            return {'result': result}

        # 如果有分组，应用分组策略
        if groups:
            result = self._apply_group_strategy(groups, group_strategy, context)
            logger.debug(f"[{self.id}] Group strategy result: {result}")
            return {'result': result}

        return {'result': ''}

    def _handle_json(self, node_param: Dict[str, Any], context) -> Dict[str, Any]:
        """处理 JSON 类型

        Args:
            node_param: 节点参数
            context: 上下文对象

        Returns:
            处理结果
        """
        json_params = node_param.get('jsonParams') or node_param.get('json_params', [])
        result = {}

        for param in json_params:
            key = param.get('key')
            value = param.get('value', '')
            value_from = param.get('valueFrom', 'input')

            if value_from == 'refer':
                result[key] = self._resolve_template(value, context)
            else:
                result[key] = value

        logger.debug(f"[{self.id}] JSON result: {result}")
        return {'result': json.dumps(result, ensure_ascii=False)}

    def _apply_group_strategy(
        self,
        groups: list,
        strategy: str,
        context
    ) -> str:
        """应用分组策略

        Args:
            groups: 分组列表
            strategy: 策略名称
            context: 上下文对象

        Returns:
            策略应用结果
        """
        if strategy == 'firstNotNull':
            # 返回第一个非空值
            for group in groups:
                variables = group.get('variables', [])
                for var in variables:
                    value_from = var.get('valueFrom', 'input')
                    if value_from == 'refer':
                        var_type = var.get('type', 'String')
                        var_id = var.get('id')
                        # 这里需要根据实际引用获取值
                        # 简化处理：直接返回 group 的输出类型默认值
                        pass

                # 简化处理：返回第一个组
                output_type = group.get('outputType', 'String')
                return self._get_default_value(output_type)

        return ''

    def _get_default_value(self, output_type: str) -> str:
        """获取类型的默认值

        Args:
            output_type: 输出类型

        Returns:
            默认值
        """
        if output_type == 'Number':
            return '0'
        elif output_type == 'Boolean':
            return 'false'
        else:
            return ''
