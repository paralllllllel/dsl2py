# DSL2Py 快速入门指南

## 项目完成状态 ✅

所有核心功能已实现完成：

- ✅ 项目目录结构
- ✅ 上下文管理器 (WorkflowContext)
- ✅ 节点注册表 (NodeRegistry)
- ✅ 节点基类 (BaseNode)
- ✅ 5种核心节点 (Start, LLM, Judge, VariableHandle, End)
- ✅ LLM 客户端封装
- ✅ DSL 解析器
- ✅ 工作流图构建
- ✅ 执行引擎
- ✅ 主入口和测试

---

## 项目结构

```
dsl2py/
├── core/                      # 核心模块
│   ├── context.py            # 上下文管理器（变量引用解析）
│   ├── registry.py           # 节点注册表（工厂模式）
│   ├── parser.py             # DSL解析器（YAML→字典）
│   ├── workflow.py           # 工作流图（节点+边）
│   └── engine.py             # 执行引擎（BFS调度）
├── nodes/                     # 节点实现
│   ├── base.py               # 节点基类
│   ├── start.py              # 开始节点
│   ├── end.py                # 结束节点
│   ├── llm.py                # LLM调用节点
│   ├── judge.py              # 条件判断节点
│   └── variable.py           # 变量处理节点
├── utils/                     # 工具模块
│   ├── expression.py         # 表达式解析
│   └── llm_client.py         # LLM客户端
├── examples/                  # 示例
│   └── simple_workflow.yml   # 简单示例
├── main.py                    # 主入口
├── test_simple.py             # 测试脚本
├── template.yml               # 复杂工作流示例
├── README.md                  # 项目说明
├── DESIGN.md                  # 设计方案
├── todo.md                    # 开发计划
└── requirements.txt           # 依赖
```

---

## 快速开始

### 1. 配置环境变量

```bash
# 设置 API Key
export DASHSCOPE_API_KEY="sk-your-api-key-here"

# 可选：设置 Base URL
export DASHSCOPE_BASE_URL="https://dashscope.aliyuncs.com/compatible-mode/v1"
```

### 2. 运行简单测试

```bash
# 使用简单工作流测试
python test_simple.py
```

### 3. 运行完整工作流

```bash
# 使用 template.yml（填空题识别工作流）
python main.py template.yml
```

---

## 使用示例

### 方式 1: 一键执行

```python
from main import DSL2Py

# 准备输入数据
inputs = {
    'answer': '光合作用',
    'count': 1,
    'imageurl': 'https://example.com/image.jpg',
    'subject': '生物',
    'question': '植物通过[空格]产生氧气'
}

# 一键执行
result = DSL2Py.quick_run('template.yml', inputs)
print(result)
```

### 方式 2: 可复用的 Runner

```python
from main import DSL2Py

# 加载工作流（只加载一次）
runner = DSL2Py.from_yaml('template.yml')

# 可以执行多次
result1 = runner.run(inputs1)
result2 = runner.run(inputs2)
```

### 方式 3: 完全自定义

```python
from core import DSLParser, WorkflowGraph, WorkflowEngine
from utils import LLMClient

# 1. 解析 DSL
dsl_dict = DSLParser.load_and_validate('template.yml')

# 2. 构建工作流图
graph = WorkflowGraph(dsl_dict)

# 3. 创建 LLM 客户端
llm_client = LLMClient(
    api_key="your-api-key",
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
)

# 4. 创建执行引擎
engine = WorkflowEngine(graph, llm_client=llm_client)

# 5. 执行
result = engine.run(inputs)
```

---

## 核心功能说明

### 1. 自动节点注册

使用装饰器自动注册节点类型：

```python
from core.registry import NodeRegistry
from nodes.base import BaseNode

@NodeRegistry.register('MyCustomNode')
class MyCustomNode(BaseNode):
    def execute(self, context, **kwargs):
        # 你的自定义逻辑
        return {'result': 'custom output'}
```

