# DSL2Py 开发计划

## 项目目标
将 YAML 格式的工作流 DSL 转换为可执行的 Python 代码，实现一个轻量级、无内存泄漏的工作流执行引擎。

## 技术选型
- **YAML 解析**: PyYAML ✅
- **LLM 调用**: OpenAI SDK（兼容多个厂商）✅
- **变量解析**: 正则表达式 + 字符串模板 ✅
- **架构模式**: 节点-边图结构 + BFS 调度 ✅
- **Web 框架**: FastAPI ✅

---

## 当前状态

### ✅ 已完成 (Phase 1-3 核心功能 + Phase 6.1 API 服务)
- **核心引擎**: 100% 完成 (v0.1.0)
- **节点实现**: 5/5 完成（Start, LLM, Judge, VariableHandle, End）
- **基础功能**: 完全可用
- **API 服务**: 100% 完成 (v0.2.0)
  - FastAPI 项目结构 ✅
  - 异步任务执行 ✅
  - 9个 REST API 端点 ✅
  - 完整文档和测试 ✅
  - 工作流缓存支持 ✅
  - 配置文件管理 ✅
- **文档**: 完善（README, DESIGN, QUICKSTART, API_GUIDE）

### 🚧 进行中 (v0.2.1 - Script 节点支持)
- **Script 节点**: 实现中
  - [ ] ScriptNode 类实现
  - [ ] Python 代码执行
  - [ ] 输入输出参数映射
  - [ ] 错误处理和重试机制
  - [ ] 节点注册和测试

### 📋 待规划 (Phase 4-6 扩展功能)
- Phase 6.2-6.4: API 增强功能（WebSocket、认证、可视化）
- Phase 4: 性能优化（并发执行、批处理）
- Phase 5: 完善测试

---

## 开发任务清单

### ✅ Phase 1: 核心架构设计 (已完成)

#### 1.1 项目结构搭建
- [x] 创建项目目录结构
  ```
  dsl2py/
  ├── core/              ✅ 完成
  │   ├── __init__.py
  │   ├── context.py     # 上下文管理器
  │   ├── registry.py    # 节点注册表
  │   ├── parser.py      # DSL 解析器
  │   ├── workflow.py    # 工作流图
  │   └── engine.py      # 执行引擎
  ├── nodes/             ✅ 完成
  │   ├── __init__.py
  │   ├── base.py        # 节点基类
  │   ├── start.py       # Start 节点
  │   ├── end.py         # End 节点
  │   ├── llm.py         # LLM 节点
  │   ├── judge.py       # Judge 节点
  │   └── variable.py    # VariableHandle 节点
  ├── utils/             ✅ 完成
  │   ├── __init__.py
  │   ├── expression.py  # 表达式解析
  │   └── llm_client.py  # LLM 客户端
  ├── examples/          ✅ 完成
  │   └── simple_workflow.yml
  ├── main.py            ✅ 完成
  ├── test_simple.py     ✅ 完成
  └── template.yml       ✅ 完成
  ```

#### 1.2 节点基类设计
- [x] 定义 `BaseNode` 抽象类
  - [x] 必需方法: `execute(context) -> dict`
  - [x] 属性: `id`, `type`, `name`, `config`
  - [x] 支持输入参数验证
  - [x] 支持输出参数定义
- [x] 设计节点注册机制（工厂模式 + 装饰器）

#### 1.3 上下文管理器
- [x] 实现 `WorkflowContext` 类
  - [x] 存储所有节点的输出结果（`node_id -> output_dict`）
  - [x] 支持变量引用解析（`${Start_xxx.field}`）
  - [x] 提供 `get_value(reference)` 方法
  - [x] 支持系统变量（`${sys.historyList}`）
- [x] 实现变量表达式解析器
  - [x] 正则匹配 `${node_id.field}` 格式
  - [x] 支持递归引用解析
  - [x] 类型转换（String/Number/Array）

---

### ✅ Phase 2: 节点实现 (已完成)

