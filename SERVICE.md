# DSL2Py API 系统服务管理

DSL2Py API 已注册为 systemd 系统服务，可以方便地管理和监控。

## 服务信息

- **服务名称**: `dsl2py-api.service`
- **配置文件**: `/etc/systemd/system/dsl2py-api.service`
- **工作目录**: `/root/project/python_project/dsl2py`
- **监听地址**: `0.0.0.0:8000`
- **工作进程数**: 2
- **日志文件**: `logs/app_server.log`

## 常用命令

### 启动服务
```bash
systemctl start dsl2py-api
```

### 停止服务
```bash
systemctl stop dsl2py-api
```

### 重启服务
```bash
systemctl restart dsl2py-api
```

### 查看服务状态
```bash
systemctl status dsl2py-api
```

### 查看实时日志
```bash
# 查看最新100行日志
tail -n 100 logs/app_server.log

# 实时跟踪日志
tail -f logs/app_server.log

# 使用 journalctl 查看系统日志
journalctl -u dsl2py-api.service -f
```

### 启用/禁用开机自启动
```bash
# 启用开机自启动（已启用）
systemctl enable dsl2py-api

# 禁用开机自启动
systemctl disable dsl2py-api
```

## 健康检查

```bash
# 检查服务是否正常
curl http://localhost:8000/health

# 或者使用 python
python3 -c "import requests; print(requests.get('http://localhost:8000/health').json())"
```

## 修改服务配置

如果需要修改服务配置（如端口、workers数量等）：

1. 编辑服务配置文件：
```bash
vim /etc/systemd/system/dsl2py-api.service
```

2. 重载 systemd 配置：
```bash
systemctl daemon-reload
```

3. 重启服务：
```bash
systemctl restart dsl2py-api
```

## 常见问题排查

### 服务无法启动

1. 查看服务状态：
```bash
systemctl status dsl2py-api
```

2. 查看详细日志：
```bash
journalctl -u dsl2py-api.service -n 50
```

3. 检查日志文件：
```bash
tail -n 100 logs/app_server.log
```

### 端口被占用

检查8000端口是否被其他进程占用：
```bash
lsof -i :8000
```

### 修改代码后需要重启

代码修改后，需要重启服务才能生效：
```bash
systemctl restart dsl2py-api
```

## API 端点

服务启动后，可以访问以下端点：

- `GET /health` - 健康检查
- `GET /docs` - Swagger API 文档
- `POST /workflow/run` - 异步执行工作流
- `POST /workflow/run-sync` - 同步执行工作流
- `GET /task/{task_id}` - 查询任务状态
- `GET /workflows` - 列出可用工作流

访问 API 文档：http://localhost:8000/docs

## 性能监控

### 查看进程资源使用
```bash
# 查看CPU和内存使用
systemctl status dsl2py-api

# 或使用 top/htop
top -p $(pgrep -f "dsl2py-api" | head -1)
```

### 查看任务统计
```bash
curl http://localhost:8000/health | python3 -m json.tool
```

## 自动重启

服务配置了自动重启策略：
- 如果服务意外退出，会在10秒后自动重启
- 配置项：`Restart=always` 和 `RestartSec=10`

## 备注

- 服务以 `root` 用户运行
- 日志会自动追加到 `logs/app_server.log`
- 服务已配置为开机自动启动
- 支持优雅的进程管理和自动恢复
