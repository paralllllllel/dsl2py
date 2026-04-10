"""工作流路由

处理工作流执行相关的 API 请求
"""

import asyncio
import logging
from pathlib import Path
from fastapi import APIRouter, BackgroundTasks, HTTPException
from ..models import (
    WorkflowRunRequest,
    TaskResponse,
    TaskStatus
)
from ..tasks import task_manager
from ..workflow_cache import workflow_cache
from ..config import config

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/workflow", tags=["workflow"])


def _extract_workflow_key(path_or_key: str) -> str:
    """Extract workflow key from request value."""
    return Path(path_or_key).stem if Path(path_or_key).suffix in {".yml", ".yaml"} else path_or_key


async def execute_workflow_task(
    task_id: str,
    workflow_key: str,
    inputs: dict
) -> None:
    """异步执行工作流任务

    Args:
        task_id: 任务ID
        workflow_key: 工作流 key
        inputs: 输入参数
    """
    logger.info(f"Starting workflow execution for task {task_id}")

    # 更新状态为运行中
    await task_manager.update_status(task_id, TaskStatus.RUNNING)

    try:
        # 使用缓存执行工作流
        result = await workflow_cache.execute(workflow_key, inputs)

        # 设置结果
        await task_manager.set_result(task_id, result)
        logger.info(f"Task {task_id} completed successfully")

    except Exception as e:
        error_msg = f"Workflow execution failed: {str(e)}"
        logger.error(f"Task {task_id} failed: {error_msg}", exc_info=True)
        await task_manager.set_error(task_id, error_msg)


@router.post("/run", response_model=TaskResponse)
async def run_workflow(
    request: WorkflowRunRequest,
    background_tasks: BackgroundTasks
):
    """提交工作流执行任务

    创建一个新的异步任务来执行工作流

    Args:
        request: 工作流执行请求
        background_tasks: FastAPI 后台任务

    Returns:
        任务创建响应
    """
    workflow_path = request.workflow_path or config.get_default_workflow()
    workflow_key = _extract_workflow_key(workflow_path)

    logger.info(f"Received workflow run request: {workflow_key}")

    # 创建任务
    task_id = await task_manager.create_task(
        workflow_path=workflow_key,
        inputs=request.inputs
    )

    # 添加到后台任务
    background_tasks.add_task(
        execute_workflow_task,
        task_id,
        workflow_key,
        request.inputs
    )

    return TaskResponse(
        task_id=task_id,
        status=TaskStatus.PENDING,
        message="Task created successfully"
    )


@router.post("/run-sync", response_model=dict)
async def run_workflow_sync(request: WorkflowRunRequest):
    """同步执行工作流（阻塞直到完成）

    适用于简单的工作流或测试场景

    Args:
        request: 工作流执行请求

    Returns:
        工作流执行结果
    """
    workflow_path = request.workflow_path or config.get_default_workflow()
    workflow_key = _extract_workflow_key(workflow_path)

    logger.info(f"Received sync workflow run request: {workflow_key}")

    try:
        # 使用缓存执行工作流
        result = await workflow_cache.execute(workflow_key, request.inputs)

        return {
            "status": "success",
            "result": result
        }

    except Exception as e:
        logger.error(f"Sync workflow execution failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Workflow execution failed: {str(e)}"
        )
