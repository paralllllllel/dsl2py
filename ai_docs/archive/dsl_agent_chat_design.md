# DSL Agent 对话编辑器设计（MVP）

## 1. 目标与范围

为 DSL2Py 增加一个“Agent 对话框”，允许用户用自然语言描述修改需求，由 Agent 生成可审阅的 DSL 变更，再由用户确认应用到当前工作流。

本设计聚焦 MVP：

1. 支持 Canonical DSL 的结构化修改（节点、边、Judge 分支、参数）。
2. 采用“先预览、后应用”的安全流程。
3. 与现有可视化编辑器和 `/editor` API 集成。

不在 MVP 内：

1. 多轮长期记忆。
2. 自动执行工作流真实调用（仅做校验和可选 dry-run）。
3. 复杂权限系统（先用单用户开发模式）。

---

## 2. 这是否算 Agent

是。满足以下特征：

1. 接收自然语言目标，而非固定表单输入。
2. 结合上下文（当前 DSL、选中节点、校验结果）规划修改步骤。
3. 产出结构化 patch，并调用工具链（validate / 预览 / 应用）。
4. 可基于校验反馈自我修正。

如果只做“文本转字段映射”，那是普通编辑器增强；本方案是“可规划+可迭代+可审阅”的 Agent。

---

## 3. 用户体验流程

1. 用户在编辑器右下角打开“Agent 对话框”。
2. 输入需求，例如：
   - “在 Judge_1 的 default 分支后加一个 Script 节点清洗输出。”
   - “把 LLM_评分节点模型改成 qwen-max-latest，temperature 调成 0.2。”
3. Agent 返回：
   - 变更摘要（自然语言）。
   - 结构化 patch（JSON）。
   - 风险提示（可能影响路由、变量引用失效等）。
4. 前端展示“变更预览”：
   - 节点/边增删改列表。
   - 画布高亮（新增绿色、删除红色、修改黄色）。
5. 用户点击“应用变更”。
6. 前端调用后端 apply 接口，完成：
   - patch 应用
   - DSL 校验
   - 失败自动回滚
7. 成功后更新画布与 dirty 状态。

---

## 4. 架构设计

```mermaid
graph LR
  UI[Frontend Chat Panel] --> API[/editor/agent/plan]
  API --> Orchestrator[Agent Orchestrator]
  Orchestrator --> LLM[LLM Provider]
  Orchestrator --> Validator[DSL Validator]
  Orchestrator --> Patcher[Patch Builder]
  Patcher --> API2[/editor/agent/apply]
  API2 --> Store[Workflow YAML + Layout]
  Store --> UI
```

---

## 5. 核心设计原则

1. Agent 不直接覆盖整份 DSL，只生成 patch。
2. patch 必须可逆（至少支持本次会话撤销）。
3. apply 前必须过 validate。
4. UI 必须显示“将修改什么”，不能黑盒落盘。
5. 未识别字段保留，不因 Agent 改动而丢失扩展字段。

---

## 6. 数据结构（MVP）

### 6.1 Agent 请求

```json
{
  "message": "把评分LLM模型改成qwen-max-latest，并新增一个Script节点做后处理",
  "dsl": {},
  "layout": {},
  "selection": {
    "node_ids": ["LLM_score"]
  }
}
```

### 6.2 Agent 响应（计划）

```json
{
  "summary": "将 LLM_score 模型改为 qwen-max-latest，并新增 Script_postprocess 节点连接到 End 前。",
  "patch": [
    {"op": "update_node", "id": "LLM_score", "changes": {"data.model.model": "qwen-max-latest"}},
    {"op": "add_node", "node": {"id": "Script_postprocess", "type": "Script", "name": "后处理", "data": {"code": "def main():\\n    return {'result': ''}"}}},
    {"op": "add_edge", "edge": {"source": "LLM_score", "target": "Script_postprocess"}},
    {"op": "relink_edge", "from": {"source": "LLM_score", "target": "End_1"}, "to": {"source": "Script_postprocess", "target": "End_1"}}
  ],
  "warnings": [
    "请确认 Script_postprocess 的输出字段 result 被 End_1 正确引用。"
  ]
}
```