### 2. 变量引用解析

在 YAML 中使用 `${node_id.field}` 语法：

```yaml
promptContent: "题目：${Start_001.question}"
```

会自动解析为实际值。

### 3. 条件路由

Judge 节点支持条件分支：

```yaml
branches:
  - id: branch_a
    label: "条件A"
    logic: and
    conditions:
      - operator: equals
        left:
          type: String
          value: "${Start_001.subject}"
          valueFrom: refer
        right:
          value: "语文"
          valueFrom: input
    targetIds:
      - LLM_002
  - id: default
    label: "默认"
    targetIds:
      - LLM_003
```

### 4. LLM 调用

支持文本和视觉模型：

```yaml
type: LLM
config:
  nodeParam:
    sysPromptContent: "你是一个助手"
    promptContent: "${Start_001.question}"
    modelConfig:
      modelId: qwen-max
      params:
        temperature: 0.7
      # 视觉模型需要额外参数
      referParams:
        - key: vlImageUrl
          value: "${Start_001.imageurl}"
      capabilities:
        - VU  # Vision Understanding
```

---

## 核心设计优势

### 1. 轻量级
- 纯 Python 实现，无重型框架依赖
- 只需 PyYAML 和 OpenAI SDK

### 2. 零内存泄漏
- 手动管理上下文生命周期
- 避免 LangChain 式的内存问题

### 3. 高度自动化
- YAML → 工作流自动转换
- 节点类型自动识别
- 变量引用自动解析

### 4. 灵活扩展
- 装饰器式节点注册
- 支持自定义节点类型
- 插件式架构

### 5. 智能调度
- 自动检测循环依赖
- BFS 广度优先遍历
- 支持条件分支

---

## 工作流执行流程

```
1. 加载 YAML
   ↓
2. 解析 DSL 字典
   ↓
3. 创建节点对象（工厂模式）
   ↓
4. 构建工作流图（邻接表）
   ↓
5. 检测循环依赖
   ↓
6. BFS 执行节点
   ↓
7. 返回 End 节点结果
```

---

## 支持的节点类型

| 节点类型 | 功能 | 说明 |
|---------|------|------|
| Start | 工作流入口 | 接收外部输入 |
| End | 工作流出口 | 格式化输出 |
| LLM | AI 模型调用 | 支持文本/视觉模型 |
| Judge | 条件路由 | 支持复杂条件判断 |
| VariableHandle | 变量处理 | 模板渲染/JSON转换 |

---

## 下一步

### 立即测试
```bash
# 1. 确保环境变量已设置
echo $DASHSCOPE_API_KEY

# 2. 运行简单测试
python test_simple.py

# 3. 运行完整工作流
python main.py template.yml
```

### 自定义开发

1. 查看 `DESIGN.md` 了解架构设计
2. 查看 `todo.md` 了解开发计划
3. 参考 `nodes/` 目录下的节点实现
4. 创建自己的节点类型

### 性能优化

未来可以实现：
- 异步并行执行（`asyncio`）
- 节点级缓存
- 工作流可视化编辑器
- 分布式执行

---

## 常见问题

### Q: 如何添加新的节点类型？

A: 继承 `BaseNode` 并使用装饰器注册：

```python
@NodeRegistry.register('MyNode')
class MyNode(BaseNode):
    def execute(self, context, **kwargs):
        # 实现你的逻辑
        return {'result': '...'}
```

### Q: 如何支持其他 LLM 厂商？

A: 只要兼容 OpenAI API 格式即可，修改 `base_url` 即可：

```python
llm_client = LLMClient(
    api_key="your-key",
    base_url="https://api.your-provider.com/v1"
)
```

### Q: 性能如何？

A: 比 LangChain 快很多，因为：
- 没有多层抽象
- 直接执行，无中间层
- 手动内存管理

---

## 联系方式

如有问题，请查看：
- `README.md` - 项目说明
- `DESIGN.md` - 设计方案
- `todo.md` - 开发计划
