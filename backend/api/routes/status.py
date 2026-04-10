"""状态查询路由

处理任务状态查询相关的 API 请求
"""

import logging
from fastapi import APIRouter, HTTPException
from ..models import TaskStatusResponse, ErrorResponse
from ..tasks import task_manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/task", tags=["task"])


@router.get("/{task_id}", response_model=TaskStatusResponse)
async def get_task_status(task_id: str):
    """查询任务状态

    Args:
        task_id: 任务ID

    Returns:
        任务状态信息

    Raises:
        HTTPException: 任务不存在时返回 404
    """
    task = await task_manager.get_task(task_id)

    if task is None:
        logger.warning(f"Task not found: {task_id}")
        raise HTTPException(
            status_code=404,
            detail=f"Task not found: {task_id}"
        )

    return TaskStatusResponse(
        task_id=task['task_id'],
        status=task['status'],
        created_at=task.get('created_at'),
        started_at=task.get('started_at'),
        completed_at=task.get('completed_at'),
        result=task.get('result'),
        error=task.get('error'),
        request={
            'workflow_path': task.get('workflow_path'),
            'inputs': task.get('inputs')
        }
    )


@router.delete("/{task_id}")
async def delete_task(task_id: str):
    """删除任务

    Args:
        task_id: 任务ID

    Returns:
        删除结果

    Raises:
        HTTPException: 任务不存在时返回 404
    """
    success = await task_manager.delete_task(task_id)

    if not success:
        raise HTTPException(
            status_code=404,
            detail=f"Task not found: {task_id}"
        )

    return {
        "status": "success",
        "message": f"Task {task_id} deleted"
    }