### 6.3 Apply 结果

```json
{
  "success": true,
  "dsl": {},
  "layout": {},
  "validation": {"valid": true, "errors": []}
}
```

---

## 7. 后端接口建议

新增路由文件：`api/routes/agent.py`

1. `POST /editor/agent/plan`
   - 输入：用户消息 + 当前 DSL + 可选布局/选中节点。
   - 输出：`summary + patch + warnings`

2. `POST /editor/agent/apply`
   - 输入：当前 DSL + patch
   - 处理：应用 patch -> validate -> 返回新 DSL
   - 失败：返回错误，不写文件

3. `POST /editor/agent/commit`
   - 输入：path + dsl + layout
   - 调用现有保存逻辑，真正落盘

4. `POST /editor/agent/dry-run`（可选）
   - 对 patch 执行“模拟应用 + validate”，不改 state。

---

## 8. 前端改造建议

建议新增：

1. `frontend/src/components/AgentChatPanel.tsx`
2. `frontend/src/hooks/useAgentApi.ts`
3. `frontend/src/utils/patchEngine.ts`
4. `frontend/src/types/agent.ts`

交互层：

1. 输入区（多行文本 + 发送按钮）。
2. 对话历史区（用户消息、agent summary、warnings）。
3. 变更预览区（patch 列表 + 高亮节点/边）。
4. “应用变更”与“撤销上次应用”按钮。

---

## 9. 安全与约束

1. 强约束输出格式
   - LLM 必须输出 JSON schema，不接受自由文本直接执行。

2. 后端二次校验
   - patch 字段白名单校验。
   - 禁止危险操作（如删除唯一 Start 节点）。

3. 失败回滚
   - apply 失败不改内存态、不落盘。

4. 可审计性
   - 记录每次 `message -> patch -> apply_result`。

---

## 10. Prompt 策略（MVP）

System Prompt 关键约束：

1. 你是 DSL2Py 的工作流修改助手。
2. 只能返回合法 JSON，不要返回 markdown。
3. 变更必须最小化，优先修改现有节点，不要无意义重建。
4. 不确定时返回 `warnings` 并请求用户确认，不要猜测关键字段。
5. 不允许破坏校验基本规则（Start/End/边引用）。

---

## 11. 实施计划（两周）

### 第 1 阶段：骨架（2-3 天）

1. 新增 `agent.py` 路由与类型定义。
2. 前端加入 Agent 面板 UI（不接 LLM，先 mock patch）。
3. patch apply 引擎（前后端至少一侧实现）。

### 第 2 阶段：可用闭环（3-4 天）

1. 接入 LLM `plan` 能力，输出结构化 patch。
2. 完成 apply + validate + 预览。
3. 支持“应用后更新画布”。

### 第 3 阶段：稳态（3-4 天）

1. 增加回滚。
2. 增加关键场景测试（Judge 分支、LLM 参数、节点增删）。
3. 记录审计日志与错误提示优化。

---

## 12. 验收标准（MVP）

1. 用户可通过自然语言修改至少 3 类操作：
   - 更新节点参数
   - 新增节点并连线
   - 调整 Judge 分支目标

2. 每次修改前都可看到可审阅预览。
3. 应用失败不会污染当前工作流状态。
4. 修改后 DSL 可通过校验，并能在画布正确显示。

---

## 13. 后续增强方向

1. 增加“解释为什么这么改”（可选展开）。
2. 增加“从目标反推最佳拓扑”的重构模式。
3. 支持批量需求（一次描述多个改动）。
4. 接入运行结果反馈，让 Agent 基于失败日志继续修正。
