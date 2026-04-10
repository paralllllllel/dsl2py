"""Judge 节点

条件判断和路由节点，根据条件决定下一步执行哪个分支
"""

from typing import Dict, Any, List, Optional
import logging
from .base import BaseNode
from backend.core.registry import NodeRegistry

logger = logging.getLogger(__name__)


@NodeRegistry.register('Judge')
class JudgeNode(BaseNode):
    """Judge 节点

    根据条件表达式判断，返回匹配的分支ID
    """

    def execute(self, context, **kwargs) -> Dict[str, Any]:
        """执行 Judge 节点

        Args:
            context: WorkflowContext 上下文对象

        Returns:
            包含匹配分支信息的字典
        """
        logger.info(f"[{self.id}] Judge node executing")

        node_param = self.config.get('nodeParam', {})
        branches = node_param.get('branches', [])

        # 先找出 default 分支
        # 支持两种格式：
        # - Legacy: branch['id'] == 'default'
        # - Canonical: branch['key'] == 'default' or branch['is_default'] == True
        default_branch = None
        condition_branches = []

        for branch in branches:
            branch_key = branch.get('key') or branch.get('id', '')
            is_default = branch.get('is_default', branch_key == 'default')

            if is_default:
                default_branch = branch
            else:
                condition_branches.append(branch)

        # 先评估所有条件分支
        for branch in condition_branches:
            # 支持 Legacy (id) 和 Canonical (key) 格式
            branch_id = branch.get('key') or branch.get('id')
            branch_label = branch.get('label', branch_id)
            conditions = branch.get('conditions', [])
            logic = branch.get('logic', 'and')

            logger.info(f"[{self.id}] Evaluating branch: {branch_label}")
            if self._evaluate_conditions(conditions, logic, context):
                # 支持 Legacy (targetIds) 和 Canonical (targets) 格式
                target_ids = branch.get('targets') or branch.get('targetIds', [])
                logger.info(f"[{self.id}] ✓ Matched branch: {branch_label} -> {target_ids}")
                result = {
                    'branch_id': branch_id,
                    'branch_label': branch_label,
                    'target_ids': target_ids
                }
                # 保存结果到上下文，供 get_next_nodes 使用
                context.set_value(self.id, 'branch_id', branch_id)
                context.set_value(self.id, 'branch_label', branch_label)
                context.set_value(self.id, 'target_ids', target_ids)
                return result
            else:
                logger.info(f"[{self.id}] ✗ Branch not matched: {branch_label}")

        # 如果没有条件分支匹配，使用 default 分支
        if default_branch:
            branch_id = default_branch.get('key') or default_branch.get('id')
            branch_label = default_branch.get('label', branch_id)
            target_ids = default_branch.get('targets') or default_branch.get('targetIds', [])
            logger.info(f"[{self.id}] Matched default branch: {branch_label} -> {target_ids}")
            result = {
                'branch_id': branch_id,
                'branch_label': branch_label,
                'target_ids': target_ids
            }
            # 保存结果到上下文
            context.set_value(self.id, 'branch_id', branch_id)
            context.set_value(self.id, 'branch_label', branch_label)
            context.set_value(self.id, 'target_ids', target_ids)
            return result

        # 没有匹配的分支
        logger.warning(f"[{self.id}] No branch matched, using empty targets")
        result = {
            'branch_id': 'none',
            'branch_label': 'No Match',
            'target_ids': []
        }
        # 保存结果到上下文
        context.set_value(self.id, 'branch_id', 'none')
        context.set_value(self.id, 'branch_label', 'No Match')
        context.set_value(self.id, 'target_ids', [])
        return result

    def _evaluate_conditions(
        self,
        conditions: List[Dict[str, Any]],
        logic: str,
        context
    ) -> bool:
        """评估条件列表

        Args:
            conditions: 条件列表
            logic: 逻辑运算符 ('and' 或 'or')
            context: 上下文对象

        Returns:
            条件是否满足
        """
        if not conditions:
            return False

        results = []
        for condition in conditions:
            result = self._evaluate_single_condition(condition, context)
            results.append(result)
            logger.debug(f"[{self.id}] Condition result: {result}")

        # 应用逻辑运算
        if logic == 'and':
            return all(results)
        elif logic == 'or':
            return any(results)
        else:
            logger.warning(f"[{self.id}] Unknown logic operator: {logic}, defaulting to 'and'")
            return all(results)

    def _evaluate_single_condition(
        self,
        condition: Dict[str, Any],
        context
    ) -> bool:
        """评估单个条件

        Args:
            condition: 条件配置
            context: 上下文对象

        Returns:
            条件是否满足
        """
        operator = condition.get('operator', 'equals')
        left_config = condition.get('left', {})
        right_config = condition.get('right', {})

        # 解析左值
        left_value_raw = self._get_condition_value(left_config, context)

        # 解析右值
        right_value_raw = self._get_condition_value(right_config, context)

        # 类型转换
        left_type = left_config.get('type', 'String')
        left_value = self._convert_type(left_value_raw, left_type)
        right_value = self._convert_type(right_value_raw, left_type)

        # 执行比较
        result = self._compare(left_value, operator, right_value)

        logger.info(
            f"[{self.id}] Condition: {left_value_raw} (raw) -> {left_value} ({left_type}) "
            f"{operator} {right_value_raw} (raw) -> {right_value} = {result}"
        )

        return result

    def _get_condition_value(self, config: Dict[str, Any], context) -> Any:
        """获取条件值

        Args:
            config: 值配置
            context: 上下文对象

        Returns:
            解析后的值
        """
        source = config.get('source')
        if isinstance(source, dict):
            source_kind = source.get('kind', 'literal')
            source_value = source.get('value', '')

            if source_kind in ('ref', 'system'):
                return self._resolve_template(source_value, context)
            return source_value

        value_from = config.get('valueFrom', 'input')
        value = config.get('value', '')

        if value_from == 'refer':
            # 从上下文引用
            return self._resolve_template(value, context)
        else:
            # 直接输入
            return value

    def _convert_type(self, value: Any, target_type: str) -> Any:
        """类型转换

        Args:
            value: 原始值
            target_type: 目标类型

        Returns:
            转换后的值
        """
        try:
            normalized_type = str(target_type).lower()
            if normalized_type == 'number':
                return float(value)
            elif normalized_type == 'boolean':
                return str(value).lower() in ('true', '1', 'yes')
            else:
                return str(value)
        except Exception as e:
            logger.warning(f"Type conversion failed: {e}, returning original value")
            return value

    def _compare(self, left: Any, operator: str, right: Any) -> bool:
        """执行比较运算

        Args:
            left: 左值
            operator: 运算符
            right: 右值

        Returns:
            比较结果
        """
        try:
            if operator == 'equals':
                return left == right
            elif operator == 'not_equals':
                return left != right
            elif operator == 'contains':
                return str(right) in str(left)
            elif operator == 'not_contains':
                return str(right) not in str(left)
            elif operator == 'greater':
                return float(left) > float(right)
            elif operator == 'greater_equals':
                return float(left) >= float(right)
            elif operator == 'less':
                return float(left) < float(right)
            elif operator == 'less_equals':
                return float(left) <= float(right)
            else:
                logger.warning(f"Unknown operator: {operator}, defaulting to equals")
                return left == right
        except Exception as e:
            logger.error(f"Comparison failed: {e}")
            return False
