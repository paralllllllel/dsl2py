"""对话助手路由

Conversation Agent: 理解用户需求、澄清上下文、生成结构化修改指令 EditInstruction
DSL Editor Agent: 现有 /editor/agent/plan/apply/commit

Phase A: 骨架（Mock Agent）
Phase B: 接入 LLM 对话
Phase C: 确认与风控
Phase D: 可观测性
"""

import json
import logging
import os
import re
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.db.config import db_config

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])
CHAT_AGENT_MODEL = "qwen3.6-plus"

# =============================================================================
# Constants
# =============================================================================

MAX_CONTEXT_MESSAGES = 10  # 最多保留最近 10 轮对话
MAX_RETRIES = 3            # 最大重试次数
RETRY_DELAY = 1            # 重试延迟（秒）

# 高风险操作关键词
HIGH_RISK_KEYWORDS = [
    "删除", "移除", "删除节点", "删除边",
    "批量删除", "全部删除", "清空",
]

_ENGINE = create_engine(
    db_config.get_sync_url(),
    pool_size=db_config.POOL_SIZE,
    max_overflow=db_config.MAX_OVERFLOW,
    pool_pre_ping=db_config.POOL_PRE_PING,
)
_SESSION_LOCAL = sessionmaker(bind=_ENGINE)

# =============================================================================
# Enums
# =============================================================================

class ConversationStatus(str, Enum):
    """会话状态"""
    COLLECTING = "collecting"           # 收集需求中
    READY_TO_PLAN = "ready_to_plan"    # 信息充足，可生成 patch
    PENDING_CONFIRM = "pending_confirm" # 已生成变更摘要，等待用户确认
    EXECUTING = "executing"            # 正在 plan/apply/commit
    DONE = "done"                       # 执行成功
    FAILED = "failed"                   # 执行失败


class ExecutionStage(str, Enum):
    """执行阶段（Phase D）"""
    IDLE = "idle"
    PLANNING = "planning"
    APPLYING = "applying"
    COMMITTING = "committing"


# =============================================================================
# Pydantic Models
# =============================================================================

class EditInstructionSelection(BaseModel):
    """节点选择"""
    node_ids: Optional[List[str]] = None
    edge_ids: Optional[List[str]] = None


class EditInstruction(BaseModel):
    """结构化修改指令 - Conversation Agent 输出，DSL Agent 输入"""
    workflow_key: str = Field(..., description="工作流唯一标识，禁止路径")
    goal: str = Field(..., description="目标变更描述")
    constraints: List[str] = Field(default_factory=list, description="业务约束")
    selection: Optional[EditInstructionSelection] = Field(None, description="选中的节点/边")
    confirmation_required: bool = Field(False, description="是否需要用户确认")
    acceptance_criteria: List[str] = Field(default_factory=list, description="自动验收标准")


class ChatMessageRequest(BaseModel):
    """发送消息请求"""
    conversation_id: Optional[str] = Field(None, description="会话 ID，为空则创建新会话")
    workflow_key: str = Field(..., description="工作流 key")
    message: str = Field(..., description="用户消息")
    dsl: Optional[Dict[str, Any]] = Field(None, description="当前 DSL（可选，用于上下文）")


class ChatMessageResponse(BaseModel):
    """发送消息响应"""
    conversation_id: str = Field(..., description="会话 ID")
    status: ConversationStatus = Field(..., description="当前状态")
    reply: str = Field(..., description="助手回复")
    edit_instruction: Optional[EditInstruction] = Field(None, description="结构化指令（信息充足时）")
    confirmation_required: bool = Field(False, description="是否需要确认")
    warnings: List[str] = Field(default_factory=list, description="风险提示")
    is_high_risk: bool = Field(False, description="是否为高风险操作")


class ConfirmEditRequest(BaseModel):
    """确认修改请求"""
    conversation_id: str = Field(..., description="会话 ID")
    confirm: bool = Field(..., description="是否确认执行")
    patch: Optional[List[Dict[str, Any]]] = Field(None, description="前端已确认的 patch（可选）")
    patch_summary: Optional[str] = Field(None, description="前端预览摘要（可选）")


class ConfirmEditResponse(BaseModel):
    """确认修改响应"""
    success: bool = Field(..., description="是否成功")
    conversation_id: str = Field(..., description="会话 ID")
    status: ConversationStatus = Field(..., description="执行后状态")
    message: str = Field(..., description="结果消息")
    patch_summary: Optional[str] = Field(None, description="Patch 摘要")
    validation_result: Optional[Dict[str, Any]] = Field(None, description="校验结果")
    error: Optional[str] = Field(None, description="错误信息")
    error_class: Optional[str] = Field(None, description="错误分类（Phase D）")


class ConversationMessageItem(BaseModel):
    """会话消息项"""
    id: str
    role: str  # user / agent / system
    content: str
    plan_json: Optional[Dict[str, Any]] = None
    patch_json: Optional[Dict[str, Any]] = None
    apply_result_json: Optional[Dict[str, Any]] = None
    created_at: str


class ConversationDetailResponse(BaseModel):
    """会话详情响应"""
    conversation_id: str
    workflow_key: str
    title: str
    status: ConversationStatus
    stage: Optional[ExecutionStage] = Field(None, description="执行阶段（Phase D）")
    messages: List[ConversationMessageItem]
    current_instruction: Optional[EditInstruction] = None
    created_at: str
    updated_at: str


class ExecutionLogItem(BaseModel):
    """执行日志项（Phase D）"""
    timestamp: str
    stage: ExecutionStage
    action: str
    input: Optional[Dict[str, Any]] = None
    output: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    duration_ms: Optional[int] = None


