"""编辑器路由

处理工作流可视化编辑相关的 API 请求
"""

import logging
import os
from pathlib import Path
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/editor", tags=["editor"])

# 编辑器可访问的目录白名单
ALLOWED_DIRECTORIES = ["examples", "llm_dsl"]

# 项目根目录
PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _validate_path(file_path: str) -> Path:
    """验证文件路径是否在允许的目录范围内

    Args:
        file_path: 相对文件路径

    Returns:
        绝对路径

    Raises:
        HTTPException: 路径不在允许范围内
    """
    clean_path = file_path.lstrip("/")
    resolved = (PROJECT_ROOT / clean_path).resolve()

    allowed_roots = [(PROJECT_ROOT / allowed_dir).resolve() for allowed_dir in ALLOWED_DIRECTORIES]
    is_allowed = False
    for allowed_root in allowed_roots:
        try:
            resolved.relative_to(allowed_root)
            is_allowed = True
            break
        except ValueError:
            continue

    if not is_allowed or resolved.suffix.lower() not in {".yml", ".yaml"}:
        raise HTTPException(
            status_code=403,
            detail=f"Access denied. Allowed directories: {ALLOWED_DIRECTORIES}"
        )

    return resolved


def _list_workflow_files() -> List[Dict[str, str]]:
    """列出所有可编辑的工作流文件"""
    workflows = []

    for directory in ALLOWED_DIRECTORIES:
        dir_path = PROJECT_ROOT / directory
        if not dir_path.exists():
            continue

        for file_path in list(dir_path.glob("*.yml")) + list(dir_path.glob("*.yaml")):
            workflows.append({
                "name": file_path.stem,
                "path": str(file_path.relative_to(PROJECT_ROOT)),
                "directory": directory,
                "modified": os.path.getmtime(file_path)
            })

    # 按修改时间排序，最新的在前
    workflows.sort(key=lambda x: x["modified"], reverse=True)

    return workflows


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
    from core.parser import DSLParser
    from core.parser_canonical import CanonicalParser
    from core.unified_parser import UnifiedParser

    detected = UnifiedParser.detect_format(dsl)
    if detected == "canonical":
        CanonicalParser.validate(dsl)
    else:
        DSLParser.validate(dsl)


@router.get("/workflows", response_model=WorkflowListResponse)
async def list_workflows():
    """列出所有可编辑的工作流文件

    Returns:
        工作流文件列表
    """
    logger.info("Listing workflows for editor")
    workflows = _list_workflow_files()

    # 不暴露 modified 字段给前端
    return WorkflowListResponse(
        workflows=[{"name": w["name"], "path": w["path"], "directory": w["directory"]} for w in workflows]
    )


@router.get("/workflow", response_model=WorkflowReadResponse)
async def read_workflow(path: str = Query(..., description="工作流文件路径")):
    """读取工作流 DSL 和布局信息

    Args:
        path: 工作流文件相对路径

    Returns:
        工作流 DSL 和布局信息
    """
    logger.info(f"Reading workflow for editor: {path}")

    try:
        file_path = _validate_path(path)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to validate path: {e}")
        raise HTTPException(status_code=400, detail=str(e))

    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"Workflow not found: {path}")

    # 读取 YAML 文件
    import yaml
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            dsl = yaml.safe_load(f)
    except yaml.YAMLError as e:
        logger.error(f"Failed to parse YAML: {e}")
        raise HTTPException(status_code=400, detail=f"Invalid YAML format: {e}")
    except Exception as e:
        logger.error(f"Failed to read file: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to read file: {e}")

    # 提取布局信息（如果有）
    layout = None
    if "workflow" in dsl and "ui" in dsl["workflow"]:
        layout = dsl["workflow"]["ui"]

    return WorkflowReadResponse(
        path=path,
        name=file_path.stem,
        dsl=dsl,
        layout=layout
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

    try:
        file_path = _validate_path(request.path)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to validate path: {e}")
        raise HTTPException(status_code=400, detail=str(e))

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

    # 保存文件
    import yaml
    try:
        # 确保目录存在
        file_path.parent.mkdir(parents=True, exist_ok=True)

        with open(file_path, 'w', encoding='utf-8') as f:
            yaml.safe_dump(dsl, f, allow_unicode=True, sort_keys=False)

        logger.info(f"Workflow saved successfully: {request.path}")
        return WorkflowSaveResponse(
            success=True,
            path=request.path,
            message="Workflow saved successfully"
        )
    except Exception as e:
        logger.error(f"Failed to save workflow: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to save workflow: {e}")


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
