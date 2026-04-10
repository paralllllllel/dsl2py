"""工作流图

构建和管理工作流的节点和边关系
"""

from typing import Dict, Any, List, Optional
import logging
from collections import defaultdict
from .registry import NodeRegistry

# 导入所有节点类以触发注册
import backend.nodes  # noqa: F401

logger = logging.getLogger(__name__)


class WorkflowGraph:
    """工作流图

    基于 DSL 构建节点和边的关系图
    """

    def __init__(self, dsl_dict: Dict[str, Any]):
        """初始化工作流图

        Args:
            dsl_dict: DSL 字典
        """
        self.dsl_dict = dsl_dict
        self.nodes: Dict[str, Any] = {}  # node_id -> Node 对象
        self.edges: List[Dict[str, str]] = []  # 边列表
        self.adjacency: Dict[str, List[Dict[str, str]]] = defaultdict(list)  # 邻接表
        self.reverse_adj: Dict[str, List[str]] = defaultdict(list)  # 反向邻接表

        self._build_graph()

    def _build_graph(self) -> None:
        """从 DSL 构建图结构"""
        logger.info("Building workflow graph...")

        workflow = self.dsl_dict['workflow']
        graph = workflow['graph']

        # 1. 创建所有节点
        nodes_config = graph['nodes']
        for node_config in nodes_config:
            try:
                node = NodeRegistry.create_node(node_config)
                self.nodes[node.id] = node
                logger.debug(f"Created node: {node.id} ({node.type})")
            except Exception as e:
                logger.error(f"Failed to create node {node_config.get('id')}: {e}")
                raise

        # 2. 建立边关系
        edges_config = graph['edges']
        for edge_config in edges_config:
            source_id = edge_config['source']
            target_id = edge_config['target']

            # 支持两种边字段格式：
            # - Canonical: source_handle / target_handle (snake_case)
            # - Legacy: sourceHandle / targetHandle (camelCase)
            source_handle = edge_config.get('source_handle') or edge_config.get('sourceHandle')
            target_handle = edge_config.get('target_handle') or edge_config.get('targetHandle')

            # 验证节点存在
            if source_id not in self.nodes:
                logger.warning(f"Source node not found: {source_id}")
                continue

            if target_id not in self.nodes:
                logger.warning(f"Target node not found: {target_id}")
                continue

            # 添加边
            edge = {
                'id': edge_config.get('id', f"{source_id}-{target_id}"),
                'source': source_id,
                'target': target_id,
                'source_handle': source_handle,
                'target_handle': target_handle
            }
            self.edges.append(edge)

            # 构建邻接表
            self.adjacency[source_id].append({
                'target': target_id,
                'source_handle': source_handle,
                'target_handle': target_handle
            })

            # 构建反向邻接表
            self.reverse_adj[target_id].append(source_id)

            logger.debug(f"Added edge: {source_id} -> {target_id}")

        logger.info(f"Graph built: {len(self.nodes)} nodes, {len(self.edges)} edges")

    def get_start_node(self) -> Optional[Any]:
        """获取 Start 节点

        Returns:
            Start 节点对象，如果不存在返回 None
        """
        for node in self.nodes.values():
            if node.type == 'Start':
                return node
        return None

    def get_end_nodes(self) -> List[Any]:
        """获取所有 End 节点

        Returns:
            End 节点列表
        """
        return [node for node in self.nodes.values() if node.type == 'End']

    def get_next_nodes(self, node_id: str, context=None) -> List[str]:
        """获取下一个要执行的节点ID列表

        Args:
            node_id: 当前节点ID
            context: 上下文对象（用于 Judge 节点）

        Returns:
            下一个节点ID列表
        """
        node = self.nodes.get(node_id)
        if not node:
            return []

        # 特殊处理 Judge 节点
        if node.type == 'Judge':
            if context and context.has_node_output(node_id):
                # 获取 Judge 节点的执行结果
                judge_output = context.get_node_output(node_id)
                target_ids = judge_output.get('target_ids', [])
                return target_ids

        # 普通节点：返回所有下游节点
        next_nodes = self.adjacency.get(node_id, [])
        return [edge['target'] for edge in next_nodes]

    def get_dependencies(self, node_id: str) -> List[str]:
        """获取节点的所有依赖（上游节点）

        Args:
            node_id: 节点ID

        Returns:
            上游节点ID列表
        """
        return self.reverse_adj.get(node_id, [])

    def has_cycle(self) -> bool:
        """检测图中是否有循环依赖

        Returns:
            是否有循环
        """
        visited = set()
        rec_stack = set()

        def dfs(node_id: str) -> bool:
            visited.add(node_id)
            rec_stack.add(node_id)

            # 访问所有邻居
            for edge in self.adjacency.get(node_id, []):
                neighbor = edge['target']
                if neighbor not in visited:
                    if dfs(neighbor):
                        return True
                elif neighbor in rec_stack:
                    return True

            rec_stack.remove(node_id)
            return False

        # 对所有节点进行 DFS
        for node_id in self.nodes:
            if node_id not in visited:
                if dfs(node_id):
                    return True

        return False

    def topological_sort(self) -> List[str]:
        """拓扑排序

        Returns:
            拓扑排序后的节点ID列表

        Raises:
            ValueError: 如果图中有循环
        """
        if self.has_cycle():
            raise ValueError("Workflow graph contains cycle")

        in_degree = {node_id: 0 for node_id in self.nodes}

        # 计算入度
        for node_id in self.nodes:
            for edge in self.adjacency.get(node_id, []):
                in_degree[edge['target']] += 1

        # 找到所有入度为 0 的节点
        from collections import deque
        queue = deque([node_id for node_id, degree in in_degree.items() if degree == 0])

        result = []

        while queue:
            node_id = queue.popleft()
            result.append(node_id)

            # 减少邻居的入度
            for edge in self.adjacency.get(node_id, []):
                neighbor = edge['target']
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        if len(result) != len(self.nodes):
            raise ValueError("Workflow graph contains cycle")

        return result

    def __repr__(self) -> str:
        """字符串表示"""
        return f"WorkflowGraph(nodes={len(self.nodes)}, edges={len(self.edges)})"