class ReplayResponse(BaseModel):
    """回放响应（Phase D）"""
    conversation_id: str
    logs: List[ExecutionLogItem]
    summary: Dict[str, Any]


# =============================================================================
# System Prompt Loading (Phase B)
# =============================================================================

def _load_conversation_system_prompt() -> str:
    """加载 Conversation Agent System Prompt"""
    prompt_path = Path(__file__).resolve().parents[2] / "prompts" / "conversation_agent.txt"
    if prompt_path.exists():
        return prompt_path.read_text(encoding='utf-8')
    # Fallback 内联 prompt
    return """你是 DSL2Py 工作流修改的需求工程师。

你的职责是理解用户需求、澄清模糊上下文、在信息充分时生成结构化的 EditInstruction JSON。

## 高风险操作判定
以下操作必须要求用户确认：
- 删除节点
- 修改 Judge 分支条件
- 批量删除边（>3条）

## 输出格式
信息充分后，输出以下 JSON：
{
  "workflow_key": "工作流唯一标识",
  "goal": "目标变更描述",
  "constraints": ["约束1", "约束2"],
  "selection": {"node_ids": [], "edge_ids": []},
  "confirmation_required": true/false,
  "acceptance_criteria": ["验收标准"]
}

信息不充分时，使用自然语言提问。
"""


# =============================================================================
# High-Risk Detection (Phase C)
# =============================================================================

def _is_high_risk_operation(message: str, patch: Optional[List[Dict[str, Any]]] = None) -> Tuple[bool, List[str]]:
    """检测是否为高风险操作

    Returns:
        (is_high_risk, warnings)
    """
    warnings = []
    msg_lower = message.lower()

    # 关键词检测
    if any(kw in msg_lower for kw in HIGH_RISK_KEYWORDS):
        warnings.append("⚠️ 检测到删除操作，这是不可逆的高风险操作")
        warnings.append("删除节点会同时删除所有相关边")

    # Patch 内容检测
    if patch:
        remove_count = sum(1 for op in patch if op.get("op") == "remove_node")
        if remove_count > 0:
            warnings.append(f"本次修改将删除 {remove_count} 个节点")

        batch_edge_remove = sum(1 for op in patch if op.get("op") == "remove_edge")
        if batch_edge_remove > 3:
            warnings.append(f"⚠️ 批量删除边（{batch_edge_remove}条），风险较高")

    return len(warnings) > 0, warnings


def _detect_risk_from_goal(goal: str) -> Tuple[bool, List[str]]:
    """从 goal 描述检测风险"""
    warnings = []
    goal_lower = goal.lower()

    if "judge" in goal_lower and ("改" in goal_lower or "修改" in goal_lower):
        warnings.append("⚠️ 修改 Judge 节点分支条件可能影响工作流走向")

    if "删除" in goal or "移除" in goal:
        warnings.append("⚠️ 删除操作不可逆，请确认已备份重要数据")

    return len(warnings) > 0, warnings


# =============================================================================
# Context Management (Phase B)
# =============================================================================

def _build_context_for_llm(
    workflow_key: str,
    dsl: Optional[Dict[str, Any]],
    conversation_history: List[Dict[str, Any]],
    current_message: str
) -> str:
    """构建 LLM 上下文

    Phase B: 实现多轮上下文裁剪策略
    - 保留最近 N 轮
    - 提取长期约束（如用户说"不要改XXX"）
    """
    lines = []
    lines.append(f"## 当前会话")
    lines.append(f"workflow_key: {workflow_key}")

    # 添加 DSL 摘要（如果提供）
    if dsl:
        workflow_obj = dsl.get("workflow", {}) if isinstance(dsl, dict) else {}
        graph = workflow_obj.get("graph", {}) if isinstance(workflow_obj, dict) else {}
        nodes = graph.get("nodes", []) if isinstance(graph, dict) else []
        edges = graph.get("edges", []) if isinstance(graph, dict) else []
        lines.append(f"当前工作流有 {len(nodes)} 个节点")
        lines.append(f"当前工作流有 {len(edges)} 条连线")
        node_types = {}
        for n in nodes:
            t = n.get("type", "unknown")
            node_types[t] = node_types.get(t, 0) + 1
        lines.append(f"节点类型分布: {node_types}")

        # 给 LLM 提供可用的节点/连线明细，避免“看不到工作流内容”的误判
        if nodes:
            lines.append("\n## 节点清单（最多 30 个）")
            for n in nodes[:30]:
                nid = n.get("id", "")
                nname = n.get("name", "") or nid
                ntype = n.get("type", "unknown")
                lines.append(f"- id={nid}, name={nname}, type={ntype}")
            if len(nodes) > 30:
                lines.append(f"- ... 其余 {len(nodes) - 30} 个节点已省略")

        if edges:
            lines.append("\n## 连线清单（最多 40 条）")
            for e in edges[:40]:
                eid = e.get("id", "")
                src = e.get("source", "")
                tgt = e.get("target", "")
                src_h = e.get("source_handle") or e.get("sourceHandle") or ""
                tgt_h = e.get("target_handle") or e.get("targetHandle") or ""
                handle_desc = f", source_handle={src_h}, target_handle={tgt_h}" if (src_h or tgt_h) else ""
                lines.append(f"- id={eid}, {src} -> {tgt}{handle_desc}")
            if len(edges) > 40:
                lines.append(f"- ... 其余 {len(edges) - 40} 条连线已省略")

        # 附带 DSL 原文片段（截断），让 Agent 能看到关键配置细节
        try:
            dsl_raw = json.dumps(dsl, ensure_ascii=False)
            max_chars = 12000
            if len(dsl_raw) > max_chars:
                dsl_raw = dsl_raw[:max_chars] + "...(truncated)"
            lines.append("\n## DSL 原文片段（JSON）")
            lines.append(dsl_raw)
        except Exception:
            pass

    # 提取长期约束
    long_term_constraints = []
    for msg in conversation_history:
        content = msg.get("content", "")
        if any(kw in content.lower() for kw in ["不要", "禁止", "不要改", "不能改", "保留"]):
            if "constraint" not in content.lower():
                long_term_constraints.append(content)

    if long_term_constraints:
        lines.append("\n## 用户明确约束（长期有效）")
        for c in long_term_constraints[-3:]:  # 最多3条
            lines.append(f"- {c}")

    # 最近对话历史
    recent_history = conversation_history[-(MAX_CONTEXT_MESSAGES * 2):]
    if recent_history:
        lines.append("\n## 最近对话")
        for msg in recent_history:
            role = msg.get("role", "unknown")
            content = msg.get("content", "")[:200]  # 截断过长内容
            lines.append(f"[{role}]: {content}")

    lines.append(f"\n## 用户最新消息")
    lines.append(f"{current_message}")

    lines.append("\n请分析用户需求，生成 EditInstruction JSON 或提问。")

    return "\n".join(lines)


