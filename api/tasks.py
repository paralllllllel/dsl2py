"""任务管理器

管理工作流异步执行任务
"""

import asyncio
import uuid
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from .models import TaskStatus

logger = logging.getLogger(__name__)


class TaskManager:
    """任务管理器

    负责创建、追踪和管理工作流执行任务
    """

    def __init__(self):
        """初始化任务管理器"""
        self.tasks: Dict[str, Dict[str, Any]] = {}
        self._lock = asyncio.Lock()

    async def create_task(
        self,
        workflow_path: str,
        inputs: Dict[str, Any]
    ) -> str:
        """创建新任务

        Args:
            workflow_path: 工作流文件路径
            inputs: 输入参数

        Returns:
            任务ID
        """
        task_id = str(uuid.uuid4())

        async with self._lock:
            self.tasks[task_id] = {
                'task_id': task_id,
                'status': TaskStatus.PENDING,
                'workflow_path': workflow_path,
                'inputs': inputs,
                'created_at': datetime.now().isoformat(),
                'started_at': None,
                'completed_at': None,
                'result': None,
                'error': None
            }

        logger.info(f"Task created: {task_id}")
        return task_id

    async def update_status(
        self,
        task_id: str,
        status: TaskStatus,
        **kwargs
    ) -> None:
        """更新任务状态

        Args:
            task_id: 任务ID
            status: 新状态
            **kwargs: 额外更新字段
        """
        async with self._lock:
            if task_id in self.tasks:
                self.tasks[task_id]['status'] = status

                if status == TaskStatus.RUNNING and 'started_at' not in kwargs:
                    self.tasks[task_id]['started_at'] = datetime.now().isoformat()

                if status in [TaskStatus.COMPLETED, TaskStatus.FAILED]:
                    if 'completed_at' not in kwargs:
                        self.tasks[task_id]['completed_at'] = datetime.now().isoformat()

                # 更新其他字段
                for key, value in kwargs.items():
                    self.tasks[task_id][key] = value

                logger.info(f"Task {task_id} updated: {status}")

    async def set_result(self, task_id: str, result: Dict[str, Any]) -> None:
        """设置任务结果

        Args:
            task_id: 任务ID
            result: 执行结果
        """
        await self.update_status(
            task_id,
            TaskStatus.COMPLETED,
            result=result
        )

    async def set_error(self, task_id: str, error: str) -> None:
        """设置任务错误

        Args:
            task_id: 任务ID
            error: 错误信息
        """
        await self.update_status(
            task_id,
            TaskStatus.FAILED,
            error=error
        )

    async def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        """获取任务信息

        Args:
            task_id: 任务ID

        Returns:
            任务信息，如果不存在返回 None
        """
        async with self._lock:
            return self.tasks.get(task_id)

    async def get_all_tasks(self) -> Dict[str, Dict[str, Any]]:
        """获取所有任务

        Returns:
            所有任务字典
        """
        async with self._lock:
            return self.tasks.copy()

    async def get_task_count_by_status(self, status: TaskStatus) -> int:
        """获取指定状态的任务数量

        Args:
            status: 任务状态

        Returns:
            任务数量
        """
        async with self._lock:
            return sum(
                1 for task in self.tasks.values()
                if task['status'] == status
            )

    async def delete_task(self, task_id: str) -> bool:
        """删除任务

        Args:
            task_id: 任务ID

        Returns:
            是否成功删除
        """
        async with self._lock:
            if task_id in self.tasks:
                del self.tasks[task_id]
                logger.info(f"Task deleted: {task_id}")
                return True
            return False

    async def clear_completed_tasks(self) -> int:
        """清理已完成的任务

        Returns:
            清理的任务数量
        """
        async with self._lock:
            to_delete = [
                task_id for task_id, task in self.tasks.items()
                if task['status'] in [TaskStatus.COMPLETED, TaskStatus.FAILED]
            ]

            for task_id in to_delete:
                del self.tasks[task_id]

            logger.info(f"Cleared {len(to_delete)} completed tasks")
            return len(to_delete)


# 全局任务管理器实例
task_manager = TaskManager()
