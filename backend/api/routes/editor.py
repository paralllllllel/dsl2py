"""编辑器路由

处理工作流可视化编辑相关的 API 请求
"""

import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from backend.db.repositories import get_repository

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/editor", tags=["editor"])

def _extract_workflow_key(path_or_key: str) -> str:
    """Extract a safe workflow key from path or plain key."""
    key = Path(path_or_key).stem if Path(path_or_key).suffix in {".yml", ".yaml"} else Path(path_or_key).name
    key = key.strip()
    if not key:
        raise HTTPException(status_code=400, detail="Invalid workflow path or key")
    if "/" in key or "\\" in key or ".." in key:
        raise HTTPException(status_code=400, detail="Invalid workflow key")
    return key


class WorkflowListResponse(BaseModel):
    """工作流列表响应"""
    workflows: List[Dict[str, str]]


class WorkflowReadResponse(BaseModel):
    """工作流读取响应"""
    path: str
    name: str
    dsl: Dict[str, Any]
    layout: Optional[Dict[str, Any]] = None


class WorkflowSaveRequest(BaseModel):
    """工作流保存请求"""
    path: str
    dsl: Dict[str, Any]
    layout: Optional[Dict[str, Any]] = None


class WorkflowSaveResponse(BaseModel):
    """工作流保存响应"""
    success: bool
    path: str
    message: str


def _validate_dsl(dsl: Dict[str, Any]) -> None:
    """根据 DSL 格式选择对应校验器。"""
    from backend.core.parser import DSLParser
    from backend.core.parser_canonical import CanonicalParser
    from backend.core.unified_parser import UnifiedParser

    detected = UnifiedParser.detect_format(dsl)
    if detected == "canonical":
        CanonicalParser.validate(dsl)
    else:
        DSLParser.validate(dsl)


@router.get("/workflows", response_model=WorkflowListResponse)
async def list_workflows():
    """列出所有可编辑的工作流

    Returns:
        工作流列表
    """
    logger.info("Listing workflows for editor")
    repo = get_repository()
    workflows = repo.list_workflows()

    return WorkflowListResponse(
        workflows=[{
            "name": w.name,
            "path": w.path or w.workflow_key,
            "directory": w.directory or ""
        } for w in workflows]
    )


@router.get("/workflow", response_model=WorkflowReadResponse)
async def read_workflow(path: str = Query(..., description="工作流文件路径或key")):
    """读取工作流 DSL 和布局信息

    Args:
        path: 工作流文件相对路径或 workflow_key

    Returns:
        工作流 DSL 和布局信息
    """
    logger.info(f"Reading workflow for editor: {path}")

    repo = get_repository()
    workflow_key = _extract_workflow_key(path)
    workflow = repo.get_workflow(workflow_key)

    if not workflow:
        raise HTTPException(status_code=404, detail=f"Workflow not found: {workflow_key}")
    return WorkflowReadResponse(
        path=path,
        name=workflow.name,
        dsl=workflow.dsl,
        layout=workflow.layout
    )


@router.post("/workflow", response_model=WorkflowSaveResponse)
async def save_workflow(request: WorkflowSaveRequest):
    """保存工作流 DSL 和布局信息

    保存时优先复用现有解析/校验逻辑，并尽量保留未参与编辑的原始字段。

    Args:
        request: 保存请求，包含 DSL 和可选的布局信息

    Returns:
        保存结果
    """
    logger.info(f"Saving workflow: {request.path}")

    # 合并布局信息回 DSL
    dsl = request.dsl

    # 如果提供了布局信息且是 canonical 格式，更新 ui 部分
    if request.layout and "workflow" in dsl:
        if "ui" not in dsl["workflow"]:
            dsl["workflow"]["ui"] = {}
        dsl["workflow"]["ui"] = request.layout

    try:
        _validate_dsl(dsl)
    except ValueError as e:
        logger.error(f"DSL validation failed: {e}")
        raise HTTPException(status_code=400, detail=f"DSL validation failed: {e}")

    # Extract workflow_key from path
    workflow_key = _extract_workflow_key(request.path)

    repo = get_repository()
    try:
        repo.save_workflow(
            workflow_key=workflow_key,
            name=workflow_key,
            dsl=dsl,
            layout=request.layout,
            change_summary="Manual save",
            change_source="manual"
        )
        logger.info(f"Workflow saved via repository: {request.path}")
        return WorkflowSaveResponse(
            success=True,
            path=request.path,
            message="Workflow saved successfully"
        )
    except Exception as e:
        logger.error(f"Repository save failed in postgres mode: {e}")
        raise HTTPException(status_code=500, detail="Workflow repository save failed")


class ValidateRequest(BaseModel):
    """校验请求"""
    dsl: Dict[str, Any]


class ValidateResponse(BaseModel):
    """校验响应"""
    valid: bool
    errors: List[str]


@router.post("/validate", response_model=ValidateResponse)
async def validate_workflow(request: ValidateRequest):
    """校验工作流 DSL 是否合法

    Args:
        request: 包含 DSL 的校验请求

    Returns:
        校验结果
    """
    errors = []

    try:
        _validate_dsl(request.dsl)
        return ValidateResponse(valid=True, errors=[])
    except ValueError as e:
        errors.append(str(e))
        return ValidateResponse(valid=False, errors=errors)
    except Exception as e:
        errors.append(f"Unexpected error: {e}")
        return ValidateResponse(valid=False, errors=errors)
