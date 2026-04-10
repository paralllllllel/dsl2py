"""Agent 路由

处理 DSL 工作流修改的自然语言请求，生成可审阅的 patch
"""

import json
import logging
import os
from pathlib import Path
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.utils.llm_client import LLMClient

logger = logging.getLogger(__name__)

# 延迟初始化 LLM 客户端
_llm_client: Optional[LLMClient] = None


def _get_llm_client() -> LLMClient:
    """获取 LLM 客户端单例"""
    global _llm_client
    if _llm_client is None:
        import configparser
        from pathlib import Path
        cfg = configparser.ConfigParser()
        cfg.read(Path(__file__).resolve().parents[3] / "config.ini", encoding='utf-8')

        dashscope = os.getenv("DASHSCOPE_API_KEY") or cfg.get('dashscope', 'api_key', fallback=None)
        base_url = cfg.get('dashscope', 'base_url', fallback='https://dashscope.aliyuncs.com/compatible-mode/v1')
        model = cfg.get('dashscope', 'model', fallback='qwen-max')

        if not dashscope:
            raise RuntimeError("Missing DASHSCOPE_API_KEY. Please configure it in env or config.ini [dashscope].")

        _llm_client = LLMClient(
            api_key=dashscope,
            base_url=base_url,
            default_model=model
        )
    return _llm_client

router = APIRouter(prefix="/editor/agent", tags=["agent"])

# System prompt for the DSL modification agent
AGENT_SYSTEM_PROMPT = """你是 DSL2Py 工作流修改助手。你的任务是根据用户的自然语言请求，生成结构化的 DSL 修改 patch。

关键约束：
1. 只能返回合法 JSON，不要返回 markdown 代码块或其他文本
2. 变更必须最小化，优先修改现有节点，不要无意义重建
3. 不确定时返回 warnings 并请求用户确认，不要猜测关键字段
4. 不允许破坏校验基本规则（必须有 Start/End 节点，边引用必须有效）
5. 所有字段修改必须精确到具体路径，如 "data.model.model"

DSL 结构说明：
- workflow.graph.nodes: 节点列表，每个节点有 id, type, name, data 等
- workflow.graph.edges: 边列表，每条边有 id, source, target
- 节点类型：Start, LLM, Judge, VariableHandle, Script, End
- LLM 节点 data.model.model: 模型名称
- Judge 节点 data.conditions: 分支条件数组

输出格式：
{
  "summary": "变更摘要（自然语言）",
  "patch": [
    {"op": "update_node", "id": "节点ID", "changes": {"字段路径": "新值"}},
    {"op": "add_node", "node": {...}},
    {"op": "remove_node", "id": "节点ID"},
    {"op": "add_edge", "edge": {"source": "...", "target": "..."}},
    {"op": "remove_edge", "id": "边ID"},
    {"op": "relink_edge", "from": {"source": "...", "target": "..."}, "to": {"source": "...", "target": "..."}}
  ],
  "warnings": ["风险提示1", "风险提示2"]
}"""


class AgentPlanRequest(BaseModel):
    """Agent 计划请求"""
    message: str
    dsl: Dict[str, Any]
    layout: Optional[Dict[str, Any]] = None
    selection: Optional[Dict[str, List[str]]] = None


class AgentPlanResponse(BaseModel):
    """Agent 计划响应"""
    summary: str
    patch: List[Dict[str, Any]]
    warnings: List[str]


class AgentApplyRequest(BaseModel):
    """Agent 应用请求"""
    dsl: Dict[str, Any]
    patch: List[Dict[str, Any]]


class AgentApplyResponse(BaseModel):
    """Agent 应用响应"""
    success: bool
    dsl: Dict[str, Any]
    layout: Optional[Dict[str, Any]] = None
    validation: Dict[str, Any]
    error: Optional[str] = None


class AgentCommitRequest(BaseModel):
    """Agent 提交请求"""
    path: str
    dsl: Dict[str, Any]
    layout: Optional[Dict[str, Any]] = None


class AgentCommitResponse(BaseModel):
    """Agent 提交响应"""
    success: bool
    path: str
    message: str


