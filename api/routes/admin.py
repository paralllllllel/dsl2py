"""管理路由

处理系统管理相关的 API 请求
"""

import logging
import time
from pathlib import Path
from fastapi import APIRouter
from ..models import (
    HealthResponse,
    WorkflowListResponse,
    WorkflowInfo,
    TaskStatus
)
from ..tasks import task_manager

logger = logging.getLogger(__name__)

router = APIRouter(tags=["admin"])

# 记录服务启动时间
START_TIME = time.time()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """健康检查

    返回服务状态和统计信息

    Returns:
        健康检查响应
    """
    # 获取任务统计
    pending_count = await task_manager.get_task_count_by_status(TaskStatus.PENDING)
    running_count = await task_manager.get_task_count_by_status(TaskStatus.RUNNING)
    completed_count = await task_manager.get_task_count_by_status(TaskStatus.COMPLETED)

    return HealthResponse(
        status="healthy",
        version="0.2.0",
        uptime=time.time() - START_TIME,
        tasks_pending=pending_count,
        tasks_running=running_count,
        tasks_completed=completed_count
    )


@router.get("/workflows", response_model=WorkflowListResponse)
async def list_workflows():
    """列出所有可用的工作流

    扫描当前目录和 examples 目录中的 YAML 文件

    Returns:
        工作流列表
    """
    workflows = []

    # 扫描当前目录和 examples 目录
    search_paths = [
        Path.cwd(),
        Path.cwd() / "examples"
    ]

    for search_path in search_paths:
        if search_path.exists():
            for yaml_file in search_path.glob("*.yml"):
                workflows.append(
                    WorkflowInfo(
                        name=yaml_file.stem,
                        path=str(yaml_file),
                        description=f"Workflow: {yaml_file.name}"
                    )
                )

            for yaml_file in search_path.glob("*.yaml"):
                workflows.append(
                    WorkflowInfo(
                        name=yaml_file.stem,
                        path=str(yaml_file),
                        description=f"Workflow: {yaml_file.name}"
                    )
                )

    return WorkflowListResponse(
        workflows=workflows,
        total=len(workflows)
    )


@router.get("/tasks")
async def list_all_tasks():
    """列出所有任务

    Returns:
        所有任务列表
    """
    tasks = await task_manager.get_all_tasks()
    return {
        "tasks": list(tasks.values()),
        "total": len(tasks)
    }


@router.post("/tasks/clear")
async def clear_completed_tasks():
    """清理已完成的任务

    删除所有状态为 COMPLETED 或 FAILED 的任务

    Returns:
        清理结果
    """
    count = await task_manager.clear_completed_tasks()
    return {
        "status": "success",
        "message": f"Cleared {count} completed tasks",
        "count": count
    }
