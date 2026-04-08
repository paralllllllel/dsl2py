# DSL2Py API 使用指南

## 快速开始

### 启动 API 服务器

```bash
# 方式 1: 使用启动脚本
./start_api.sh

# 方式 2: 使用 Python 直接启动
python app.py

# 方式 3: 开发模式（自动重载）
python app.py --reload

# 方式 4: 生产模式（多进程）
python app.py --workers 4
```

启动后，API 服务将运行在 `http://localhost:8000`

### 访问 API 文档

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **根路径**: http://localhost:8000/

---

## API 端点

### 1. 健康检查

**GET** `/health`

检查服务状态和统计信息

```bash
curl http://localhost:8000/health
```

**响应示例:**
```json
{
  "status": "healthy",
  "version": "0.2.0",
  "uptime": 123.45,
  "tasks_pending": 0,
  "tasks_running": 1,
  "tasks_completed": 5
}
```

---

### 2. 提交工作流执行（异步）

**POST** `/workflow/run`

提交一个工作流执行任务，立即返回任务ID

**请求体:**
```json
{
  "workflow_path": "examples/simple_workflow.yml",
  "inputs": {
    "question": "什么是人工智能？"
  }
}
```

**cURL 示例:**
```bash
curl -X POST http://localhost:8000/workflow/run \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_path": "examples/simple_workflow.yml",
    "inputs": {
      "question": "什么是人工智能？"
    }
  }'
```

**Python 示例:**
```python
import requests

response = requests.post(
    'http://localhost:8000/workflow/run',
    json={
        'workflow_path': 'examples/simple_workflow.yml',
        'inputs': {
            'question': '什么是人工智能？'
        }
    }
)

task_id = response.json()['task_id']
print(f"Task ID: {task_id}")
```

**响应示例:**
```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "message": "Task created successfully"
}
```

---

### 3. 提交工作流执行（同步）

**POST** `/workflow/run-sync`

同步执行工作流，阻塞直到完成（适合简单工作流）

**请求体:** 同上

**cURL 示例:**
```bash
curl -X POST http://localhost:8000/workflow/run-sync \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_path": "examples/simple_workflow.yml",
    "inputs": {
      "question": "什么是人工智能？"
    }
  }'
```

**响应示例:**
```json
{
  "status": "success",
  "result": {
    "result": "人工智能是...",
    "type": "text"
  }
}
```

---

### 4. 查询任务状态

**GET** `/task/{task_id}`

查询指定任务的执行状态和结果

**cURL 示例:**
```bash
curl http://localhost:8000/task/550e8400-e29b-41d4-a716-446655440000
```

**Python 示例:**
```python
import requests
import time

# 轮询任务状态
while True:
    response = requests.get(f'http://localhost:8000/task/{task_id}')
    task = response.json()

    print(f"Status: {task['status']}")

    if task['status'] in ['completed', 'failed']:
        print(f"Result: {task['result']}")
        break

    time.sleep(1)  # 等待 1 秒后再查询
```

**响应示例（进行中）:**
```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "running",
  "created_at": "2025-11-03T10:00:00",
  "started_at": "2025-11-03T10:00:01",
  "completed_at": null,
  "result": null,
  "error": null,
  "request": {
    "workflow_path": "examples/simple_workflow.yml",
    "inputs": {...}
  }
}
```

**响应示例（已完成）:**
```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "created_at": "2025-11-03T10:00:00",
  "started_at": "2025-11-03T10:00:01",
  "completed_at": "2025-11-03T10:00:05",
  "result": {
    "result": "人工智能是...",
    "type": "text"
  },
  "error": null
}
```

---

### 5. 删除任务

**DELETE** `/task/{task_id}`

删除指定的任务记录

**cURL 示例:**
```bash
curl -X DELETE http://localhost:8000/task/550e8400-e29b-41d4-a716-446655440000
```

**响应:**
```json
{
  "status": "success",
  "message": "Task 550e8400-e29b-41d4-a716-446655440000 deleted"
}
```

