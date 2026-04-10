# 对话助手编排 DSL 修改助手开发指南

## 1. 目标

把当前单体 `DSL 修改助手` 升级为双层 Agent：

1. `Conversation Agent`（对话助手）：理解用户需求、澄清上下文、生成结构化修改指令。
2. `DSL Editor Agent`（现有 `/editor/agent`）：只负责 `plan/apply/commit`，不直接承担用户对话管理。

核心原则：对话负责“理解”，编辑负责“执行”。

---

## 2. 为什么这么设计

当前 `/editor/agent` 的提示词既要理解需求又要生成 patch，容易出现：

1. 上下文不完整导致误改。
2. 输出不稳定（自然语言、结构化 patch 混杂）。
3. 缺少“确认步骤”，风险偏高。

分层后好处：

1. 对话体验更好：可先澄清目标再执行。
2. 执行更稳定：DSL Agent 输入格式固定。
3. 更易审计：每层输入输出都能记录。

---

## 3. 架构与职责

## 3.1 Conversation Agent

职责：

1. 多轮对话管理（意图、约束、未决问题）。
2. 产出结构化 `EditInstruction`。
3. 在必要时向用户发起确认（高风险变更）。

不做：

1. 直接修改 DSL。
2. 直接写数据库。

## 3.2 DSL Editor Agent（已有）

职责：

1. 根据 `EditInstruction` 生成 patch（`/editor/agent/plan`）。
2. patch 应用与校验（`/editor/agent/apply`）。
3. 提交到数据库（`/editor/agent/commit`）。

---

## 4. 协议设计（Conversation -> DSL Agent）

定义统一协议 `EditInstruction`（建议 JSON Schema 固化）：

```json
{
  "workflow_key": "fill_blank_score",
  "goal": "把评分节点模型改为 qwen-max-latest，并在 End 前新增 Script 后处理",
  "constraints": [
    "不要删除现有 Judge 分支",
    "保留节点 id 不变"
  ],
  "selection": {
    "node_ids": ["LLM_score"]
  },
  "confirmation_required": true,
  "acceptance_criteria": [
    "DSL 校验通过",
    "新增节点已连到 End_1 前"
  ]
}
```

要求：

1. `workflow_key` 必填，禁止路径。
2. `goal` 必填，描述目标变更。
3. `constraints` 可选，承载业务约束。
4. `acceptance_criteria` 用于自动验收提示。

---

## 5. API 设计建议

## 5.1 新增对话路由（建议）

新增文件：`backend/api/routes/chat.py`

1. `POST /chat/message`
   - 入参：`conversation_id`（可空）、`workflow_key`、`message`。
   - 行为：调用 Conversation Agent，返回 assistant 回复 + 是否需要确认 + 候选指令摘要。

2. `POST /chat/confirm-edit`
   - 入参：`conversation_id`、`confirm=true/false`。
   - 行为：若确认，则触发 DSL Agent `plan -> apply -> commit` 流程。

3. `GET /chat/conversation/{id}`
   - 返回会话消息、最近一次 patch、提交结果。

## 5.2 复用现有 DSL 路由

直接复用：

1. `POST /editor/agent/plan`
2. `POST /editor/agent/apply`
3. `POST /editor/agent/commit`

建议只允许 Conversation 层内部调用，前端不直接调用 commit。

前端切换要求（关键）：

1. 现有面板若仍调用 `/editor/agent/plan`，会表现为“只能改 DSL，无法正常对话”。
2. UI 必须改为先调 `/chat/message`，再在确认按钮调用 `/chat/confirm-edit`。
3. `/editor/agent/*` 仅作为 Conversation 层的执行工具，不作为用户入口。

---

## 6. 执行状态机

会话状态建议：

1. `collecting`：收集需求中。
2. `ready_to_plan`：信息充足，可生成 patch。
3. `pending_confirm`：已生成变更摘要，等待用户确认。
4. `executing`：正在 `plan/apply/commit`。
5. `done`：执行成功。
6. `failed`：执行失败，可重试或回退。

---

## 7. 数据库存储建议

你们已经有：

1. `agent_conversations`
2. `agent_messages`

建议扩展 `agent_messages` 的使用规范：

1. `role=user`：原始用户输入。
2. `role=agent`：对话助手回复。
3. `plan_json`：Conversation 产出的 `EditInstruction`。
4. `patch_json`：DSL Agent 产出的 patch。
5. `apply_result_json`：`apply/commit` 结果与错误信息。

可选新增字段（后续）：

1. `stage`：`collecting/pending_confirm/executing/done/failed`
2. `requires_confirmation`：布尔值

---

## 8. 开发步骤（建议 4 阶段）

## 阶段 A：骨架

1. 新增 `chat.py` 路由和 Pydantic 模型。
2. Conversation Agent 先用 mock（不接 LLM），固定返回 `EditInstruction`。
3. 打通 `confirm-edit` 到 `/editor/agent/*`。

## 阶段 B：接入 LLM 对话

1. 新增 Conversation System Prompt（单独文件，不和 DSL prompt 混用）。
2. 多轮上下文裁剪策略（最近 N 轮 + 摘要）。
3. 输出强约束为 `EditInstruction` JSON。

## 阶段 C：确认与风控

1. 高风险操作强制确认（删节点、改 Judge 分支、批量删除边）。
2. 显示变更摘要与风险提示。
3. 未确认不得 `commit`。

## 阶段 D：可观测性

1. 全链路记录 `conversation -> instruction -> patch -> commit`。
2. 加失败重试与错误分类。
3. 增加回放接口便于排障。

---

## 9. 提示词拆分建议

## 9.1 Conversation Prompt

目标：

1. 提炼用户需求。
2. 缺信息就提问。
3. 信息充分才生成 `EditInstruction`。

## 9.2 DSL Editor Prompt（保留现有）

目标：

1. 最小化 patch。
2. 不破坏 DSL 基本结构。
3. 严格输出 JSON。

---

## 10. 验收标准

完成后至少满足：

1. 用户可以自然对话提出需求，并被引导到明确修改指令。
2. 所有落库变更都经过 `pending_confirm`。
3. 最终修改由 DSL Agent 执行，不直接由对话层改 DSL。
4. 任意一次改动都能在数据库追溯：谁说了什么、生成了什么、最终怎么提交。

---

## 11. 最小可运行示例流程

1. 用户：`把评分模型改成 qwen-max-latest，并加后处理节点`
2. Conversation Agent：`已理解，是否确认执行以下变更...`
3. 用户确认
4. 系统调用：
   - `/editor/agent/plan`
   - `/editor/agent/apply`
   - `/editor/agent/commit`
5. 返回：`修改成功，版本号 + 变更摘要`

这就是推荐的生产形态：对话层做“需求工程”，DSL 层做“安全执行”。
