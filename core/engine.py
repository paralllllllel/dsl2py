"""工作流执行引擎

负责调度和执行工作流
"""

from typing import Dict, Any, List, Optional
import logging
from collections import deque
from .workflow import WorkflowGraph
from .context import WorkflowContext

logger = logging.getLogger(__name__)


class WorkflowEngine:
    """工作流执行引擎

    基于 BFS 调度执行工作流节点
    """

    def __init__(self, graph: WorkflowGraph, llm_client=None):
        """初始化执行引擎

        Args:
            graph: 工作流图对象
            llm_client: LLM 客户端（可选）
        """
        self.graph = graph
        self.llm_client = llm_client
        self.context = WorkflowContext()

    def run(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """执行工作流

        Args:
            inputs: 外部输入数据

        Returns:
            工作流执行结果

        Raises:
            ValueError: 工作流配置错误
            RuntimeError: 执行过程中出错
        """
        logger.info("=" * 60)
        logger.info("Starting workflow execution")
        logger.info("=" * 60)

        # 1. 检查循环依赖
        if self.graph.has_cycle():
            raise ValueError("Workflow graph contains cycle")

        # 2. 找到 Start 节点
        start_node = self.graph.get_start_node()
        if not start_node:
            raise ValueError("No Start node found in workflow")

        logger.info(f"Start node: {start_node.id}")

        # 3. 执行 Start 节点
        try:
            start_node.execute(self.context, inputs=inputs)
        except Exception as e:
            logger.error(f"Failed to execute Start node: {e}")
            raise

        # 4. BFS 执行工作流
        visited = set([start_node.id])
        queue = deque([start_node.id])
        queued = set([start_node.id])  # 记录已经在队列中的节点，避免重复加入
        retry_count = {}  # 记录每个节点被延迟的次数

        while queue:
            current_id = queue.popleft()
            queued.discard(current_id)  # 出队时从 queued 中移除

            # 如果节点已经执行过，跳过（避免重复执行）
            # 这种情况发生在：多个上游节点都将同一个下游节点加入队列时
            if current_id in visited and current_id != start_node.id:
                logger.debug(f"Node {current_id} already executed, skipping")
                continue

            # Start 节点已经执行过了，跳过
            if current_id == start_node.id:
                # 获取下游节点并加入队列
                next_node_ids = self.graph.get_next_nodes(current_id, self.context)
                for next_id in next_node_ids:
                    if next_id not in visited and next_id not in queued:
                        queue.append(next_id)
                        queued.add(next_id)
                continue

            logger.info(f"\n{'=' * 60}")
            logger.info(f"Processing node: {current_id}")
            logger.info(f"{'=' * 60}")

            # 执行当前节点
            node = self.graph.nodes[current_id]

            # 依赖检查
            # End 节点不检查依赖（因为它可能有多个上游分支，但只有部分会执行）
            # 其他节点：如果依赖不满足，延迟执行；但如果延迟次数超过3次，直接执行（可能是多分支导致的）
            if node.type != 'End':
                if not self._dependencies_ready(current_id, visited):
                    # 记录延迟次数
                    retry_count[current_id] = retry_count.get(current_id, 0) + 1

                    if retry_count[current_id] <= 3:
                        logger.debug(f"Dependencies not ready for node {current_id}, re-queuing (retry {retry_count[current_id]}/3)")
                        queue.append(current_id)
                        queued.add(current_id)  # 重新入队时也要标记
                        continue
                    else:
                        logger.warning(f"Node {current_id} retried {retry_count[current_id]} times, forcing execution (likely multi-branch scenario)")
                        # 继续执行，不return

            try:
                logger.info(f"Executing node: {node.name} ({node.type})")

                # 根据节点类型传递不同的参数
                if node.type == 'LLM':
                    if not self.llm_client:
                        raise ValueError("LLM client not configured")
                    node.execute(self.context, llm_client=self.llm_client)
                else:
                    node.execute(self.context)

                visited.add(current_id)

                logger.info(f"Node {node.name} completed successfully")

                # 获取下游节点并加入队列（除了 End 节点）
                if node.type != 'End':
                    next_node_ids = self.graph.get_next_nodes(current_id, self.context)
                    logger.info(f"Next nodes from {current_id}: {next_node_ids}")

                    for next_id in next_node_ids:
                        if next_id not in visited and next_id not in queued:
                            queue.append(next_id)
                            queued.add(next_id)

            except Exception as e:
                logger.error(f"Failed to execute node {current_id}: {e}", exc_info=True)
                raise RuntimeError(f"Node execution failed: {current_id}") from e

        # 5. 收集 End 节点的结果
        end_results = self.context.get_end_results()
        if end_results:
            last_end_id = self.context.get_last_end_id()
            if last_end_id and last_end_id in end_results:
                primary_end_id = last_end_id
            elif len(end_results) == 1:
                primary_end_id = next(iter(end_results))
            else:
                primary_end_id = None

            if primary_end_id:
                primary_result = dict(end_results[primary_end_id])
                primary_result.setdefault('end_id', primary_end_id)
                if len(end_results) > 1:
                    primary_result.setdefault('all_end_results', end_results)

                logger.info("=" * 60)
                logger.info(f"Workflow execution completed successfully at End node: {primary_end_id}")
                logger.info("=" * 60)
                return primary_result

            logger.warning("Recorded End results exist but no primary End node could be determined")

        # 回退逻辑：使用配置中的第一个 End 节点
        end_nodes = self.graph.get_end_nodes()
        if not end_nodes:
            logger.warning("No End node found in workflow")
            return {}

        end_node = end_nodes[0]
        fallback_result = self.context.get_node_output(end_node.id)

        logger.info("=" * 60)
        logger.info(f"Workflow execution completed successfully (fallback End node: {end_node.id})")
        logger.info("=" * 60)

        return fallback_result

    def _dependencies_ready(self, node_id: str, visited: set) -> bool:
        """检查节点的所有依赖是否已执行

        Args:
            node_id: 节点ID
            visited: 已访问节点集合

        Returns:
            依赖是否全部满足
        """
        dependencies = self.graph.get_dependencies(node_id)

        # Start 节点没有依赖
        if not dependencies:
            return True

        # 检查所有上游节点是否已执行
        for dep_id in dependencies:
            if dep_id not in visited:
                logger.debug(f"Dependency {dep_id} not ready for {node_id}")
                return False

        return True

    def reset(self) -> None:
        """重置执行引擎（清空上下文）"""
        self.context.clear()
        logger.info("Engine reset")

    def get_context(self) -> WorkflowContext:
        """获取当前上下文

        Returns:
            上下文对象
        """
        return self.context

    def __repr__(self) -> str:
        """字符串表示"""
        return f"WorkflowEngine(nodes={len(self.graph.nodes)}, llm_configured={self.llm_client is not None})"