---

### 6. 列出所有工作流

**GET** `/workflows`

列出所有可用的工作流文件

**cURL 示例:**
```bash
curl http://localhost:8000/workflows
```

**响应示例:**
```json
{
  "workflows": [
    {
      "name": "simple_workflow",
      "path": "examples/simple_workflow.yml",
      "description": "Workflow: simple_workflow.yml",
      "nodes_count": null
    },
    {
      "name": "template",
      "path": "template.yml",
      "description": "Workflow: template.yml",
      "nodes_count": null
    }
  ],
  "total": 2
}
```

---

### 7. 列出所有任务

**GET** `/tasks`

列出系统中所有的任务

**cURL 示例:**
```bash
curl http://localhost:8000/tasks
```

**响应示例:**
```json
{
  "tasks": [
    {
      "task_id": "...",
      "status": "completed",
      ...
    }
  ],
  "total": 5
}
```

---

### 8. 清理已完成任务

**POST** `/tasks/clear`

删除所有已完成或失败的任务

**cURL 示例:**
```bash
curl -X POST http://localhost:8000/tasks/clear
```

**响应:**
```json
{
  "status": "success",
  "message": "Cleared 5 completed tasks",
  "count": 5
}
```

---

## 完整使用示例

### 示例 1: 异步执行工作流

```python
import requests
import time

# 1. 提交任务
response = requests.post(
    'http://localhost:8000/workflow/run',
    json={
        'workflow_path': 'examples/simple_workflow.yml',
        'inputs': {
            'question': '什么是机器学习？'
        }
    }
)

task_id = response.json()['task_id']
print(f"Task submitted: {task_id}")

# 2. 轮询任务状态
while True:
    response = requests.get(f'http://localhost:8000/task/{task_id}')
    task = response.json()

    status = task['status']
    print(f"Status: {status}")

    if status == 'completed':
        print("Result:")
        print(task['result'])
        break
    elif status == 'failed':
        print(f"Error: {task['error']}")
        break

    time.sleep(1)  # 每秒查询一次
```

### 示例 2: 同步执行工作流

```python
import requests

# 同步执行（阻塞直到完成）
response = requests.post(
    'http://localhost:8000/workflow/run-sync',
    json={
        'workflow_path': 'examples/simple_workflow.yml',
        'inputs': {
            'question': '什么是深度学习？'
        }
    }
)

result = response.json()
print(result['result'])
```

### 示例 3: 批量提交任务

```python
import requests

# 提交多个任务
questions = [
    "什么是人工智能？",
    "什么是机器学习？",
    "什么是深度学习？"
]

task_ids = []
for question in questions:
    response = requests.post(
        'http://localhost:8000/workflow/run',
        json={
            'workflow_path': 'examples/simple_workflow.yml',
            'inputs': {'question': question}
        }
    )
    task_ids.append(response.json()['task_id'])

print(f"Submitted {len(task_ids)} tasks")

# 等待所有任务完成
import time
while True:
    all_completed = True
    for task_id in task_ids:
        response = requests.get(f'http://localhost:8000/task/{task_id}')
        task = response.json()
        if task['status'] not in ['completed', 'failed']:
            all_completed = False
            break

    if all_completed:
        print("All tasks completed!")
        break

    time.sleep(1)
```

### 示例 4: 英语题目 OCR 识别与批改

这是一个真实的使用场景，使用 vision 模型对英语试题图片进行 OCR 识别和批改。

**cURL 命令:**
```bash
curl -X POST http://localhost:8000/workflow/run-sync \
  -H "Content-Type: application/json" \
  -d '{
    "workflow_path": "template.yml",
    "inputs": {
      "answer": "technologies",
      "count": "1",
      "imageurl": "https://oss8.lyced.com/pdf/20250929/7250813e-8170-4292-abc1-fea4a751dc40.jpg",
      "subject": "英语",
      "question": "Please discuss what the three digital ______ might be. (technology)"
    }
  }'
```