#### 2.1 Start 节点
- [x] 实现 `StartNode` 类
  - [x] 解析 `outputParams` 定义
  - [x] 从外部输入获取初始数据
  - [x] 将数据存入 context

#### 2.2 LLM 节点
- [x] 实现 `LLMNode` 类
  - [x] 解析 `sysPromptContent` 和 `promptContent`
  - [x] 替换提示词中的变量引用
  - [x] 调用 LLM API（支持文本/视觉模型）
  - [x] 处理 `referParams`（如 `vlImageUrl`）
  - [x] 支持重试机制（`retryConfig`）
  - [x] 异常处理（`tryCatchConfig`）
- [x] 实现 LLM 客户端封装
  - [x] 统一接口兼容多厂商（OpenAI/DashScope/Azure）
  - [x] 支持文本和视觉模型
  - [x] 请求超时控制
  - [ ] 流式输出支持（待实现）⏳
  - [ ] 请求限流（待实现）⏳

#### 2.3 Judge 节点（条件路由）
- [x] 实现 `JudgeNode` 类
  - [x] 解析 `branches` 配置
  - [x] 实现条件运算符:
    - [x] `equals` / `contains` / `not_equals` / `not_contains`
    - [x] `greater` / `less` / `greater_equals` / `less_equals`
    - [x] `and` / `or` 逻辑
  - [x] 返回下一个目标节点 ID
  - [x] 支持 `default` 分支

#### 2.4 VariableHandle 节点
- [x] 实现 `VariableHandleNode` 类
  - [x] 支持模板渲染（`templateContent`）
  - [x] 支持 JSON 转换（`jsonParams`）
  - [x] 支持分组策略（`firstNotNull`）

#### 2.5 End 节点
- [x] 实现 `EndNode` 类
  - [x] 解析 `textTemplate` 输出格式
  - [x] 合并多个节点的结果
  - [x] 返回最终输出

---

### ✅ Phase 3: 工作流引擎 (已完成)

#### 3.1 DSL 解析器
- [x] 实现 `DSLParser` 类
  - [x] 读取 YAML 文件
  - [x] 验证 DSL 格式（schema validation）
  - [x] 构建节点对象列表
  - [x] 构建边关系图（adjacency list）

#### 3.2 工作流执行引擎
- [x] 实现 `WorkflowEngine` 类
  - [x] 拓扑排序验证（检测循环依赖）
  - [x] 从 Start 节点开始执行
  - [x] BFS 广度优先遍历
  - [x] 支持条件分支（Judge 节点）
  - [x] 收集并返回 End 节点的结果
- [x] 实现执行日志记录
  - [x] 每个节点的输入/输出
  - [x] 节点执行状态
  - [ ] 执行时间统计（待实现）⏳
  - [ ] 错误堆栈完整跟踪（待实现）⏳

#### 3.3 错误处理和重试
- [x] 节点级异常捕获（基础实现）
- [x] 降级策略（fallback values）
- [ ] 自动重试机制（exponential backoff）⏳
- [ ] 更细粒度的错误分类⏳

---

### 🚧 Phase 4: 功能增强（部分完成）

#### 4.1 并发执行优化
- [ ] 识别可并行执行的节点 ⏳
- [ ] 使用 `asyncio` 实现异步执行 ⏳
- [ ] 限制并发数（`concurrentSize`）⏳

#### 4.2 批处理支持
- [ ] 实现批量输入处理（`batchEnable`）⏳
- [ ] 批次大小控制（`batchSize`）⏳

#### 4.3 短期记忆（对话历史）
- [ ] 实现 `shortMemory` 功能 ⏳
- [ ] 历史轮数控制（`round`）⏳
- [ ] 历史消息格式化 ⏳

#### 4.4 配置文件管理
- [x] 支持环境变量（API Key、Base URL）
- [ ] 支持外部配置文件（YAML/JSON）⏳
- [ ] 配置热重载 ⏳

---

### 📝 Phase 5: 测试与优化（部分完成）

#### 5.1 单元测试
- [ ] 测试每个节点类型的独立功能 ⏳
- [ ] 测试变量解析器 ⏳
- [ ] 测试条件判断逻辑 ⏳

