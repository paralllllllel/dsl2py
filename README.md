# DSL2Py - DSL to Python Workflow Engine

一个轻量级的工作流引擎，将 YAML 格式的 DSL 转换为可执行的 Python 代码。

## 特性

- **轻量级设计**: 纯 Python 实现，无重型依赖
- **零内存泄漏**: 手动管理上下文生命周期，避免 LangChain 式的内存问题
- **自动化程度高**: YAML → 工作流自动转换，节点类型自动识别
- **灵活扩展**: 支持自定义节点类型，装饰器式注册
- **多厂商支持**: 兼容 OpenAI、DashScope 等多个 LLM 厂商

## 安装

```bash
pip install -r requirements.txt
```

## 快速开始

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

### 方式 2: 更灵活的控制

```python
from main import DSL2Py

# 加载工作流
runner = DSL2Py.from_yaml('template.yml')

# 执行多次（可重用）
result1 = runner.run(inputs1)
result2 = runner.run(inputs2)
```

### 方式 3: 命令行执行

```bash
python main.py template.yml
```

## 支持的节点类型

- **Start**: 工作流起始节点，接收外部输入
- **End**: 工作流结束节点，格式化输出结果
- **LLM**: 大语言模型调用节点（支持文本和视觉模型）
- **Judge**: 条件判断和路由节点
- **VariableHandle**: 变量处理和模板渲染节点

## 环境变量配置

```bash
# DashScope API Key
export DASHSCOPE_API_KEY="your-api-key"

# API Base URL (可选)
export DASHSCOPE_BASE_URL="https://dashscope.aliyuncs.com/compatible-mode/v1"
```

## 项目结构

```
dsl2py/
├── core/                   # 核心模块
│   ├── context.py         # 上下文管理器
│   ├── registry.py        # 节点注册表
│   ├── parser.py          # DSL 解析器
│   ├── workflow.py        # 工作流图
│   └── engine.py          # 执行引擎
├── nodes/                 # 节点实现
│   ├── base.py           # 节点基类
│   ├── start.py          # Start 节点
│   ├── end.py            # End 节点
│   ├── llm.py            # LLM 节点
│   ├── judge.py          # Judge 节点
│   └── variable.py       # VariableHandle 节点
├── utils/                # 工具模块
│   ├── expression.py     # 表达式解析
│   └── llm_client.py     # LLM 客户端
└── main.py               # 主入口
```

## 核心设计

### 节点注册机制

使用装饰器自动注册节点类型：

```python
from core.registry import NodeRegistry
from nodes.base import BaseNode

@NodeRegistry.register('CustomNode')
class CustomNode(BaseNode):
    def execute(self, context, **kwargs):
        # 实现自定义逻辑
        return {'result': 'custom output'}
```

### 变量引用解析

支持在配置中使用变量引用：

```yaml
promptContent: "题目是：${Start_bYxoRU.question}"
```

会自动解析为实际值：

```
题目是：植物通过[空格]产生氧气
```

### 条件路由

Judge 节点支持复杂的条件判断：

```yaml
conditions:
  - operator: greater
    left:
      type: Number
      value: "${Start_bYxoRU.count}"
      valueFrom: refer
    right:
      value: "1"
      valueFrom: input
```

## 与 LangChain 对比

| 特性 | LangChain | DSL2Py |
|------|-----------|--------|
| 学习曲线 | 陡峭 | 平缓 |
| 内存管理 | 已知泄漏问题 | 手动可控 |
| 性能 | 较慢 | 快速 |
| 灵活性 | 受框架限制 | 完全自定义 |
| 适用场景 | 标准化应用 | 定制化工作流 |

## 开发计划

查看 `todo.md` 和 `DESIGN.md` 了解详细的开发计划和设计方案。

## License

MIT
