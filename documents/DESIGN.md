# DSL 解析和工作流构建设计方案

## 核心流程

```
YAML 文件 → DSL Parser → 节点工厂 → 工作流图 → 执行引擎 → 结果输出
```

---

## 第一步：YAML 结构解析

### 1.1 解析策略
使用 `PyYAML` 或 `ruamel.yaml` 将 YAML 转为 Python 字典：

```python
import yaml

def load_dsl(yaml_path: str) -> dict:
    with open(yaml_path, 'r', encoding='utf-8') as f:
        dsl_dict = yaml.safe_load(f)
    return dsl_dict
```

### 1.2 DSL 数据结构
从 `template.yml` 中提取关键信息：

```python
{
    "app": {
        "mode": "workflow",
        "name": "卷情通_填空题_内容识别"
    },
    "workflow": {
        "graph": {
            "edges": [...],  # 节点连接关系
            "nodes": [...]   # 节点配置列表
        },
        "globalConfig": {...}
    }
}
```

---

## 第二步：节点工厂模式

### 2.1 节点注册表
使用装饰器自动注册节点类型：

```python
# core/registry.py
class NodeRegistry:
    _registry = {}

    @classmethod
    def register(cls, node_type: str):
        """装饰器：注册节点类"""
        def decorator(node_class):
            cls._registry[node_type] = node_class
            return node_class
        return decorator

    @classmethod
    def create_node(cls, node_config: dict):
        """工厂方法：根据配置创建节点实例"""
        node_type = node_config.get('type')
        if node_type not in cls._registry:
            raise ValueError(f"Unknown node type: {node_type}")

        node_class = cls._registry[node_type]
        return node_class(
            id=node_config['id'],
            name=node_config['name'],
            config=node_config['config']
        )
```

### 2.2 节点类注册示例

```python
# nodes/start.py
from core.registry import NodeRegistry
from nodes.base import BaseNode

@NodeRegistry.register('Start')
class StartNode(BaseNode):
    def execute(self, context, inputs: dict):
        # 将外部输入写入 context
        for param in self.config['outputParams']:
            key = param['key']
            context.set_value(self.id, key, inputs.get(key))
        return context.get_node_output(self.id)
```

```python
# nodes/llm.py
@NodeRegistry.register('LLM')
class LLMNode(BaseNode):
    def execute(self, context):
        # 解析提示词中的变量引用
        sys_prompt = self._resolve_template(
            self.config['nodeParam']['sysPromptContent'],
            context
        )
        user_prompt = self._resolve_template(
            self.config['nodeParam']['promptContent'],
            context
        )

        # 调用 LLM API
        result = self.llm_client.chat(
            model=self.config['nodeParam']['modelConfig']['modelId'],
            messages=[
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": user_prompt}
            ]
        )

        # 保存结果到 context
        context.set_value(self.id, 'result', result)
        return {"result": result}
```

---

## 第三步：构建工作流图

### 3.1 图结构表示
使用邻接表存储节点关系：

```python
# core/workflow.py
class WorkflowGraph:
    def __init__(self, dsl_dict: dict):
        self.nodes = {}           # node_id -> Node 对象
        self.edges = []           # 边列表
        self.adjacency = {}       # node_id -> [下游节点ID列表]
        self.reverse_adj = {}     # node_id -> [上游节点ID列表]

        self._build_graph(dsl_dict)

    def _build_graph(self, dsl_dict: dict):
        """从 DSL 构建图结构"""
        workflow = dsl_dict['workflow']

        # 1. 创建所有节点
        for node_config in workflow['graph']['nodes']:
            node = NodeRegistry.create_node(node_config)
            self.nodes[node.id] = node
            self.adjacency[node.id] = []
            self.reverse_adj[node.id] = []

        # 2. 建立边关系
        for edge_config in workflow['graph']['edges']:
            source_id = edge_config['source']
            target_id = edge_config['target']

            self.edges.append({
                'id': edge_config['id'],
                'source': source_id,
                'target': target_id,
                'source_handle': edge_config.get('sourceHandle'),
                'target_handle': edge_config.get('targetHandle')
            })

            # 构建邻接表
            self.adjacency[source_id].append({
                'target': target_id,
                'source_handle': edge_config.get('sourceHandle')
            })
            self.reverse_adj[target_id].append(source_id)
```

### 3.2 特殊处理：Judge 节点的分支
Judge 节点有多个输出 handle，需要特殊标记：