#### 5.2 集成测试
- [x] 使用 `template.yml` 进行端到端测试（手动）
- [x] 创建简化版测试用例（`simple_workflow.yml`）
- [ ] Mock LLM API 响应 ⏳
- [ ] 自动化测试套件 ⏳

#### 5.3 性能优化
- [x] 手动内存管理（避免 LangChain 式的内存泄漏）
- [x] Context 对象的生命周期管理
- [ ] 性能基准测试 ⏳
- [ ] 内存使用监控 ⏳
- [ ] 减少不必要的对象拷贝 ⏳

#### 5.4 文档编写
- [x] 项目说明（README.md）
- [x] 设计方案（DESIGN.md）
- [x] 快速入门（QUICKSTART.md）
- [x] 开发计划（todo.md）
- [ ] 完整 API 文档 ⏳
- [ ] DSL 语法规范详细说明 ⏳
- [ ] 更多示例工作流 ⏳

---

## ✅ Phase 6: Web API 服务化（新增 - v0.2.0 已完成）

### ✅ 6.1 基础 API 服务（已完成 - 2025-11-04）
- [x] FastAPI 项目结构搭建
  ```
  api/
  ├── __init__.py        ✅
  ├── server.py          ✅ FastAPI 应用
  ├── models.py          ✅ 8个 Pydantic 模型
  ├── tasks.py           ✅ 异步任务管理器
  └── routes/
      ├── workflow.py    ✅ 工作流执行路由
      ├── status.py      ✅ 状态查询路由
      └── admin.py       ✅ 管理接口路由
  ```
- [x] 异步工作流执行
  - [x] 后台任务机制（BackgroundTasks）✅
  - [x] 任务队列管理 ✅
  - [x] 任务状态追踪（pending/running/completed/failed）✅
- [x] 基础 REST API（9个端点）
  - [x] `GET /` - 服务信息 ✅
  - [x] `GET /health` - 健康检查 ✅
  - [x] `GET /workflows` - 列出可用工作流 ✅
  - [x] `POST /workflow/run` - 异步执行工作流 ✅
  - [x] `POST /workflow/run-sync` - 同步执行工作流 ✅
  - [x] `GET /task/{task_id}` - 查询任务状态 ✅
  - [x] `DELETE /task/{task_id}` - 删除任务 ✅
  - [x] `GET /tasks` - 列出所有任务 ✅
  - [x] `POST /tasks/clear` - 清理已完成任务 ✅
- [x] 配套工具和文档
  - [x] `app.py` - 命令行启动脚本 ✅
  - [x] `start_api.sh` - Shell 启动脚本 ✅
  - [x] `test_api.py` - API 测试脚本 ✅
  - [x] `API_GUIDE.md` - 完整使用指南（400+ 行）✅
  - [x] Swagger UI 自动文档 (`/docs`) ✅
  - [x] ReDoc 文档 (`/redoc`) ✅

**完成总结**:
- **新增文件**: 9个 API 模块文件
- **API 端点**: 9个完整实现
- **数据模型**: 8个 Pydantic 模型
- **文档**: 完整的使用指南和自动文档
- **测试**: API 测试脚本
- **启动方式**: 3种（Python 直接启动、Shell 脚本、开发模式）
- **核心特性**: 异步任务、状态追踪、错误处理、CORS 支持

### 6.2 增强功能
- [ ] WebSocket 实时推送
  - [ ] 节点执行进度推送
  - [ ] 实时日志流
- [ ] 工作流管理
  - [ ] 工作流上传/下载
  - [ ] 工作流验证
  - [ ] 工作流版本管理
- [ ] 执行历史
  - [ ] 数据库集成（SQLite/PostgreSQL）
  - [ ] 历史记录查询
  - [ ] 统计分析

### 6.3 安全和认证
- [ ] API Key 认证
- [ ] JWT Token 支持
- [ ] 用户权限管理
- [ ] 请求限流（Rate Limiting）