def _truncate_history(history: List[Dict[str, Any]], max_messages: int = MAX_CONTEXT_MESSAGES) -> List[Dict[str, Any]]:
    """裁剪历史消息，保留系统消息 + 最近 N 轮"""
    if len(history) <= max_messages * 2:
        return history

    # 保留所有系统消息 + 最近的消息
    system_msgs = [m for m in history if m.get("role") == "system"]
    other_msgs = [m for m in history if m.get("role") != "system"]

    # 摘要早期对话
    truncated = other_msgs[:-max_messages]
    kept = other_msgs[-max_messages:]

    if truncated:
        summary = {
            "role": "system",
            "content": f"[早期对话已省略，共 {len(truncated)} 条消息]",
            "created_at": kept[0].get("created_at") if kept else None
        }
        return system_msgs + [summary] + kept

    return system_msgs + kept


# =============================================================================
# LLM Output Parsing (Phase B)
# =============================================================================

def _parse_llm_json_response(response: str) -> Tuple[Optional[Dict[str, Any]], str]:
    """解析 LLM JSON 响应

    Returns:
        (parsed_json, error_message)
    """
    # 尝试提取 JSON（去除 markdown 代码块）
    json_str = response.strip()

    # 去除 ```json 和 ``` 标记
    json_str = re.sub(r'^```json\s*', '', json_str, flags=re.MULTILINE)
    json_str = re.sub(r'^```\s*$', '', json_str, flags=re.MULTILINE)
    json_str = json_str.strip()

    try:
        parsed = json.loads(json_str)
        if isinstance(parsed, dict) and "workflow_key" in parsed:
            return parsed, ""
        else:
            return None, "LLM 输出缺少 workflow_key 字段"
    except json.JSONDecodeError as e:
        # 尝试在文本中查找 JSON 对象
        match = re.search(r'\{[^{}]*"workflow_key"[^{}]*\}', json_str, re.DOTALL)
        if match:
            try:
                return json.loads(match.group()), ""
            except:
                pass
        return None, f"JSON 解析失败: {e}"


# =============================================================================
# Conversation Agent with LLM (Phase B)
# =============================================================================

async def _conversation_agent_llm(
    message: str,
    workflow_key: str,
    dsl: Optional[Dict[str, Any]],
    conversation_history: List[Dict[str, Any]]
) -> Tuple[str, Optional[EditInstruction], bool, List[str]]:
    """真实的 LLM Conversation Agent

    Phase B: 接入 LLM
    """
    from backend.utils.llm_client import LLMClient
    import configparser
    from pathlib import Path

    # 获取 LLM 客户端
    cfg = configparser.ConfigParser()
    cfg.read(Path(__file__).resolve().parents[3] / "config.ini", encoding='utf-8')

    dashscope = os.getenv("DASHSCOPE_API_KEY") or cfg.get('dashscope', 'api_key', fallback=None)
    base_url = cfg.get('dashscope', 'base_url', fallback='https://dashscope.aliyuncs.com/compatible-mode/v1')
    if not dashscope:
        # Fallback to mock if no API key
        return await _mock_conversation_agent(message, workflow_key, dsl, conversation_history)

    client = LLMClient(api_key=dashscope, base_url=base_url, default_model=CHAT_AGENT_MODEL)

    # 加载 system prompt
    system_prompt = _load_conversation_system_prompt()

    # 构建上下文
    context = _build_context_for_llm(workflow_key, dsl, conversation_history, message)

    # 调用 LLM
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": context}
    ]

    try:
        response = client.chat(
            messages=messages,
            model=CHAT_AGENT_MODEL,
            extra_body={"enable_thinking": False},
        )
        logger.info(f"Conversation Agent LLM response: {response[:500]}...")

        # 解析响应
        parsed, error = _parse_llm_json_response(response)

        if error or not parsed:
            # LLM 没有返回有效 JSON，可能是提问或解释
            return response.strip(), None, False, []

        # 验证必需字段
        if not parsed.get("workflow_key"):
            parsed["workflow_key"] = workflow_key

        # 检测高风险
        is_high_risk, risk_warnings = _detect_risk_from_goal(parsed.get("goal", ""))

        # 构建 EditInstruction
        instruction = EditInstruction(
            workflow_key=parsed.get("workflow_key", workflow_key),
            goal=parsed.get("goal", ""),
            constraints=parsed.get("constraints", []),
            selection=EditInstructionSelection(
                node_ids=parsed.get("selection", {}).get("node_ids"),
                edge_ids=parsed.get("selection", {}).get("edge_ids")
            ) if parsed.get("selection") else None,
            confirmation_required=is_high_risk or parsed.get("confirmation_required", False),
            acceptance_criteria=parsed.get("acceptance_criteria", [])
        )

        # 构建回复
        reply = f"已理解您的需求：{instruction.goal}\n\n"
        if instruction.constraints:
            reply += f"约束：{', '.join(instruction.constraints)}\n"
        if risk_warnings:
            reply += "\n" + "\n".join(risk_warnings) + "\n"
        reply += f"\n是否确认执行此修改？"

        return reply, instruction, instruction.confirmation_required, risk_warnings

    except Exception as e:
        logger.error(f"Conversation Agent LLM failed: {e}")
        # Fallback to mock
        return await _mock_conversation_agent(message, workflow_key, dsl, conversation_history)