def _apply_patch(dsl: Dict[str, Any], patch: List[Dict[str, Any]]) -> Dict[str, Any]:
    """将 patch 应用到 DSL

    Args:
        dsl: 原始 DSL
        patch: 修改补丁列表

    Returns:
        应用 patch 后的 DSL

    Raises:
        ValueError: patch 无效或应用失败
    """
    import copy
    dsl = copy.deepcopy(dsl)

    graph = dsl.get("workflow", {}).get("graph", {})
    nodes = graph.get("nodes", [])
    edges = graph.get("edges", [])

    if not isinstance(nodes, list) or not isinstance(edges, list):
        raise ValueError("Invalid DSL graph structure: nodes/edges must be list")

    for op in patch:
        if not isinstance(op, dict):
            raise ValueError(f"Invalid patch operation: {op}")

        op_type = op.get("op")
        node_ids = {n.get("id") for n in nodes if isinstance(n, dict)}

        if op_type == "update_node":
            node_id = op.get("id")
            changes = op.get("changes", {})
            if not node_id or not isinstance(changes, dict):
                raise ValueError(f"Invalid update_node op: {op}")
            # Find node and apply changes
            found = False
            for node in nodes:
                if node.get("id") == node_id:
                    _apply_nested_changes(node, changes)
                    found = True
                    break
            if not found:
                raise ValueError(f"Node not found for update: {node_id}")

        elif op_type == "add_node":
            node_data = op.get("node", {})
            if not isinstance(node_data, dict):
                raise ValueError(f"Invalid add_node payload: {op}")
            new_id = node_data.get("id")
            if not new_id:
                raise ValueError("add_node requires node.id")
            if new_id in node_ids:
                raise ValueError(f"Node id already exists: {new_id}")
            nodes.append(node_data)

        elif op_type == "remove_node":
            node_id = op.get("id")
            if not node_id:
                raise ValueError(f"Invalid remove_node op: {op}")
            if node_id not in node_ids:
                raise ValueError(f"Node not found for remove: {node_id}")
            nodes[:] = [n for n in nodes if n.get("id") != node_id]
            # Also remove related edges
            edges[:] = [e for e in edges if e.get("source") != node_id and e.get("target") != node_id]

        elif op_type == "add_edge":
            edge_data = op.get("edge", {})
            if not isinstance(edge_data, dict):
                raise ValueError(f"Invalid add_edge payload: {op}")
            if edge_data.get("source") not in node_ids or edge_data.get("target") not in node_ids:
                raise ValueError(f"add_edge references missing node: {edge_data}")
            # Generate ID if not provided
            if "id" not in edge_data:
                edge_data["id"] = f"edge-{edge_data['source']}-{edge_data['target']}-{len(edges)}"
            edges.append(edge_data)

        elif op_type == "remove_edge":
            edge_id = op.get("id")
            if not edge_id:
                raise ValueError(f"Invalid remove_edge op: {op}")
            if all(e.get("id") != edge_id for e in edges):
                raise ValueError(f"Edge not found for remove: {edge_id}")
            edges[:] = [e for e in edges if e.get("id") != edge_id]

        elif op_type == "relink_edge":
            from_edge = op.get("from", {})
            to_edge = op.get("to", {})
            if to_edge.get("source") not in node_ids or to_edge.get("target") not in node_ids:
                raise ValueError(f"relink_edge references missing node: {op}")
            # Find and update the edge
            found = False
            for edge in edges:
                if edge.get("source") == from_edge.get("source") and edge.get("target") == from_edge.get("target"):
                    edge["source"] = to_edge.get("source")
                    edge["target"] = to_edge.get("target")
                    found = True
                    break
            if not found:
                raise ValueError(f"Edge not found for relink: {from_edge}")

        else:
            raise ValueError(f"Unsupported patch op: {op_type}")

    dsl["workflow"]["graph"]["nodes"] = nodes
    dsl["workflow"]["graph"]["edges"] = edges

    return dsl


def _apply_nested_changes(node: Dict[str, Any], changes: Dict[str, Any]) -> None:
    """将嵌套的字段修改应用到节点

    Args:
        node: 节点数据
        changes: 字段路径 -> 新值的字典
    """
    for path, value in changes.items():
        parts = path.split(".")
        current = node
        for part in parts[:-1]:
            if part not in current:
                current[part] = {}
            current = current[part]
        current[parts[-1]] = value


def _validate_dsl(dsl: Dict[str, Any]) -> Dict[str, Any]:
    """校验 DSL

    Args:
        dsl: DSL 数据

    Returns:
        校验结果 {"valid": bool, "errors": list}
    """
    from backend.core.parser import DSLParser
    from backend.core.parser_canonical import CanonicalParser
    from backend.core.unified_parser import UnifiedParser

    try:
        detected = UnifiedParser.detect_format(dsl)
        if detected == "canonical":
            CanonicalParser.validate(dsl)
        else:
            DSLParser.validate(dsl)
        return {"valid": True, "errors": []}
    except ValueError as e:
        return {"valid": False, "errors": [str(e)]}
    except Exception as e:
        return {"valid": False, "errors": [f"Unexpected error: {e}"]}


