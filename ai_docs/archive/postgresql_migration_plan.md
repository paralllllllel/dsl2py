# DSL2Py PostgreSQL 接入方案（先设计版）

## 1. 背景与目标

当前工作流与编辑结果主要保存在本地 YAML 文件。随着功能扩大（可视化编辑、Agent 对话修改、审计追踪、多用户协作），继续仅依赖本地文件会遇到：

1. 并发写冲突难管理  
2. 版本追踪与回滚能力弱  
3. 无法做可靠审计（谁改了什么）  
4. 后续扩展成本高（权限、历史、统计）

目标：先引入 PostgreSQL 作为“权威存储”，本地文件保留为导入导出与兼容层。

---

## 2. 数据库连接信息（开发环境）

- 主机：`218.202.229.150`
- 端口：`5432`
- 用户：`postgres`
- 密码：`aq12ws`

建议不要把以上明文写入代码仓库配置文件，统一通过环境变量注入。

推荐新增环境变量：

- `DB_HOST`
- `DB_PORT`
- `DB_NAME`
- `DB_USER`
- `DB_PASSWORD`
- `DB_SSLMODE`（如 `disable` / `require`）

---

## 3. 选型建议

Python 侧建议：

1. ORM：`SQLAlchemy 2.x`（同步先行，异步可后续）
2. Migration：`Alembic`
3. 驱动：`psycopg[binary]`

原因：

1. 生态成熟，便于后续演进  
2. 可控 SQL + ORM 混用  
3. schema 版本化管理稳定

---

## 4. 数据模型（MVP）

## 4.1 workflow_definitions（工作流主表）

用途：存当前可编辑工作流的“最新版本指针”和基础信息

关键字段：

- `id` (uuid, pk)
- `workflow_key` (varchar, unique) 例如 `fill_blank_score`
- `name` (varchar)
- `description` (text)
- `dsl_format` (varchar) `canonical` / `legacy`
- `latest_version_id` (uuid, fk -> workflow_versions.id)
- `created_at` / `updated_at` (timestamp)
- `created_by` / `updated_by` (varchar, 先可空)

## 4.2 workflow_versions（工作流版本表）

用途：保存每次变更后的完整 DSL 快照，支持回滚和审计

关键字段：

- `id` (uuid, pk)
- `workflow_id` (uuid, fk -> workflow_definitions.id)
- `version_no` (int)
- `dsl_json` (jsonb) 存标准 DSL
- `layout_json` (jsonb) 存编辑器布局
- `change_summary` (text)
- `change_source` (varchar) `manual` / `agent` / `import`
- `created_at` (timestamp)
- `created_by` (varchar)

索引建议：

- `(workflow_id, version_no)` unique
- `gin(dsl_json)`（后续查询字段时启用）

## 4.3 agent_conversations（Agent 对话会话）

用途：记录 Agent 交互会话

关键字段：

- `id` (uuid, pk)
- `workflow_id` (uuid, fk)
- `title` (varchar)
- `status` (varchar) `active` / `closed`
- `created_at` / `updated_at`

## 4.4 agent_messages（Agent 消息）

用途：记录用户输入、模型响应、patch、apply 结果

关键字段：

- `id` (uuid, pk)
- `conversation_id` (uuid, fk)
- `role` (varchar) `user` / `agent` / `system`
- `content` (text)
- `plan_json` (jsonb, nullable)
- `patch_json` (jsonb, nullable)
- `apply_result_json` (jsonb, nullable)
- `created_at`

---

## 5. API 分层改造建议

现有接口可保持路径不变，内部逐步替换存储实现：

1. `/editor/workflows`  
   - 读取 `workflow_definitions` 列表，不再扫本地目录

2. `/editor/workflow`（读取）  
   - 从 `workflow_definitions.latest_version_id` 找到 `workflow_versions.dsl_json/layout_json`

3. `/editor/workflow`（保存）  
   - 校验通过后写入 `workflow_versions` 新版本，并更新 `latest_version_id`

4. `/editor/agent/*`  
   - `plan` 先不落库也可  
   - `apply/commit` 时落 `agent_messages` + `workflow_versions`

---

## 6. 迁移策略（分阶段）

### 阶段 A：双写准备（1-2 天）

1. 建库与表结构（Alembic 初始迁移）
2. 抽象 Repository 层（file repo / postgres repo）
3. 增加配置开关 `WORKFLOW_STORE=file|postgres|hybrid`

### 阶段 B：读切换（1-2 天）

1. 列表与读取走 PostgreSQL
2. 保存仍走 file + postgres 双写（防止回退风险）

### 阶段 C：写切换（1-2 天）

1. 保存主写 PostgreSQL
2. file 仅导出/备份用途

### 阶段 D：Agent 审计（1 天）

1. 落 agent 对话与 patch 记录
2. 可按会话查看历史与回滚

---

## 7. 配置与安全

1. 不在代码中硬编码数据库地址与密码  
2. `.env` + `config.ini` 仅保留占位，不提交真实密钥  
3. 连接池参数建议：
   - `pool_size=5`
   - `max_overflow=10`
   - `pool_pre_ping=True`
4. 生产建议开启 `sslmode=require`

---

## 8. 最小验收标准

1. 可以从数据库读取工作流列表与详情  
2. 编辑保存后可生成版本号递增的新版本  
3. 旧版本可查询并恢复为最新版本  
4. Agent apply/commit 至少有一条审计记录可查

---

## 9. 下一步建议（立刻可做）

1. 先落地 SQLAlchemy + Alembic 基础骨架  
2. 先实现 `workflow_definitions` + `workflow_versions` 两张表  
3. 把 `/editor/workflows` 与 `/editor/workflow(GET)` 改为读 PostgreSQL  
4. 保存接口先做双写，确认稳定后切主写

---

## 10. 备注

你现在提出“先接 PostgreSQL 再继续扩功能”是正确节奏。  
这会显著降低后续 Agent、协作、审计和回滚的改造成本。