**Python 代码:**
```python
import requests

response = requests.post(
    'http://localhost:8000/workflow/run-sync',
    json={
        'workflow_path': 'template.yml',
        'inputs': {
            'answer': 'technologies',
            'count': '1',
            'imageurl': 'https://oss8.lyced.com/pdf/20250929/7250813e-8170-4292-abc1-fea4a751dc40.jpg',
            'subject': '英语',
            'question': 'Please discuss what the three digital ______ might be. (technology)'
        }
    }
)

result = response.json()
print(f"Status: {result['status']}")
print(f"Result: {result['result']}")
```

**响应示例:**
```json
{
  "status": "success",
  "result": {
    "result": "\n\n```json\n{\n    \"OCR_result\": \"41. Please discuss what the three digital .technologies might be. (technology)\",\n    \"student_answer\": \"technologies\"\n}\n```",
    "type": "text",
    "end_id": "End_DrQn7F"
  }
}
```

**说明:**
- 此示例使用了包含 vision 模型的工作流 `template.yml`
- 输入包含图片 URL，工作流会自动调用 vision 模型进行 OCR 识别
- 同时传入题目文本和学生答案，用于对比和批改
- 返回结果包含 OCR 识别的题目内容和学生答案

---

## 错误处理

### 错误响应格式

```json
{
  "error": "ErrorType",
  "message": "Error message",
  "detail": "Detailed information"
}
```

### 常见错误

**404 Task Not Found**
```json
{
  "detail": "Task not found: 550e8400-e29b-41d4-a716-446655440000"
}
```

**500 Internal Server Error**
```json
{
  "error": "InternalServerError",
  "message": "An internal server error occurred",
  "detail": "..."
}
```

---

## 配置说明

### 环境变量

```bash
# API Key（必需，如果工作流调用 LLM）
export DASHSCOPE_API_KEY="your-api-key"

# API Base URL（可选）
export DASHSCOPE_BASE_URL="https://dashscope.aliyuncs.com/compatible-mode/v1"
```

### 启动参数

```bash
python app.py \
  --host 0.0.0.0 \          # 监听地址
  --port 8000 \              # 端口号
  --workers 4 \              # 工作进程数
  --reload \                 # 自动重载（开发模式）
  --log-level info           # 日志级别
```

---

## 性能优化

### 1. 多进程模式

```bash
# 使用多个工作进程
python app.py --workers 4
```

### 2. 任务清理

定期清理已完成的任务以节省内存：

```bash
curl -X POST http://localhost:8000/tasks/clear
```

### 3. 同步 vs 异步

- **同步**（`/workflow/run-sync`）：适合简单、快速的工作流
- **异步**（`/workflow/run`）：适合复杂、耗时的工作流

---

## 生产部署建议

### 1. 使用 Nginx 反向代理

```nginx
upstream dsl2py_api {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name api.example.com;

    location / {
        proxy_pass http://dsl2py_api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### 2. 使用 systemd 管理服务

```ini
[Unit]
Description=DSL2Py API Service
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/path/to/dsl2py
Environment="DASHSCOPE_API_KEY=your-key"
ExecStart=/usr/bin/python3 app.py --workers 4
Restart=always

[Install]
WantedBy=multi-user.target
```

### 3. 使用 Docker 部署

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 8000
CMD ["python", "app.py", "--workers", "4"]
```

---

## 故障排查

### 问题 1: API 无法启动

检查依赖是否安装：
```bash
pip install -r requirements.txt
```

### 问题 2: 任务一直 pending

检查后台任务是否正常：
```bash
curl http://localhost:8000/health
```

### 问题 3: LLM 调用失败

检查 API Key 是否设置：
```bash
echo $DASHSCOPE_API_KEY
```

---

## 更多信息

- **项目文档**: README.md
- **设计方案**: DESIGN.md
- **快速入门**: QUICKSTART.md
- **开发计划**: todo.md