# Keep mock for Phase A fallback
async def _mock_conversation_agent(
    message: str,
    workflow_key: str,
    dsl: Optional[Dict[str, Any]],
    conversation_history: List[Dict[str, Any]]
) -> Tuple[str, Optional[EditInstruction], bool, List[str]]:
    """Mock Conversation Agent - Phase A"""
    msg_lower = message.lower()

    if any(kw in msg_lower for kw in ["模型", "model", "改成", "改为"]):
        instruction = EditInstruction(
            workflow_key=workflow_key,
            goal=f"修改 LLM 节点模型：{message}",
            constraints=["保留现有节点配置", "不要删除分支"],
            selection=EditInstructionSelection(node_ids=["LLM_node"]),
            confirmation_required=True,
            acceptance_criteria=["DSL 校验通过"]
        )
        reply = f"已理解您的需求：修改 LLM 模型。是否确认执行以下变更？\n\n目标：{instruction.goal}\n约束：{', '.join(instruction.constraints)}"
        return reply, instruction, True, []

    elif any(kw in msg_lower for kw in ["添加", "新增", "加一个"]):
        instruction = EditInstruction(
            workflow_key=workflow_key,
            goal=f"新增节点：{message}",
            constraints=["连接到现有流程", "保持 DSL 结构完整"],
            confirmation_required=True,
            acceptance_criteria=["DSL 校验通过", "新节点已连接"]
        )
        reply = f"好的，我将为工作流添加新节点。是否确认执行？\n\n目标：{instruction.goal}"
        return reply, instruction, True, []

    elif any(kw in msg_lower for kw in ["删除", "移除"]):
        instruction = EditInstruction(
            workflow_key=workflow_key,
            goal=f"删除节点：{message}",
            constraints=["删除前请确认", "相关边也会一并删除"],
            confirmation_required=True,
            acceptance_criteria=["DSL 校验通过"]
        )
        reply = f"⚠️ 高风险操作：删除节点。请确认是否继续？\n\n目标：{instruction.goal}"
        warnings = ["删除节点是不可逆操作，请谨慎确认"]
        return reply, instruction, True, warnings

    else:
        reply = "我需要更多信息才能生成修改指令。请描述您想要进行的具体修改，例如：\n- 把评分模型改成 qwen-max\n- 添加一个后处理节点\n- 删除某个节点"
        return reply, None, False, []


# =============================================================================
# Execution with Retry (Phase D)
# =============================================================================

async def _execute_with_retry(
    func,
    *args,
    max_retries: int = MAX_RETRIES,
    **kwargs
) -> Tuple[Any, Optional[str]]:
    """带重试的执行

    Phase D: 失败重试与错误分类

    Returns:
        (result, error_class)
    """
    error_class = None

    for attempt in range(max_retries):
        try:
            result = await func(*args, **kwargs)
            return result, None
        except Exception as e:
            logger.warning(f"Attempt {attempt + 1}/{max_retries} failed: {e}")
            error_class = _classify_error(e)
            if attempt < max_retries - 1:
                import asyncio
                await asyncio.sleep(RETRY_DELAY * (attempt + 1))

    return None, error_class


def _classify_error(error: Exception) -> str:
    """错误分类"""
    error_msg = str(error).lower()

    if "not found" in error_msg or "不存在" in error_msg:
        return "NOT_FOUND"
    elif "validation" in error_msg or "校验" in error_msg:
        return "VALIDATION_ERROR"
    elif "timeout" in error_msg or "超时" in error_msg:
        return "TIMEOUT"
    elif "permission" in error_msg or "权限" in error_msg:
        return "PERMISSION_DENIED"
    elif "conflict" in error_msg or "冲突" in error_msg:
        return "CONFLICT"
    else:
        return "INTERNAL_ERROR"


# =============================================================================
# Logging (Phase D)
# =============================================================================