### 6.4 可视化界面（可选）
- [ ] Web UI 框架选择（React/Vue）
- [ ] 工作流列表页面
- [ ] 工作流执行监控
- [ ] 节点执行可视化
- [ ] 工作流可视化编辑器（低优先级）

---

## 技术难点和解决方案

### ✅ 难点 1: 变量引用解析（已解决）
**问题**: `${Start_bYxoRU.imageurl}` 这种嵌套引用需要递归解析

**解决方案**: 已实现 `WorkflowContext.resolve_reference_recursive()`
- 正则表达式匹配 `${...}` 模式
- 递归解析直到没有新的替换
- 支持最大深度限制防止循环引用

### ✅ 难点 2: 条件路由的动态执行（已解决）
**问题**: Judge 节点需要动态决定下一个执行的节点

**解决方案**: 使用 BFS 队列调度
- `WorkflowEngine` 采用 BFS 遍历
- Judge 节点返回 `target_ids` 列表
- 引擎动态将目标节点加入执行队列

### ⏳ 难点 3: LLM 调用的幂等性和重试（部分解决）
**问题**: 网络故障时需要重试，但要避免重复计费

**当前方案**:
- ✅ 基础异常处理
- ✅ Context 缓存结果
- ⏳ 请求 ID 去重（待实现）
- ⏳ 指数退避重试（待实现）

### ✅ 难点 4: 内存管理（已解决）
**问题**: LangChain 常见的内存泄漏来自对象引用链

**解决方案**:
- ✅ Context 对象无全局状态
- ✅ 每次执行创建新的 Context
- ✅ 节点对象可复用
- ✅ 及时清理临时数据

---

## 开发优先级

### ✅ P0 (必须实现) - 已完成
1. ✅ 基础节点类（Start, LLM, End）
2. ✅ 简单工作流执行（线性流程）
3. ✅ 变量引用解析
4. ✅ LLM 调用封装

### ✅ P1 (重要) - 已完成
1. ✅ Judge 条件路由
2. ✅ VariableHandle 节点
3. ✅ 基础错误处理

### ✅ P2 (重要增强) - 部分完成
1. ✅ Web API 服务（FastAPI）- Phase 6.1 完成
2. ⏳ 异步并发执行
3. ⏳ 完善的重试机制

### 📋 P3 (可选优化) - 未开始
1. ⏳ 批处理支持
2. ⏳ 短期记忆
3. ⏳ 可视化界面
4. ⏳ 性能监控

---

## 使用方式（已实现）

### 方式 1: 一键执行
```python
from main import DSL2Py

result = DSL2Py.quick_run(
    yaml_path='template.yml',
    inputs={
        'answer': '光合作用',
        'count': 1,
        'imageurl': 'https://example.com/image.jpg',
        'subject': '生物',
        'question': '植物通过[空格]产生氧气'
    }
)

print(result)
```

### 方式 2: 可复用 Runner
```python
from main import DSL2Py

runner = DSL2Py.from_yaml('template.yml')
result1 = runner.run(inputs1)
result2 = runner.run(inputs2)
```

### 方式 3: 命令行
```bash
python main.py template.yml
```

---

## 后续扩展方向

### ✅ 短期计划（已完成）
- [x] FastAPI 基础服务 ✅
- [x] 异步任务执行 ✅
- [ ] 工作流管理 API（部分完成，列出工作流已实现）

### 📋 中期计划（1-2月）
- [ ] WebSocket 实时推送
- [ ] Web UI 界面
- [ ] 执行历史和统计
- [ ] 性能优化和监控

### 💡 长期愿景（3月+）
- [ ] 可视化工作流编辑器
- [ ] 工作流市场/社区
- [ ] 分布式执行
- [ ] 多语言 SDK
- [ ] 工作流版本管理和 A/B 测试
- [ ] 导出为独立 Python 脚本

---

## 新增节点类型（扩展方向）

- [🚧] **Script 节点** - 执行 Python 脚本代码（实现中 - v0.2.1）
- [ ] **WebHook 节点** - HTTP 请求调用
- [ ] **Database 节点** - 数据库查询/写入
- [ ] **Transform 节点** - 数据转换和映射
- [ ] **Loop 节点** - 循环执行
- [ ] **Parallel 节点** - 并行分支
- [ ] **Cache 节点** - 结果缓存
- [ ] **Delay 节点** - 延迟执行