```python
def get_next_nodes(self, node_id: str, context) -> list:
    """获取下一个要执行的节点"""
    node = self.nodes[node_id]

    # 特殊处理 Judge 节点
    if node.type == 'Judge':
        # 执行条件判断，返回匹配的分支
        branch_id = node.evaluate_conditions(context)

        # 找到该分支对应的下游节点
        next_nodes = []
        for edge in self.adjacency[node_id]:
            if edge['source_handle'] == branch_id:
                next_nodes.append(edge['target'])
        return next_nodes

    # 普通节点：返回所有下游节点
    return [edge['target'] for edge in self.adjacency[node_id]]
```

---

## 第四步：执行引擎调度

### 4.1 执行策略：拓扑排序 + 条件分支

```python
# core/engine.py
class WorkflowEngine:
    def __init__(self, graph: WorkflowGraph):
        self.graph = graph
        self.context = WorkflowContext()

    def run(self, inputs: dict) -> dict:
        """执行工作流"""
        # 1. 找到 Start 节点
        start_node = self._find_node_by_type('Start')
        if not start_node:
            raise ValueError("No Start node found")

        # 2. 初始化执行队列（BFS）
        from collections import deque
        queue = deque([start_node.id])
        visited = set()

        # 3. 执行开始节点
        start_node.execute(self.context, inputs)
        visited.add(start_node.id)

        # 4. 广度优先遍历执行
        while queue:
            current_id = queue.popleft()

            # 获取下游节点
            next_node_ids = self.graph.get_next_nodes(current_id, self.context)

            for next_id in next_node_ids:
                if next_id in visited:
                    continue

                # 检查依赖是否满足（所有上游节点已执行）
                if not self._dependencies_ready(next_id, visited):
                    queue.append(next_id)  # 延后执行
                    continue

                # 执行节点
                node = self.graph.nodes[next_id]
                try:
                    node.execute(self.context)
                    visited.add(next_id)

                    # 如果不是 End 节点，加入队列
                    if node.type != 'End':
                        queue.append(next_id)

                except Exception as e:
                    print(f"Error executing node {next_id}: {e}")
                    raise

        # 5. 返回 End 节点的结果
        end_node = self._find_node_by_type('End')
        return self.context.get_node_output(end_node.id)

    def _dependencies_ready(self, node_id: str, visited: set) -> bool:
        """检查节点的所有依赖是否已执行"""
        upstream_nodes = self.graph.reverse_adj[node_id]
        return all(up_id in visited for up_id in upstream_nodes)
```

### 4.2 优化：并行执行
识别可并行执行的节点（无依赖关系的同层节点）：

```python
import asyncio

async def run_async(self, inputs: dict) -> dict:
    """异步并行执行工作流"""
    # ... 初始化代码同上 ...

    # 按层级分组节点
    levels = self._topological_sort()

    for level_nodes in levels:
        # 同一层级的节点并行执行
        tasks = [
            self._execute_node_async(node_id)
            for node_id in level_nodes
        ]
        await asyncio.gather(*tasks)

    return self.context.get_node_output(end_node.id)

async def _execute_node_async(self, node_id: str):
    """异步执行单个节点"""
    node = self.graph.nodes[node_id]
    loop = asyncio.get_event_loop()

    # 在线程池中执行（LLM 调用通常是同步阻塞的）
    result = await loop.run_in_executor(
        None,
        node.execute,
        self.context
    )
    return result
```

---

## 第五步：变量引用解析

### 5.1 Context 上下文管理器

```python
# core/context.py
import re
from typing import Any

class WorkflowContext:
    def __init__(self):
        self._data = {}  # {node_id: {field: value}}

    def set_value(self, node_id: str, field: str, value: Any):
        """存储节点输出"""
        if node_id not in self._data:
            self._data[node_id] = {}
        self._data[node_id][field] = value

    def get_value(self, node_id: str, field: str) -> Any:
        """获取节点输出"""
        return self._data.get(node_id, {}).get(field)

    def get_node_output(self, node_id: str) -> dict:
        """获取节点所有输出"""
        return self._data.get(node_id, {})

    def resolve_reference(self, template: str) -> str:
        """解析模板中的变量引用 ${node.field}"""
        pattern = r'\$\{([^}]+)\}'

        def replacer(match):
            ref = match.group(1)  # 例如: Start_bYxoRU.imageurl
            parts = ref.split('.')

            if len(parts) < 2:
                return match.group(0)  # 无法解析，保持原样

            node_id = parts[0]
            field = '.'.join(parts[1:])

            value = self.get_value(node_id, field)
            return str(value) if value is not None else ''

        return re.sub(pattern, replacer, template)
```

### 5.2 递归解析（支持嵌套引用）

