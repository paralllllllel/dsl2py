"""DSL 解析器

解析 YAML 格式的 DSL 文件
"""

import yaml
from typing import Dict, Any
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class DSLParser:
    """DSL 解析器

    负责读取和解析 YAML 格式的工作流定义文件
    """

    @staticmethod
    def load(file_path: str) -> Dict[str, Any]:
        """加载 DSL 文件

        Args:
            file_path: YAML 文件路径

        Returns:
            解析后的字典

        Raises:
            FileNotFoundError: 文件不存在
            yaml.YAMLError: YAML 解析错误
        """
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(f"DSL file not found: {file_path}")

        logger.info(f"Loading DSL file: {file_path}")

        try:
            with open(path, 'r', encoding='utf-8') as f:
                dsl_dict = yaml.safe_load(f)

            logger.info(f"DSL file loaded successfully")
            return dsl_dict

        except yaml.YAMLError as e:
            logger.error(f"Failed to parse YAML file: {e}")
            raise

    @staticmethod
    def validate(dsl_dict: Dict[str, Any]) -> bool:
        """验证 DSL 格式是否合法

        Args:
            dsl_dict: DSL 字典

        Returns:
            是否合法

        Raises:
            ValueError: DSL 格式不合法
        """
        # 检查必需的顶层字段
        if 'workflow' not in dsl_dict:
            raise ValueError("DSL must contain 'workflow' field")

        workflow = dsl_dict['workflow']

        if 'graph' not in workflow:
            raise ValueError("Workflow must contain 'graph' field")

        graph = workflow['graph']

        if 'nodes' not in graph:
            raise ValueError("Graph must contain 'nodes' field")

        if 'edges' not in graph:
            raise ValueError("Graph must contain 'edges' field")

        # 检查节点格式
        nodes = graph['nodes']
        if not isinstance(nodes, list):
            raise ValueError("'nodes' must be a list")

        for node in nodes:
            if 'id' not in node:
                raise ValueError("Each node must have 'id' field")
            if 'type' not in node:
                raise ValueError("Each node must have 'type' field")

        # 检查边格式
        edges = graph['edges']
        if not isinstance(edges, list):
            raise ValueError("'edges' must be a list")

        for edge in edges:
            if 'source' not in edge:
                raise ValueError("Each edge must have 'source' field")
            if 'target' not in edge:
                raise ValueError("Each edge must have 'target' field")

        # 校验 Start/End 节点数量
        start_nodes = [node for node in nodes if node.get('type') == 'Start']
        if len(start_nodes) != 1:
            raise ValueError("DSL must contain exactly one Start node")

        end_nodes = [node for node in nodes if node.get('type') == 'End']
        if len(end_nodes) != 1:
            raise ValueError("DSL must contain exactly one End node")

        # 校验 End 节点可达性
        start_id = start_nodes[0].get('id')
        end_id = end_nodes[0].get('id')

        adjacency = {}
        for node in nodes:
            adjacency[node.get('id')] = []

        for edge in edges:
            source_id = edge.get('source')
            target_id = edge.get('target')
            if source_id in adjacency:
                adjacency[source_id].append(target_id)

        visited = set()
        stack = [start_id]

        while stack:
            current = stack.pop()
            if current in visited:
                continue
            visited.add(current)
            for neighbor in adjacency.get(current, []):
                if neighbor not in visited:
                    stack.append(neighbor)

        if end_id not in visited:
            raise ValueError(f"End node '{end_id}' is not reachable from Start node '{start_id}'")

        logger.info("DSL validation passed")
        return True

    @staticmethod
    def load_and_validate(file_path: str) -> Dict[str, Any]:
        """加载并验证 DSL 文件

        Args:
            file_path: YAML 文件路径

        Returns:
            解析后的字典
        """
        dsl_dict = DSLParser.load(file_path)
        DSLParser.validate(dsl_dict)
        return dsl_dict