def _log_execution(
    conversation_id: str,
    stage: ExecutionStage,
    action: str,
    input_data: Optional[Dict[str, Any]] = None,
    output_data: Optional[Dict[str, Any]] = None,
    error: Optional[str] = None,
    duration_ms: Optional[int] = None
) -> None:
    """记录执行日志（Phase D）

    全链路记录：conversation -> instruction -> patch -> commit
    """
    from backend.db.models import AppLog
    import uuid

    session = _get_db_session()
    try:
        log_entry = AppLog(
            id=uuid.uuid4(),
            level="INFO" if not error else "ERROR",
            logger="chat_agent",
            message=f"[{conversation_id}] {stage.value}: {action}",
            module="chat",
            func_name=stage.value,
            extra_json={
                "conversation_id": conversation_id,
                "stage": stage.value,
                "action": action,
                "input": input_data,
                "output": output_data,
                "error": error,
                "duration_ms": duration_ms
            }
        )
        session.add(log_entry)
        session.commit()
        logger.info(f"Execution log recorded: {stage.value} - {action}")
    except Exception as e:
        logger.error(f"Failed to record execution log: {e}")
        session.rollback()
    finally:
        session.close()


# =============================================================================
# Database Operations
# =============================================================================

def _get_db_session():
    """获取数据库会话"""
    return _SESSION_LOCAL()


