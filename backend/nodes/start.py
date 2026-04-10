"""Start 节点

工作流的起始节点，负责接收外部输入并初始化上下文
"""

from typing import Dict, Any
import logging
from .base import BaseNode
from backend.core.registry import NodeRegistry

logger = logging.getLogger(__name__)


@NodeRegistry.register('Start')
class StartNode(BaseNode):
    """Start 节点

    接收外部输入数据并存入上下文
    """

    def execute(self, context, inputs: Dict[str, Any] = None) -> Dict[str, Any]:
        """执行 Start 节点

        Args:
            context: WorkflowContext 上下文对象
            inputs: 外部输入数据字典

        Returns:
            输入数据字典
        """
        if inputs is None:
            inputs = {}

        logger.info(f"[{self.id}] Start node executing with inputs: {list(inputs.keys())}")

        # 获取输出参数定义
        output_params = self.config.get('outputParams', [])

        # 将输入数据存入上下文
        result = {}
        for param in output_params:
            key = param.get('key')
            if key in inputs:
                value = inputs[key]
                context.set_value(self.id, key, value)
                result[key] = value
                logger.debug(f"[{self.id}] Set {key} = {value}")
            else:
                logger.warning(f"[{self.id}] Missing input parameter: {key}")

        logger.info(f"[{self.id}] Start node completed, stored {len(result)} parameters")
        return result
