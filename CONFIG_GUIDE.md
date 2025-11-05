# DSL2Py 配置指南

## 配置文件位置

`/root/project/python_project/dsl2py/config.ini`

## 配置项说明

### [dashscope] - LLM API配置

```ini
[dashscope]
# DashScope API密钥
api_key = sk-84d64009a76d4c65bed0f1a1065f7c32

# API基础URL
base_url = https://dashscope.aliyuncs.com/compatible-mode/v1

# 默认模型
model = qwen-max-latest
```

### [api] - API服务配置

```ini
[api]
# 是否启用工作流缓存 (true/false)
# 启用后首次加载DSL文件会被缓存，后续请求直接使用缓存，性能提升约40%
# 缓存会自动检测文件修改，支持热重载
enable_workflow_cache = true

# API服务器地址
host = 0.0.0.0

# API服务器端口
port = 8000

# 工作进程数量
workers = 2
```

**工作流缓存说明**：
- **`enable_workflow_cache = true`**（推荐，默认）
  - ✅ 性能提升：后续请求快40%
  - ✅ 自动热重载：检测文件修改时间，自动更新
  - ✅ 适合：生产环境、开发环境

- **`enable_workflow_cache = false`**
  - ⚠️ 每次请求都重新加载DSL文件
  - ⚠️ 性能较慢（每次+93ms）
  - ✅ 适合：极少数需要100%确保立即重载的场景

### [logging] - 日志配置

```ini
[logging]
# 日志级别 (DEBUG/INFO/WARNING/ERROR/CRITICAL)
level = INFO

# 单个日志文件最大大小(MB)
max_mb = 200

# 日志备份文件数量
backup_count = 5
```

## 配置优先级

配置加载优先级（从高到低）：

1. **环境变量** - 最高优先级
2. **config.ini文件** - 中等优先级
3. **默认值** - 最低优先级

### 使用环境变量覆盖配置

```bash
# 示例：禁用工作流缓存
export ENABLE_WORKFLOW_CACHE=false

# 示例：修改端口
export API_PORT=9000

# 示例：修改日志级别
export LOG_LEVEL=DEBUG

# 重启服务使环境变量生效
systemctl restart dsl2py-api
```

## 修改配置后的操作

### 方式1: 修改config.ini（推荐）

```bash
# 1. 编辑配置文件
vim /root/project/python_project/dsl2py/config.ini

# 2. 重启服务
systemctl restart dsl2py-api

# 3. 验证配置
curl http://localhost:8000/config/
```

### 方式2: 使用环境变量（临时）

```bash
# 1. 编辑systemd服务文件
vim /etc/systemd/system/dsl2py-api.service

# 2. 添加环境变量（在[Service]节下）
Environment="ENABLE_WORKFLOW_CACHE=false"
Environment="LOG_LEVEL=DEBUG"

# 3. 重载systemd配置
systemctl daemon-reload

# 4. 重启服务
systemctl restart dsl2py-api
```

## 查看当前配置

### 通过API查看

```bash
curl http://localhost:8000/config/
```

返回示例：
```json
{
  "status": "success",
  "config": {
    "workflow_cache": true,
    "host": "0.0.0.0",
    "port": 8000,
    "workers": 2,
    "log_level": "INFO",
    "log_max_mb": 200,
    "log_backup_count": 5
  }
}
```

### 通过配置文件查看

```bash
cat config.ini
```

## 常见配置场景

### 场景1: 生产环境（推荐配置）

```ini
[api]
enable_workflow_cache = true  # 启用缓存，性能优先
host = 0.0.0.0
port = 8000
workers = 4  # 根据CPU核心数调整

[logging]
level = INFO  # 生产环境用INFO
max_mb = 500  # 生产环境日志可以更大
backup_count = 10
```

### 场景2: 开发环境

```ini
[api]
enable_workflow_cache = true  # 仍然建议启用，有自动热重载
host = 127.0.0.1  # 仅本地访问
port = 8000
workers = 1  # 开发环境单进程即可

[logging]
level = DEBUG  # 开发时看详细日志
max_mb = 100
backup_count = 3
```

### 场景3: 测试环境

```ini
[api]
enable_workflow_cache = false  # 如果需要测试每次都重新加载
host = 0.0.0.0
port = 8000
workers = 2

[logging]
level = DEBUG  # 测试时详细日志
max_mb = 200
backup_count = 5
```

## 缓存管理API

启用缓存后，可以使用以下API管理缓存：

```bash
# 查看缓存统计
curl http://localhost:8000/cache/stats

# 使指定工作流缓存失效
curl -X POST http://localhost:8000/cache/invalidate/template.yml

# 清空所有缓存
curl -X POST http://localhost:8000/cache/clear
```

## 性能调优建议

### 1. Workers数量

```ini
# CPU密集型任务
workers = CPU核心数

# I/O密集型任务（LLM API调用）
workers = CPU核心数 × 2
```

当前填空题识别工作流主要是I/O密集（LLM API调用），建议：
- 4核CPU → workers = 4-8
- 8核CPU → workers = 8-16

### 2. 缓存策略

- **高频访问**：`enable_workflow_cache = true`（必须）
- **低频访问**：`enable_workflow_cache = true`（仍推荐）
- **DSL频繁修改**：`enable_workflow_cache = true`（自动检测修改）

### 3. 日志策略

```ini
# 生产环境
level = INFO  # 只记录关键信息
max_mb = 500  # 更大的日志文件
backup_count = 10  # 更多备份

# 开发/测试环境
level = DEBUG  # 记录详细信息
max_mb = 100  # 较小的日志文件
backup_count = 3  # 较少备份
```

## 故障排查

### 问题1: 修改配置后没有生效

**解决方案**：
```bash
# 确保重启了服务
systemctl restart dsl2py-api

# 检查服务状态
systemctl status dsl2py-api

# 查看当前配置
curl http://localhost:8000/config/
```

### 问题2: 修改DSL文件后不生效

**原因**：缓存未检测到文件修改

**解决方案**：
```bash
# 方法1: 手动清除缓存
curl -X POST http://localhost:8000/cache/invalidate/template.yml

# 方法2: 确保文件修改时间已更新
touch template.yml

# 方法3: 临时禁用缓存
# 在config.ini中设置 enable_workflow_cache = false
```

### 问题3: 性能不如预期

**检查清单**：
1. 缓存是否启用？`curl http://localhost:8000/config/`
2. Workers数量是否合适？查看config.ini
3. 是否是首次请求？首次请求需要加载DSL
4. LLM API响应是否正常？查看日志

## 配置文件示例

完整的推荐配置：

```ini
[dashscope]
api_key = your-api-key-here
base_url = https://dashscope.aliyuncs.com/compatible-mode/v1
model = qwen-max

[api]
enable_workflow_cache = true
host = 0.0.0.0
port = 8000
workers = 4

[logging]
level = INFO
max_mb = 200
backup_count = 5
```

## 相关文档

- [性能分析报告](documents/PERFORMANCE.md)
- [缓存优化说明](documents/CACHE_OPTIMIZATION.md)
- [服务管理指南](SERVICE.md)
- [API文档](http://localhost:8000/docs)