```python
def resolve_reference_recursive(self, template: str, max_depth=10) -> str:
    """递归解析，直到没有变量引用"""
    for _ in range(max_depth):
        resolved = self.resolve_reference(template)
        if resolved == template:  # 没有新的替换
            break
        template = resolved
    return template
```

---

## 第六步：一键构建 API

### 6.1 简洁的外部接口

```python
# main.py
from core.parser import DSLParser
from core.workflow import WorkflowGraph
from core.engine import WorkflowEngine

class DSL2Py:
    @classmethod
    def from_yaml(cls, yaml_path: str):
        """从 YAML 文件加载工作流"""
        # 1. 解析 DSL
        dsl_dict = DSLParser.load(yaml_path)

        # 2. 构建工作流图
        graph = WorkflowGraph(dsl_dict)

        # 3. 创建执行引擎
        engine = WorkflowEngine(graph)

        return engine

    @classmethod
    def quick_run(cls, yaml_path: str, inputs: dict) -> dict:
        """一键执行：加载 + 运行"""
        engine = cls.from_yaml(yaml_path)
        return engine.run(inputs)

# 使用示例
if __name__ == '__main__':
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

---

## 核心优势

### 1. 自动化程度高
- ✅ YAML → 工作流自动转换
- ✅ 节点类型自动识别（工厂模式）
- ✅ 依赖关系自动解析（拓扑排序）
- ✅ 变量引用自动替换（正则解析）

### 2. 扩展性强
- ✅ 新增节点类型只需装饰器注册
- ✅ 支持自定义节点类
- ✅ 支持插件式扩展

### 3. 性能优化
- ✅ 无全局状态，避免内存泄漏
- ✅ Context 对象可序列化（支持分布式）
- ✅ 支持异步并行执行

### 4. 调试友好
- ✅ 每个节点输入/输出可追踪
- ✅ 执行日志完整记录
- ✅ 异常堆栈清晰

---

## 与 LangChain 对比

| 特性 | LangChain | DSL2Py |
|------|-----------|--------|
| 学习曲线 | 陡峭（概念多） | 平缓（纯 Python） |
| 内存管理 | 已知泄漏问题 | 手动管理，可控 |
| 性能 | 较慢（抽象层多） | 快速（直接执行） |
| 灵活性 | 受框架限制 | 完全自定义 |
| 调试难度 | 困难（黑盒多） | 简单（逻辑清晰） |
| 适用场景 | 标准化 LLM 应用 | 定制化工作流 |

---

## 示例：解析 template.yml 的完整流程

```python
# 1. 加载 YAML
dsl_dict = yaml.safe_load(open('template.yml'))

# 2. 提取节点列表
nodes_config = dsl_dict['workflow']['graph']['nodes']
# 输出: [
#   {'id': 'Start_bYxoRU', 'type': 'Start', ...},
#   {'id': 'LLM_7L3I', 'type': 'LLM', ...},
#   ...
# ]

# 3. 创建节点对象
graph = WorkflowGraph(dsl_dict)
# 自动注册 12 个节点:
# - Start_bYxoRU (StartNode)
# - LLM_7L3I (LLMNode)
# - Judge_l74s (JudgeNode)
# - ...

# 4. 构建邻接表
graph.adjacency = {
    'Start_bYxoRU': [{'target': 'LLM_7L3I', 'source_handle': None}],
    'LLM_7L3I': [{'target': 'Judge_l74s', 'source_handle': None}],
    'Judge_l74s': [
        {'target': 'VariableHandle_3tbg', 'source_handle': 'Judge_l74s_UgfP'},
        {'target': 'Judge_rROy', 'source_handle': 'Judge_l74s_default'}
    ],
    ...
}

# 5. 执行工作流
engine = WorkflowEngine(graph)
result = engine.run(inputs={...})

# 执行顺序:
# Start_bYxoRU → LLM_7L3I → Judge_l74s
#   ├─ (未作答) → VariableHandle_3tbg → End_DrQn7F
#   └─ (有内容) → Judge_rROy
#       ├─ (多空) → LLM_KgPi → End_DrQn7F
#       └─ (单空) → LLM_l98G → Judge_Qgge
#           ├─ (语文) → LLM_BxaH → LLM_2iWJ → End_DrQn7F
#           └─ (其他) → LLM_ltP5 → LLM_2iWJ → End_DrQn7F
```

---

## 下一步行动

1. ✅ 已完成设计方案
2. ⬜ 实现基础类（BaseNode, WorkflowContext）
3. ⬜ 实现节点注册表和工厂
4. ⬜ 实现 5 种核心节点
5. ⬜ 实现工作流图构建
6. ⬜ 实现执行引擎
7. ⬜ 测试 template.yml 端到端执行

是否开始编码实现？
