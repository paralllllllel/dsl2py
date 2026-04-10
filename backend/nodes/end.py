"""End 节点

工作流的结束节点，负责格式化最终输出
"""

from typing import Dict, Any
import logging
from .base import BaseNode
from backend.core.registry import NodeRegistry

logger = logging.getLogger(__name__)


@NodeRegistry.register('End')
class EndNode(BaseNode):
    """End 节点

    格式化并返回工作流的最终结果
    """

    def execute(self, context, **kwargs) -> Dict[str, Any]:
        """执行 End 节点

        Args:
            context: WorkflowContext 上下文对象

        Returns:
            格式化后的最终结果
        """
        logger.info(f"[{self.id}] End node executing")

        node_param = self.config.get('nodeParam', {})
        output_type = self._get_output_type(node_param)

        # 处理文本模板输出
        if output_type == 'text':
            text_template = self._get_text_template(node_param)
            if text_template:
                result_text = self._resolve_template(text_template, context)
                # 保存结果到上下文
                context.set_value(self.id, 'result', result_text)
                context.set_value(self.id, 'type', 'text')
                context.record_end_result(self.id, {
                    'result': result_text,
                    'type': 'text'
                })
                logger.info(f"[{self.id}] End node completed with text output")
                return {
                    'result': result_text,
                    'type': 'text'
                }

        # 处理 JSON 输出
        elif output_type == 'json':
            json_params = self._get_json_params(node_param)
            result_json = {}
            for param in json_params:
                key = param.get('key')
                value = param.get('value', '')
                result_json[key] = self._resolve_template(value, context)

            # 保存结果到上下文
            context.set_value(self.id, 'result', result_json)
            context.set_value(self.id, 'type', 'json')
            context.record_end_result(self.id, {
                'result': result_json,
                'type': 'json'
            })
            logger.info(f"[{self.id}] End node completed with JSON output")
            return {
                'result': result_json,
                'type': 'json'
            }

        # 默认返回空结果
        logger.warning(f"[{self.id}] End node has no output configuration")
        context.set_value(self.id, 'result', '')
        context.set_value(self.id, 'type', 'empty')
        context.record_end_result(self.id, {
            'result': '',
            'type': 'empty'
        })
        return {'result': '', 'type': 'empty'}

    def _get_output_type(self, node_param: Dict[str, Any]) -> str:
        """兼容获取输出类型"""
        if 'outputType' in node_param:
            return node_param.get('outputType', 'text')

        response = node_param.get('response', {})
        return response.get('mode', 'text')

    def _get_text_template(self, node_param: Dict[str, Any]) -> str:
        """兼容获取文本模板"""
        if 'textTemplate' in node_param:
            return node_param.get('textTemplate', '')

        response = node_param.get('response', {})
        return response.get('template', '')

    def _get_json_params(self, node_param: Dict[str, Any]) -> list:
        """兼容获取 JSON 输出字段"""
        if 'jsonParams' in node_param:
            return node_param.get('jsonParams', [])

        response = node_param.get('response', {})
        fields = response.get('fields', [])
        if isinstance(fields, list):
            return fields
        return []
