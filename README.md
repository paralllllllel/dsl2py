# DSL2Py

DSL2Py 是一个工作流执行与可视化编辑平台：
- 后端：FastAPI + 工作流引擎（Start / LLM / Judge / VariableHandle / Script / End）
- 前端：React + Vite 流程编辑器
- 存储：PostgreSQL（当前仓库默认并要求 `WORKFLOW_STORE=postgres`）

## 功能概览

- 可视化编辑工作流（`/editor` 路由）
- 基于数据库版本化存储工作流 DSL
- 异步/同步执行工作流（`/workflow/run`、`/workflow/run-sync`）
- 对话式改图（`/chat/*`、`/editor/agent/*`）
- 工作流 Runner 缓存与失效管理（`/cache/*`）

## 环境要求

- Python 3.11+
- Node.js 20+
- PostgreSQL 16+
- Docker / Docker Compose（推荐用于部署）

## 快速部署（Docker，推荐）

1. 复制环境变量模板：

```bash
cp .env.example .env
```

2. 编辑 `.env`，至少填写：
- `DASHSCOPE_API_KEY`
- `DOMAIN` / `ALT_DOMAIN`（用于 Caddy 自动 HTTPS）

3. 一键启动：

```bash
./deploy.sh start
```

4. 常用地址（默认）：
- 站点：`https://$DOMAIN`
- API 文档：`https://$DOMAIN/docs`
- 后端直连：`http://localhost:5105/docs`

5. 运维命令：

```bash
./deploy.sh status
./deploy.sh logs
./deploy.sh stop
./deploy.sh rebuild
```

## 本地开发

1. 安装后端依赖：

```bash
pip install -r requirements.txt
```

2. 准备配置：

```bash
cp config.ini.example config.ini
```

请确认 `config.ini` 中 `database` 段可连接你的 PostgreSQL，并设置 `workflow_store = postgres`。

3. 启动 PostgreSQL（示例）：

```bash
docker compose up -d postgres
```

4. 执行数据库迁移：

```bash
alembic upgrade head
```

5. 启动后端：

```bash
python backend/app.py --reload --host 0.0.0.0 --port 8000
```

6. 启动前端（新终端）：

```bash
cd frontend
npm ci
npm run dev
```

7. 访问地址：
- 前端编辑器：`http://localhost:5173`
- 后端文档：`http://localhost:8000/docs`
- 健康检查：`http://localhost:8000/health`

## 核心 API

- `POST /workflow/run`：异步执行工作流
- `POST /workflow/run-sync`：同步执行工作流
- `GET /task/{task_id}`：查询任务状态
- `GET /editor/workflows`：编辑器工作流列表
- `GET /editor/workflow?path=<workflow_key>`：读取工作流
- `POST /editor/workflow`：保存工作流
- `POST /editor/validate`：校验 DSL
- `POST /editor/agent/plan|apply|dry-run|commit`：编辑器 Agent 能力
- `POST /chat/message`、`POST /chat/confirm-edit`：对话式改图
- `GET /cache/stats`、`POST /cache/invalidate/{workflow_key}`、`POST /cache/clear`
- `GET /config/`、`GET /health`

## Python 调用示例

如果你有本地 YAML DSL 文件，可直接通过 `backend/main.py` 提供的 API 运行：

```python
from backend.main import DSL2Py

result = DSL2Py.quick_run(
    yaml_path="your_workflow.yml",
    inputs={"question": "你好"}
)
print(result)
```

## 注意事项

- `DEFAULT_WORKFLOW` 默认为 `template.yml`（占位值），请改成数据库中真实存在的 `workflow_key`。
- 仓库当前未包含 `examples/` 目录；如果你执行依赖示例文件的测试，请先补充对应样例数据。