def _parse_conversation_uuid(conversation_id: str) -> UUID:
    """Parse and validate conversation UUID."""
    try:
        return UUID(conversation_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid conversation_id format")


def _normalize_conversation_status(raw_status: Optional[str]) -> ConversationStatus:
    """Map persisted status values to current enum safely."""
    if raw_status:
        try:
            return ConversationStatus(raw_status)
        except ValueError:
            if raw_status == "active":
                return ConversationStatus.COLLECTING
            if raw_status == "closed":
                return ConversationStatus.DONE
    return ConversationStatus.COLLECTING


def _get_or_create_conversation(
    conversation_id: Optional[str],
    workflow_key: str
) -> Dict[str, Any]:
    """获取或创建会话"""
    from backend.db.models import AgentConversation, AgentMessage

    session = _get_db_session()
    try:
        if conversation_id:
            conv_id = _parse_conversation_uuid(conversation_id)
            conv = session.query(AgentConversation).filter(
                AgentConversation.id == conv_id
            ).first()
            if not conv:
                raise HTTPException(status_code=404, detail="会话不存在")
        else:
            # 创建新会话
            conv = AgentConversation(
                workflow_key=workflow_key,
                title=f"Chat {workflow_key}",
                status=ConversationStatus.COLLECTING.value
            )
            session.add(conv)
            session.flush()

            # 创建初始系统消息
            sys_msg = AgentMessage(
                conversation_id=conv.id,
                role="system",
                content="对话助手已启动，请描述您的需求。"
            )
            session.add(sys_msg)
            session.commit()

        return {
            "id": str(conv.id),
            "workflow_key": conv.workflow_key,
            "title": conv.title,
            "status": conv.status
        }
    finally:
        session.close()


def _save_message(
    conversation_id: str,
    role: str,
    content: str,
    plan_json: Optional[Dict[str, Any]] = None,
    patch_json: Optional[Dict[str, Any]] = None,
    apply_result_json: Optional[Dict[str, Any]] = None
) -> None:
    """保存消息到数据库"""
    from backend.db.models import AgentConversation, AgentMessage

    session = _get_db_session()
    try:
        conv_id = _parse_conversation_uuid(conversation_id)
        conv = session.query(AgentConversation).filter(
            AgentConversation.id == conv_id
        ).first()
        if not conv:
            return

        msg = AgentMessage(
            conversation_id=conv.id,
            role=role,
            content=content,
            plan_json=plan_json,
            patch_json=patch_json,
            apply_result_json=apply_result_json
        )
        session.add(msg)
        conv.updated_at = datetime.utcnow()
        session.commit()
    finally:
        session.close()


def _update_conversation_status(conversation_id: str, status: ConversationStatus) -> None:
    """更新会话状态"""
    from backend.db.models import AgentConversation

    session = _get_db_session()
    try:
        conv_id = _parse_conversation_uuid(conversation_id)
        conv = session.query(AgentConversation).filter(
            AgentConversation.id == conv_id
        ).first()
        if conv:
            conv.status = status.value
            conv.updated_at = datetime.utcnow()
            session.commit()
    finally:
        session.close()


def _get_conversation_messages(conversation_id: str) -> List[Dict[str, Any]]:
    """获取会话消息"""
    from backend.db.models import AgentMessage

    session = _get_db_session()
    try:
        conv_id = _parse_conversation_uuid(conversation_id)
        msgs = session.query(AgentMessage).filter(
            AgentMessage.conversation_id == conv_id
        ).order_by(AgentMessage.created_at).all()

        return [
            {
                "id": str(m.id),
                "role": m.role,
                "content": m.content,
                "plan_json": m.plan_json,
                "patch_json": m.patch_json,
                "apply_result_json": m.apply_result_json,
                "created_at": m.created_at.isoformat() if m.created_at else None
            }
            for m in msgs
        ]
    finally:
        session.close()


def _resolve_dsl_for_chat(workflow_key: str, request_dsl: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """优先使用前端传入 DSL；缺失时从仓库按 workflow_key 拉取最新 DSL。"""
    if isinstance(request_dsl, dict) and request_dsl:
        return request_dsl

    try:
        from backend.db.repositories import get_repository
        repo = get_repository()
        workflow = repo.get_workflow(workflow_key)
        if workflow and isinstance(workflow.dsl, dict) and workflow.dsl:
            logger.info(f"Resolved DSL from repository for workflow_key={workflow_key}")
            return workflow.dsl
    except Exception as e:
        logger.warning(f"Failed to resolve DSL from repository for {workflow_key}: {e}")

    return request_dsl


def _get_execution_logs(conversation_id: str) -> List[Dict[str, Any]]:
    """获取执行日志（Phase D）"""
    from backend.db.models import AppLog
    from sqlalchemy import and_

    session = _get_db_session()
    try:
        logs = session.query(AppLog).filter(
            and_(
                AppLog.logger == "chat_agent",
                AppLog.extra_json.op('->>')('conversation_id') == conversation_id
            )
        ).order_by(AppLog.created_at).all()

        return [
            {
                "timestamp": log.created_at.isoformat() if log.created_at else None,
                "stage": log.extra_json.get("stage") if log.extra_json else None,
                "action": log.extra_json.get("action") if log.extra_json else None,
                "input": log.extra_json.get("input") if log.extra_json else None,
                "output": log.extra_json.get("output") if log.extra_json else None,
                "error": log.extra_json.get("error") if log.extra_json else None,
                "duration_ms": log.extra_json.get("duration_ms") if log.extra_json else None
            }
            for log in logs
        ]
    finally:
        session.close()


# =============================================================================
# DSL Agent Calling
# =============================================================================

async def _call_dsl_agent_plan(
    message: str,
    dsl: Dict[str, Any],
    selection: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """调用 /editor/agent/plan"""
    import time
    from backend.api.routes.agent import AGENT_SYSTEM_PROMPT, DSL_AGENT_MODEL, _get_llm_client

    start_time = time.time()
    context = {
        "message": message,
        "dsl": json.dumps(dsl, ensure_ascii=False, indent=2),
        "selection": selection,
    }

    messages = [
        {"role": "system", "content": AGENT_SYSTEM_PROMPT},
        {"role": "user", "content": json.dumps(context, ensure_ascii=False)}
    ]

    try:
        response = _get_llm_client().chat(
            messages=messages,
            model=DSL_AGENT_MODEL,
            extra_body={"enable_thinking": False},
        )
        result = json.loads(response)
        duration_ms = int((time.time() - start_time) * 1000)
        logger.info(f"DSL agent plan completed in {duration_ms}ms")
        return result
    except Exception as e:
        logger.error(f"DSL agent plan failed: {e}")
        raise HTTPException(status_code=500, detail=f"生成 patch 失败: {e}")


async def _call_dsl_agent_apply(
    dsl: Dict[str, Any],
    patch: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """调用 /editor/agent/apply"""
    from backend.api.routes.agent import _apply_patch, _validate_dsl

    try:
        new_dsl = _apply_patch(dsl, patch)
        validation = _validate_dsl(new_dsl)

        if not validation["valid"]:
            return {
                "success": False,
                "dsl": dsl,
                "validation": validation,
                "error": "Patch 应用后校验失败"
            }

        return {
            "success": True,
            "dsl": new_dsl,
            "validation": validation
        }
    except Exception as e:
        return {
            "success": False,
            "dsl": dsl,
            "validation": {"valid": False, "errors": [str(e)]},
            "error": str(e)
        }


async def _call_dsl_agent_commit(
    workflow_key: str,
    dsl: Dict[str, Any],
    layout: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """调用 /editor/agent/commit"""
    from backend.db.repositories import get_repository

    repo = get_repository()
    try:
        result = repo.save_workflow(
            workflow_key=workflow_key,
            name=workflow_key,
            dsl=dsl,
            layout=layout,
            change_summary="Chat agent commit",
            change_source="chat_agent"
        )
        return {"success": True, "message": "Workflow saved successfully"}
    except Exception as e:
        return {"success": False, "message": str(e)}


# =============================================================================
# API Routes
# =============================================================================

@router.post("/message", response_model=ChatMessageResponse)
async def send_message(request: ChatMessageRequest):
    """发送消息到对话助手

    Phase A: Mock Agent
    Phase B: LLM Agent
    Phase C: Risk detection
    """
    import time
    start_time = time.time()

    logger.info(f"[Phase B] Chat message: conversation_id={request.conversation_id}, workflow_key={request.workflow_key}")

    # 获取或创建会话
    conversation = _get_or_create_conversation(request.conversation_id, request.workflow_key)
    conversation_id = conversation["id"]

    # 保存用户消息
    _save_message(conversation_id, "user", request.message)

    # 获取并裁剪历史消息
    history = _get_conversation_messages(conversation_id)
    truncated_history = _truncate_history(history)

    effective_dsl = _resolve_dsl_for_chat(request.workflow_key, request.dsl)

    # Phase B: 调用 LLM Conversation Agent
    reply, edit_instruction, confirmation_required, warnings = await _conversation_agent_llm(
        message=request.message,
        workflow_key=request.workflow_key,
        dsl=effective_dsl,
        conversation_history=truncated_history
    )

    # Phase C: 高风险检测
    is_high_risk = False
    if edit_instruction:
        risk_detected, risk_warnings = _detect_risk_from_goal(edit_instruction.goal)
        if risk_detected:
            is_high_risk = True
            warnings.extend(risk_warnings)
            edit_instruction.confirmation_required = True

    effective_confirmation_required = bool(
        edit_instruction and edit_instruction.confirmation_required
    )

    # 保存助手回复
    plan_json = edit_instruction.model_dump() if edit_instruction else None
    _save_message(conversation_id, "agent", reply, plan_json=plan_json)

    # 确定状态
    if edit_instruction and effective_confirmation_required:
        status = ConversationStatus.PENDING_CONFIRM
    elif edit_instruction:
        status = ConversationStatus.READY_TO_PLAN
    else:
        status = ConversationStatus.COLLECTING

    _update_conversation_status(conversation_id, status)

    # Phase D: 记录日志
    duration_ms = int((time.time() - start_time) * 1000)
    _log_execution(
        conversation_id=conversation_id,
        stage=ExecutionStage.PLANNING if edit_instruction else ExecutionStage.IDLE,
        action="send_message",
        input_data={"message": request.message, "workflow_key": request.workflow_key},
        output_data={"reply": reply[:200], "has_instruction": edit_instruction is not None},
        duration_ms=duration_ms
    )

    return ChatMessageResponse(
        conversation_id=conversation_id,
        status=status,
        reply=reply,
        edit_instruction=edit_instruction,
        confirmation_required=effective_confirmation_required,
        warnings=warnings,
        is_high_risk=is_high_risk
    )


@router.post("/confirm-edit", response_model=ConfirmEditResponse)
async def confirm_edit(request: ConfirmEditRequest):
    """确认修改并执行

    Phase A: 基本流程
    Phase C: 高风险确认
    Phase D: 全链路日志 + 重试
    """
    import time
    start_time = time.time()

    conversation_id = request.conversation_id
    logger.info(f"[Phase D] Confirm edit: conversation_id={conversation_id}, confirm={request.confirm}")

    # Phase C: 检查高风险
    messages = _get_conversation_messages(conversation_id)
    last_instruction = None
    for msg in reversed(messages):
        if msg.get("plan_json") and "workflow_key" in msg["plan_json"]:
            last_instruction = msg["plan_json"]
            break

    if last_instruction:
        is_high_risk, _ = _detect_risk_from_goal(last_instruction.get("goal", ""))
        if is_high_risk:
            _log_execution(
                conversation_id=conversation_id,
                stage=ExecutionStage.IDLE,
                action="high_risk_operation",
                input_data={"instruction": last_instruction},
                output_data={"confirmed": request.confirm}
            )

    if not request.confirm:
        _update_conversation_status(conversation_id, ConversationStatus.COLLECTING)
        _save_message(conversation_id, "agent", "已取消修改。请问还有什么需要帮助的？")
        return ConfirmEditResponse(
            success=False,
            conversation_id=conversation_id,
            status=ConversationStatus.COLLECTING,
            message="用户取消执行"
        )

    if not last_instruction:
        raise HTTPException(status_code=400, detail="没有待执行的修改指令")

    workflow_key = last_instruction.get("workflow_key")
    if not workflow_key:
        raise HTTPException(status_code=400, detail="指令缺少 workflow_key")

    _update_conversation_status(conversation_id, ConversationStatus.EXECUTING)

    try:
        # 1. 获取当前 DSL
        from backend.db.repositories import get_repository
        repo = get_repository()
        workflow = repo.get_workflow(workflow_key)

        if not workflow:
            raise HTTPException(status_code=404, detail=f"Workflow not found: {workflow_key}")

        current_dsl = workflow.dsl or {}

        # 2. Plan（优先使用前端已确认 patch，避免重复规划导致“预览与执行不一致”）
        _update_conversation_status(conversation_id, ConversationStatus.EXECUTING)
        provided_patch = request.patch if isinstance(request.patch, list) and request.patch else None

        if provided_patch:
            patch = provided_patch
            patch_summary = request.patch_summary or last_instruction.get("goal", "")
            _log_execution(
                conversation_id,
                ExecutionStage.PLANNING,
                "plan_use_client_patch",
                input_data={"goal": last_instruction.get("goal")},
                output_data={"patch_count": len(patch), "summary": patch_summary}
            )
        else:
            _log_execution(conversation_id, ExecutionStage.PLANNING, "plan_start",
                          input_data={"goal": last_instruction.get("goal")})

            plan_result, plan_error = await _execute_with_retry(
                _call_dsl_agent_plan,
                message=last_instruction.get("goal", ""),
                dsl=current_dsl,
                selection=last_instruction.get("selection")
            )

            if plan_error or not plan_result:
                _log_execution(conversation_id, ExecutionStage.PLANNING, "plan_failed", error=plan_error)
                raise HTTPException(status_code=500, detail=f"生成 patch 失败: {plan_error}")

            patch = plan_result.get("patch", [])
            patch_summary = plan_result.get("summary", "")

            _log_execution(conversation_id, ExecutionStage.PLANNING, "plan_success",
                          output_data={"patch_count": len(patch), "summary": patch_summary})

        # 3. Apply with retry
        _log_execution(conversation_id, ExecutionStage.APPLYING, "apply_start",
                      input_data={"patch": patch})

        apply_result, apply_error = await _execute_with_retry(
            _call_dsl_agent_apply,
            dsl=current_dsl,
            patch=patch
        )

        if apply_error:
            _log_execution(conversation_id, ExecutionStage.APPLYING, "apply_failed", error=apply_error)

        if not apply_result or not apply_result.get("success"):
            _update_conversation_status(conversation_id, ConversationStatus.FAILED)
            error_msg = apply_result.get("error", "Unknown error") if apply_result else apply_error
            _save_message(conversation_id, "agent", f"修改失败：{error_msg}",
                         patch_json=patch, apply_result_json=apply_result)
            return ConfirmEditResponse(
                success=False,
                conversation_id=conversation_id,
                status=ConversationStatus.FAILED,
                message=f"Patch 应用失败：{error_msg}",
                validation_result=apply_result.get("validation") if apply_result else None,
                error=error_msg,
                error_class=apply_error
            )

        _log_execution(conversation_id, ExecutionStage.APPLYING, "apply_success",
                      output_data={"validation": apply_result.get("validation")})

        new_dsl = apply_result.get("dsl", current_dsl)
        layout = workflow.layout if hasattr(workflow, 'layout') else None

        # 4. Commit with retry
        _log_execution(conversation_id, ExecutionStage.COMMITTING, "commit_start",
                      input_data={"workflow_key": workflow_key})

        commit_result, commit_error = await _execute_with_retry(
            _call_dsl_agent_commit,
            workflow_key=workflow_key,
            dsl=new_dsl,
            layout=layout
        )

        if not commit_result or not commit_result.get("success"):
            _update_conversation_status(conversation_id, ConversationStatus.FAILED)
            error_msg = commit_result.get("message") if commit_result else commit_error
            _log_execution(conversation_id, ExecutionStage.COMMITTING, "commit_failed", error=error_msg)
            return ConfirmEditResponse(
                success=False,
                conversation_id=conversation_id,
                status=ConversationStatus.FAILED,
                message=f"保存失败：{error_msg}",
                patch_summary=patch_summary,
                error=error_msg,
                error_class=commit_error
            )

        _log_execution(conversation_id, ExecutionStage.COMMITTING, "commit_success")

        # 成功
        _update_conversation_status(conversation_id, ConversationStatus.DONE)
        _save_message(conversation_id, "agent",
                     f"✅ 修改已成功提交！\n\n摘要：{patch_summary}",
                     patch_json=patch, apply_result_json=apply_result)

        total_duration = int((time.time() - start_time) * 1000)
        _log_execution(conversation_id, ExecutionStage.IDLE, "execution_complete",
                      output_data={"patch_count": len(patch)},
                      duration_ms=total_duration)

        return ConfirmEditResponse(
            success=True,
            conversation_id=conversation_id,
            status=ConversationStatus.DONE,
            message="修改已成功保存",
            patch_summary=patch_summary,
            validation_result=apply_result.get("validation")
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Confirm edit failed: {e}")
        error_class = _classify_error(e)
        _update_conversation_status(conversation_id, ConversationStatus.FAILED)
        _log_execution(conversation_id, ExecutionStage.IDLE, "execution_failed",
                      error=str(e))
        return ConfirmEditResponse(
            success=False,
            conversation_id=conversation_id,
            status=ConversationStatus.FAILED,
            message=f"执行失败：{str(e)}",
            error=str(e),
            error_class=error_class
        )


@router.get("/conversation/{conversation_id}", response_model=ConversationDetailResponse)
async def get_conversation(conversation_id: str):
    """获取会话详情"""
    from backend.db.models import AgentConversation

    session = _get_db_session()
    try:
        conv_id = _parse_conversation_uuid(conversation_id)
        conv = session.query(AgentConversation).filter(
            AgentConversation.id == conv_id
        ).first()

        if not conv:
            raise HTTPException(status_code=404, detail="会话不存在")

        messages = _get_conversation_messages(conversation_id)

        # 找到当前指令
        current_instruction = None
        for msg in reversed(messages):
            if msg.get("plan_json") and "workflow_key" in msg["plan_json"]:
                current_instruction = msg["plan_json"]
                break

        return ConversationDetailResponse(
            conversation_id=str(conv.id),
            workflow_key=conv.workflow_key or "",
            title=conv.title,
            status=_normalize_conversation_status(conv.status),
            messages=[ConversationMessageItem(**m) for m in messages],
            current_instruction=EditInstruction(**current_instruction) if current_instruction else None,
            created_at=conv.created_at.isoformat() if conv.created_at else "",
            updated_at=conv.updated_at.isoformat() if conv.updated_at else ""
        )
    finally:
        session.close()


@router.get("/conversation/{conversation_id}/replay", response_model=ReplayResponse)
async def replay_conversation(conversation_id: str):
    """回放会话执行过程（Phase D）

    用于排障和问题诊断
    """
    # 检查会话存在
    messages = _get_conversation_messages(conversation_id)
    if not messages:
        raise HTTPException(status_code=404, detail="会话不存在")

    # 获取执行日志
    logs = _get_execution_logs(conversation_id)

    # 构建摘要
    last_msg = messages[-1] if messages else {}
    summary = {
        "total_messages": len(messages),
        "total_logs": len(logs),
        "last_status": last_msg.get("role", "unknown"),
        "has_instruction": any(m.get("plan_json") for m in messages)
    }

    return ReplayResponse(
        conversation_id=conversation_id,
        logs=[ExecutionLogItem(**log) for log in logs],
        summary=summary
    )


@router.get("/conversations", response_model=List[ConversationDetailResponse])
async def list_conversations():
    """列出所有会话（Phase D）"""
    from backend.db.models import AgentConversation

    session = _get_db_session()
    try:
        convs = session.query(AgentConversation).order_by(
            AgentConversation.updated_at.desc()
        ).limit(50).all()

        result = []
        for conv in convs:
            messages = _get_conversation_messages(str(conv.id))
            current_instruction = None
            for msg in reversed(messages):
                if msg.get("plan_json") and "workflow_key" in msg["plan_json"]:
                    current_instruction = msg["plan_json"]
                    break

            result.append(ConversationDetailResponse(
                conversation_id=str(conv.id),
                workflow_key=conv.workflow_key or "",
                title=conv.title,
                status=_normalize_conversation_status(conv.status),
                messages=[ConversationMessageItem(**m) for m in messages[-5:]],  # 最近5条
                current_instruction=EditInstruction(**current_instruction) if current_instruction else None,
                created_at=conv.created_at.isoformat() if conv.created_at else "",
                updated_at=conv.updated_at.isoformat() if conv.updated_at else ""
            ))

        return result
    finally:
        session.close()
