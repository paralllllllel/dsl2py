"""编辑器路由

处理工作流可视化编辑相关的 API 请求
"""

import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from backend.db.config import db_config
from backend.db.repositories import get_repository

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/editor", tags=["editor"])

# 编辑器可访问的目录白名单
ALLOWED_DIRECTORIES = ["examples", "llm_dsl"]

# 项目根目录
PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _extract_workflow_key(path_or_key: str) -> str:
    """Extract a safe workflow key from path or plain key."""
    key = Path(path_or_key).stem if Path(path_or_key).suffix in {".yml", ".yaml"} else Path(path_or_key).name
    key = key.strip()
    if not key:
        raise HTTPException(status_code=400, detail="Invalid workflow path or key")
    if "/" in key or "\\" in key or ".." in key:
        raise HTTPException(status_code=400, detail="Invalid workflow key")
    return key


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

    # Try to use repository first
    repo = get_repository()

    # Extract workflow_key from path (e.g., "examples/myflow.yml" -> "myflow")
    workflow_key = _extract_workflow_key(path)

    workflow = repo.get_workflow(workflow_key)

    if workflow:
        return WorkflowReadResponse(
            path=path,
            name=workflow.name,
            dsl=workflow.dsl,
            layout=workflow.layout
        )

    # Fallback: try file-based access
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

    # Try repository save first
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
        if db_config.WORKFLOW_STORE in {"postgres", "hybrid"}:
            logger.error(f"Repository save failed in {db_config.WORKFLOW_STORE} mode: {e}")
            raise HTTPException(status_code=500, detail="Workflow repository save failed")
        logger.warning(f"Repository save failed, falling back to file: {e}")

    # Fallback: save to file directly
    try:
        file_path = _validate_path(request.path)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to validate path: {e}")
        raise HTTPException(status_code=400, detail=str(e))

    import yaml
    try:
        # 确保目录存在
        file_path.parent.mkdir(parents=True, exist_ok=True)

        with open(file_path, 'w', encoding='utf-8') as f:
            yaml.safe_dump(dsl, f, allow_unicode=True, sort_keys=False)

        logger.info(f"Workflow saved to file: {request.path}")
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
