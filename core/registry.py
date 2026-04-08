"""节点注册表

使用工厂模式自动注册和创建节点
"""

from typing import Dict, Type, Any, Optional, List
import logging

logger = logging.getLogger(__name__)


class NodeRegistry:
    """节点注册表

    使用装饰器模式自动注册节点类型，并提供工厂方法创建节点实例
    """

    _registry: Dict[str, Type] = {}

    @classmethod
    def register(cls, node_type: str):
        """装饰器：注册节点类

        用法:
            @NodeRegistry.register('LLM')
            class LLMNode(BaseNode):
                ...

        Args:
            node_type: 节点类型名称
        """
        def decorator(node_class):
            if node_type in cls._registry:
                logger.warning(f"Node type '{node_type}' is already registered, overwriting...")

            cls._registry[node_type] = node_class
            logger.debug(f"Registered node type: {node_type} -> {node_class.__name__}")
            return node_class

        return decorator

    @classmethod
    def create_node(cls, node_config: Dict[str, Any]):
        """工厂方法：根据配置创建节点实例

        Supports both Canonical DSL format and legacy Ali Bailian format:
        - Canonical: node_config['data'], node_config['inputs'], node_config['outputs']
        - Legacy: node_config['config']['nodeParam'], node_config['config']['inputParams']

        Args:
            node_config: 节点配置字典，必须包含 'type' 字段

        Returns:
            节点实例

        Raises:
            ValueError: 如果节点类型未注册
            KeyError: 如果配置缺少必需字段
        """
        if 'type' not in node_config:
            raise KeyError("Node config must contain 'type' field")

        node_type = node_config['type']

        if node_type not in cls._registry:
            raise ValueError(
                f"Unknown node type: '{node_type}'. "
                f"Registered types: {list(cls._registry.keys())}"
            )

        node_class = cls._registry[node_type]

        # 提取节点基本信息
        node_id = node_config.get('id', '')
        node_name = node_config.get('name', node_id)

        # 构建 config - 支持两种格式
        config = dict(node_config.get('config', {}))

        # Canonical format: data -> nodeParam, inputs -> inputParams, outputs -> outputParams
        if 'data' in node_config:
            # Canonical format: 'data' field contains the node's operational config
            config['nodeParam'] = node_config['data']

        if 'inputs' in node_config:
            # Canonical inputs format
            config['inputParams'] = cls._convert_inputs_to_legacy(node_config['inputs'])

        if 'outputs' in node_config:
            # Canonical outputs format
            config['outputParams'] = node_config['outputs']

        if 'runtime' in node_config:
            # Runtime config (retry, timeout, etc.)
            config['runtime'] = node_config['runtime']

        # 创建节点实例
        try:
            node = node_class(
                id=node_id,
                name=node_name,
                config=config
            )
            logger.debug(f"Created node: {node_type} - {node_id}")
            return node
        except Exception as e:
            logger.error(f"Failed to create node {node_id}: {e}")
            raise

    @classmethod
    def _convert_inputs_to_legacy(cls, inputs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Convert Canonical inputs format to legacy inputParams format

        Canonical: [{key, source: {kind, value|ref|system}}]
        Legacy: [{key, value, valueFrom: input|refer}]
        """
        legacy_params = []
        for inp in inputs:
            key = inp.get('key', '')
            source = inp.get('source', {})
            kind = source.get('kind', 'literal')

            if kind == 'ref':
                legacy_params.append({
                    'key': key,
                    'value': source.get('value', ''),
                    'valueFrom': 'refer'
                })
            else:
                legacy_params.append({
                    'key': key,
                    'value': source.get('value', ''),
                    'valueFrom': 'input'
                })

        return legacy_params

    @classmethod
    def get_registered_types(cls) -> list:
        """获取所有已注册的节点类型

        Returns:
            节点类型列表
        """
        return list(cls._registry.keys())

    @classmethod
    def is_registered(cls, node_type: str) -> bool:
        """检查节点类型是否已注册

        Args:
            node_type: 节点类型名称

        Returns:
            是否已注册
        """
        return node_type in cls._registry

    @classmethod
    def clear(cls) -> None:
        """清空注册表（主要用于测试）"""
        cls._registry.clear()
        logger.debug("Node registry cleared")