---

## 项目里程碑

### ✅ v0.1.0 - 核心引擎（已完成）
- 日期: 2025-11-03
- 内容: 完整的工作流执行引擎，支持 5 种核心节点

### ✅ v0.2.0 - API 服务（已完成）
- 日期: 2025-11-04
- 内容: FastAPI 服务化，支持远程调用
- 功能:
  - 9个 REST API 端点
  - 异步任务执行和状态追踪
  - 自动 API 文档（Swagger + ReDoc）
  - 完整使用指南和测试脚本

### 🚧 v0.2.1 - Script 节点支持（进行中）
- 日期: 2025-11-05
- 内容: 新增 Script 节点类型，支持执行 Python 脚本
- 功能:
  - Script 节点实现
  - Python 代码动态执行
  - 输入输出参数映射
  - 错误处理和重试机制

### 📋 v0.3.0 - 可视化（规划）
- 预计: 2025-11-24
- 内容: Web UI 界面，工作流监控

### 💡 v1.0.0 - 生产就绪（愿景）
- 预计: 2025-12
- 内容: 完善的测试、文档、性能优化

---

## 贡献指南

欢迎贡献！优先级：
1. **P0**: Bug 修复
2. **P1**: 核心功能增强（API 服务）
3. **P2**: 性能优化
4. **P3**: 新节点类型
5. **P4**: 文档和示例

---

---

## 🎉 v0.2.0 完成摘要（2025-11-04）

### 新增内容
**API 服务模块**（9个文件）
```
api/
├── __init__.py          # 模块初始化
├── server.py            # FastAPI 主应用（100+ 行）
├── models.py            # 8个 Pydantic 数据模型（150+ 行）
├── tasks.py             # 异步任务管理器（180+ 行）
└── routes/              # API 路由模块
    ├── __init__.py
    ├── workflow.py      # 工作流执行路由（110+ 行）
    ├── status.py        # 状态查询路由（70+ 行）
    └── admin.py         # 管理路由（100+ 行）
```

**启动和测试工具**
- `app.py` - Python 启动脚本（支持参数配置）
- `start_api.sh` - Shell 启动脚本
- `test_api.py` - API 功能测试脚本
- `API_GUIDE.md` - 完整使用指南（400+ 行）

**更新内容**
- `requirements.txt` - 添加 FastAPI、uvicorn、pydantic
- `todo.md` - 更新开发计划和完成状态

### 核心功能
✅ **9个 REST API 端点**
- 服务信息、健康检查
- 工作流列表、异步/同步执行
- 任务状态查询、任务管理

✅ **异步任务系统**
- BackgroundTasks 后台执行
- 状态追踪（pending → running → completed/failed）
- 任务结果和错误存储

✅ **自动文档**
- Swagger UI: `/docs`
- ReDoc: `/redoc`

✅ **生产特性**
- 全局异常处理
- CORS 跨域支持
- 多进程部署支持
- 日志记录

### 使用示例
```bash
# 启动服务
python3 app.py

# 访问文档
open http://localhost:8000/docs

# API 调用
curl http://localhost:8000/health
curl -X POST http://localhost:8000/workflow/run \
  -H "Content-Type: application/json" \
  -d '{"workflow_path": "examples/simple_workflow.yml", "inputs": {...}}'
```

### 技术栈
- FastAPI 0.104+ (高性能 Web 框架)
- Uvicorn (ASGI 服务器)
- Pydantic 2.0+ (数据验证)
- asyncio (异步支持)

### 性能特点
- ✅ 非阻塞异步 I/O
- ✅ 支持多进程部署
- ✅ 轻量级（无重型依赖）
- ✅ 快速响应（FastAPI 高性能）

---

**最后更新**: 2025-11-04
**当前版本**: v0.2.0
**下一步**: Phase 6.2 API 增强功能（WebSocket、认证、可视化） 🚀