@router.post("/plan", response_model=AgentPlanResponse)
async def plan_modification(request: AgentPlanRequest):
    """根据用户消息生成 DSL 修改计划

    Args:
        request: 包含用户消息、当前 DSL、布局和选中节点的信息

    Returns:
        修改摘要、patch 和警告
    """
    logger.info(f"Agent plan request: {request.message[:100]}...")

    try:
        # Build context for LLM
        context = {
            "message": request.message,
            "dsl": json.dumps(request.dsl, ensure_ascii=False, indent=2),
            "selection": request.selection,
        }

        # Call LLM
        messages = [
            {"role": "system", "content": AGENT_SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(context, ensure_ascii=False)}
        ]
        response = _get_llm_client().chat(messages=messages)

        # Parse LLM response
        try:
            result = json.loads(response)
        except json.JSONDecodeError as e:
            logger.error(f"LLM response is not valid JSON: {response}")
            raise HTTPException(status_code=500, detail=f"LLM 返回了无效的 JSON 格式: {e}")

        # Validate response structure
        if not isinstance(result, dict):
            raise HTTPException(status_code=500, detail="LLM 返回格式错误，期望 object")

        summary = result.get("summary", "")
        patch = result.get("patch", [])
        warnings = result.get("warnings", [])

        if not patch:
            warnings.append("未生成任何修改，建议更详细地描述需求")

        logger.info(f"Agent plan generated: {len(patch)} operations")
        return AgentPlanResponse(
            summary=summary,
            patch=patch,
            warnings=warnings
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Agent plan failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/apply", response_model=AgentApplyResponse)
async def apply_patch(request: AgentApplyRequest):
    """应用 patch 到 DSL

    Args:
        request: 包含 DSL 和 patch 的请求

    Returns:
        应用结果和新 DSL
    """
    logger.info(f"Agent apply request: {len(request.patch)} operations")

    try:
        # Apply patch
        new_dsl = _apply_patch(request.dsl, request.patch)

        # Validate
        validation = _validate_dsl(new_dsl)

        if not validation["valid"]:
            return AgentApplyResponse(
                success=False,
                dsl=request.dsl,
                validation=validation,
                error="Patch 应用后校验失败"
            )

        return AgentApplyResponse(
            success=True,
            dsl=new_dsl,
            validation=validation
        )

    except ValueError as e:
        logger.error(f"Patch apply failed: {e}")
        return AgentApplyResponse(
            success=False,
            dsl=request.dsl,
            validation={"valid": False, "errors": [str(e)]},
            error=str(e)
        )
    except Exception as e:
        logger.error(f"Agent apply failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/commit", response_model=AgentCommitResponse)
async def commit_workflow(request: AgentCommitRequest):
    """保存 DSL 到文件或数据库

    Args:
        request: 包含路径、DSL 和布局的请求

    Returns:
        保存结果
    """
    from backend.api.routes.editor import _validate_dsl, _extract_workflow_key

    logger.info(f"Agent commit request: {request.path}")

    # Extract workflow_key from path
    workflow_key = _extract_workflow_key(request.path)

    # Merge layout back to DSL
    dsl = request.dsl
    if request.layout and "workflow" in dsl:
        if "ui" not in dsl["workflow"]:
            dsl["workflow"]["ui"] = {}
        dsl["workflow"]["ui"] = request.layout

    # Validate
    try:
        _validate_dsl(dsl)
    except ValueError as e:
        logger.error(f"DSL validation failed: {e}")
        raise HTTPException(status_code=400, detail=f"DSL validation failed: {e}")

    # Try repository save first
    from backend.db.repositories import get_repository
    repo = get_repository()
    try:
        repo.save_workflow(
            workflow_key=workflow_key,
            name=workflow_key,
            dsl=dsl,
            layout=request.layout,
            change_summary="Agent commit",
            change_source="agent"
        )
        logger.info(f"Workflow committed via repository: {request.path}")
        return AgentCommitResponse(
            success=True,
            path=request.path,
            message="Workflow saved successfully"
        )
    except Exception as e:
        from backend.db.config import db_config
        if db_config.WORKFLOW_STORE in {"postgres", "hybrid"}:
            logger.error(f"Repository commit failed in {db_config.WORKFLOW_STORE} mode: {e}")
            raise HTTPException(status_code=500, detail="Workflow repository save failed")
        logger.warning(f"Repository commit failed, falling back to file: {e}")

    # Fallback: save to file directly
    from backend.api.routes.editor import _validate_path
    try:
        file_path = _validate_path(request.path)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to validate path: {e}")
        raise HTTPException(status_code=400, detail=str(e))

    import yaml
    try:
        file_path.parent.mkdir(parents=True, exist_ok=True)
        with open(file_path, 'w', encoding='utf-8') as f:
            yaml.safe_dump(dsl, f, allow_unicode=True, sort_keys=False)

        logger.info(f"Workflow committed to file: {request.path}")
        return AgentCommitResponse(
            success=True,
            path=request.path,
            message="Workflow saved successfully"
        )
    except Exception as e:
        logger.error(f"Failed to save workflow: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")


@router.post("/dry-run", response_model=AgentApplyResponse)
async def dry_run(request: AgentApplyRequest):
    """模拟应用 patch（不保存）

    Args:
        request: 包含 DSL 和 patch 的请求

    Returns:
        模拟应用结果
    """
    return await apply_patch(request)
