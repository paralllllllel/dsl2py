"""API 数据模型

使用 Pydantic 定义请求和响应模型
"""

from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
from enum import Enum
from datetime import datetime


class TaskStatus(str, Enum):
    """任务状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class WorkflowRunRequest(BaseModel):
    """工作流执行请求"""
    workflow_path: Optional[str] = Field(None, description="工作流 key 或 YAML 名称（为空时使用 config.ini 中的默认值）")
    inputs: Dict[str, Any] = Field(..., description="工作流输入参数")

    class Config:
        json_schema_extra = {
            "example": {
                "workflow_path": "template.yml",
                "inputs": {
                    "question": "什么是人工智能？",
                    "subject": "计算机",
                    "count": 1
                }
            }
        }


class TaskResponse(BaseModel):
    """任务创建响应"""
    task_id: str = Field(..., description="任务唯一标识")
    status: TaskStatus = Field(..., description="任务状态")
    message: str = Field(default="Task created", description="响应消息")

    class Config:
        json_schema_extra = {
            "example": {
                "task_id": "550e8400-e29b-41d4-a716-446655440000",
                "status": "pending",
                "message": "Task created successfully"
            }
        }


class TaskStatusResponse(BaseModel):
    """任务状态响应"""
    task_id: str = Field(..., description="任务ID")
    status: TaskStatus = Field(..., description="任务状态")
    created_at: Optional[str] = Field(None, description="创建时间")
    started_at: Optional[str] = Field(None, description="开始时间")
    completed_at: Optional[str] = Field(None, description="完成时间")
    result: Optional[Dict[str, Any]] = Field(None, description="执行结果")
    error: Optional[str] = Field(None, description="错误信息")
    request: Optional[Dict[str, Any]] = Field(None, description="原始请求")

    class Config:
        json_schema_extra = {
            "example": {
                "task_id": "550e8400-e29b-41d4-a716-446655440000",
                "status": "completed",
                "created_at": "2025-11-03T10:00:00",
                "started_at": "2025-11-03T10:00:01",
                "completed_at": "2025-11-03T10:00:05",
                "result": {
                    "result": "AI 回答...",
                    "type": "text"
                },
                "error": None
            }
        }


class WorkflowInfo(BaseModel):
    """工作流信息"""
    name: str = Field(..., description="工作流名称")
    path: str = Field(..., description="文件路径")
    description: Optional[str] = Field(None, description="描述")
    nodes_count: Optional[int] = Field(None, description="节点数量")


class WorkflowListResponse(BaseModel):
    """工作流列表响应"""
    workflows: List[WorkflowInfo] = Field(..., description="工作流列表")
    total: int = Field(..., description="总数")


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str = Field(default="healthy", description="服务状态")
    version: str = Field(default="0.1.0", description="版本号")
    uptime: Optional[float] = Field(None, description="运行时间（秒）")
    tasks_pending: Optional[int] = Field(None, description="待执行任务数")
    tasks_running: Optional[int] = Field(None, description="执行中任务数")
    tasks_completed: Optional[int] = Field(None, description="已完成任务数")


class ErrorResponse(BaseModel):
    """错误响应"""
    error: str = Field(..., description="错误类型")
    message: str = Field(..., description="错误消息")
    detail: Optional[str] = Field(None, description="详细信息")

    class Config:
        json_schema_extra = {
            "example": {
                "error": "TaskNotFound",
                "message": "Task not found",
                "detail": "Task ID: 550e8400-e29b-41d4-a716-446655440000"
            }
        }
