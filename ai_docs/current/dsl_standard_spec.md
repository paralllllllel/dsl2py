# DSL2Py 标准 DSL 规范草案

## 基本信息

| 项目 | 内容 |
|------|------|
| 名称 | DSL2Py Canonical DSL |
| 版本 | v1alpha1 |
| 状态 | 草案 |
| 适用范围 | 执行引擎、可视化编辑器、平台适配器 |

---

## 设计目标

DSL2Py 需要拥有自己的标准 DSL，而不是直接把某个平台的 YAML 当作内部事实标准。

这样设计的原因：

1. 内部执行模型需要长期稳定，不能绑定某一家平台的字段命名和结构习惯。
2. 后续接入阿里百炼、Dify 等平台时，应通过导入/导出适配器兼容，而不是把平台差异散落到执行器和前端中。
3. 可视化编辑器需要布局、视口、节点 UI 状态等元数据，这些信息不应污染核心执行语义。
4. 标准 DSL 需要支持 round-trip，即“读取 -> 编辑 -> 保存”后仍能保持语义稳定。

---

## 设计原则

1. 内部统一
   执行引擎、校验器、前端编辑器统一依赖 DSL2Py Canonical DSL。

2. 外部兼容
   阿里百炼、Dify 等外部格式统一视为 platform DSL，通过 adapter 映射到 Canonical DSL。

3. 语义与展示分离
   节点执行语义、图连接关系与前端布局信息分层存储。

4. 向前扩展
   保留 `meta`、`extensions`、`vendor` 字段，用于未来扩展和平台专有信息透传。

5. 可逆转换
   节点 `id`、边 `source/target`、Judge 分支、handle 标识在导入导出过程中必须稳定可逆。

---

## 分层模型

标准 DSL 分为 3 层：

1. Canonical DSL
   DSL2Py 内部标准格式。执行器、前端编辑器、校验器都围绕它设计。

2. Import Adapter
   把阿里百炼、Dify 等外部 DSL 转成 Canonical DSL。

3. Export Adapter
   把 Canonical DSL 转成目标平台可以接受的 DSL。

一句话原则：内部只有一种标准，外部可以有多种方言。

---

## 顶层结构

建议的标准 YAML 顶层结构如下：

```yaml
dsl_version: dsl2py/v1alpha1
kind: workflow
metadata:
  id: demo_workflow
  name: 示例工作流
  description: 一个最小可执行工作流
  tags: [demo]
  source:
    platform: dsl2py
    imported_from: null
  created_at: "2026-04-08T00:00:00Z"
  updated_at: "2026-04-08T00:00:00Z"
workflow:
  globals: {}
  graph:
    nodes: []
    edges: []
  ui:
    viewport: {}
    nodes: {}
extensions: {}
vendor: {}
```

### 顶层字段说明

| 字段 | 必填 | 说明 |
|------|------|------|
| `dsl_version` | 是 | DSL 版本号，用于未来升级和迁移 |
| `kind` | 是 | 固定为 `workflow` |
| `metadata` | 是 | 工作流元信息，不参与执行 |
| `workflow` | 是 | 核心执行定义 |
| `extensions` | 否 | DSL2Py 自身扩展字段 |
| `vendor` | 否 | 平台原生字段或导入时的透传信息 |

---

## 核心执行结构

### `workflow.globals`

用于工作流级别的全局配置。

建议承载：

- 运行配置
- 默认模型配置
- 历史轮数
- 超时/重试默认值
- 可被节点覆盖的公共参数

示例：

```yaml
workflow:
  globals:
    history_max_round: 5
    retry:
      max_attempts: 1
    model_defaults:
      provider: dashscope
      model: qwen-max-latest
```

### `workflow.graph`

工作流图定义，包含：

- `nodes`
- `edges`

### `workflow.ui`

前端展示层元数据，不参与执行。

建议包含：

- `viewport`
- `nodes`
- `groups`

---

## 节点规范

### 节点通用结构

```yaml
- id: llm_answer
  type: LLM
  name: AI回答
  inputs: []
  outputs: []
  data: {}
  runtime: {}
  ui: {}
  vendor: {}
```

### 节点通用字段

| 字段 | 必填 | 说明 |
|------|------|------|
| `id` | 是 | 节点唯一标识，整个工作流内唯一 |
| `type` | 是 | 节点类型，如 `Start`、`LLM`、`Judge` |
| `name` | 是 | 节点显示名称 |
| `inputs` | 否 | 输入参数声明或绑定 |
| `outputs` | 否 | 输出参数声明 |
| `data` | 是 | 节点核心业务配置 |
| `runtime` | 否 | 重试、超时、执行策略等运行时配置 |
| `ui` | 否 | 节点局部 UI 信息 |
| `vendor` | 否 | 平台专有字段透传 |

### 字段分工建议

1. `inputs` / `outputs`
   用于参数声明和输入映射，尽量保持跨节点类型一致。

2. `data`
   节点业务语义主体，所有执行所需配置都放这里。

3. `runtime`
   运行时策略，例如超时、重试、错误处理。

4. `ui`
   前端展示信息，例如宽高、是否折叠，不影响执行。

5. `vendor`
   平台导入时未标准化的字段原样挂载，避免信息丢失。

---

## 参数规范

### 输入参数

```yaml
inputs:
  - key: question
    type: string
    source:
      kind: literal
      value: "你好"
```

或引用其他节点：

```yaml
inputs:
  - key: question
    type: string
    source:
      kind: ref
      value: "${start.question}"
```

### 输出参数

```yaml
outputs:
  - key: result
    type: string
    description: 文本输出
```

### `source` 统一结构

建议用统一对象替代当前散落的 `valueFrom` 风格：

```yaml
source:
  kind: literal | ref | system
  value: ...
```

说明：

- `literal`: 直接值
- `ref`: 引用其他节点或模板变量
- `system`: 系统变量，如 `${sys.time}`

这样比 `valueFrom: input/refer` 更统一，也更容易兼容不同平台。

---

## 边规范

### 边结构

```yaml
- id: edge_start_to_llm
  source: start
  target: llm_answer
  source_handle: out
  target_handle: in
  branch_key: null
  metadata: {}
```

### 字段说明

| 字段 | 必填 | 说明 |
|------|------|------|
| `id` | 是 | 边唯一标识 |
| `source` | 是 | 源节点 ID |
| `target` | 是 | 目标节点 ID |
| `source_handle` | 否 | 源端口标识 |
| `target_handle` | 否 | 目标端口标识 |
| `branch_key` | 否 | 对应 Judge 分支标识 |
| `metadata` | 否 | 额外边信息 |

### 命名建议

- 标准字段统一使用 snake_case，例如 `source_handle`
- 平台导出时再映射为目标格式，例如 `sourceHandle`

这能避免内部 DSL 被外部平台字段风格绑住。

---

## 节点类型设计

当前建议先标准化 6 类核心节点：

- `Start`
- `LLM`
- `Judge`
- `VariableHandle`
- `Script`
- `End`

### Start

职责：

- 声明工作流入口参数
- 不执行复杂逻辑

建议结构：

```yaml
- id: start
  type: Start
  name: 开始
  outputs:
    - key: question
      type: string
      description: 用户问题
  data: {}
```

### LLM

职责：

- 构造 prompt
- 调用模型
- 返回文本或结构化结果

建议结构：

```yaml
- id: llm_answer
  type: LLM
  name: AI回答
  outputs:
    - key: result
      type: string
      description: 模型输出
  data:
    prompt:
      system: 你是一个友好的助手
      user: "${start.question}"
    model:
      provider: dashscope
      model: qwen-max-latest
      params:
        temperature: 0.7
    response:
      mode: text
  runtime:
    timeout_seconds: 60
```

### Judge

职责：

- 根据条件决定后续路由

建议结构：

```yaml
- id: judge_subject
  type: Judge
  name: 判断学科
  data:
    branches:
      - key: chinese
        label: 学科为语文
        logic: and
        conditions:
          - operator: equals
            left:
              type: string
              source:
                kind: ref
                value: "${start.subject}"
            right:
              type: string
              source:
                kind: literal
                value: 语文
        targets:
          - llm_chinese
      - key: default
        label: 默认条件
        is_default: true
        targets:
          - llm_general
```

Judge 节点的关键要求：

1. `branches[].key` 必须稳定，供 UI handle 和边映射复用。
2. 默认分支必须显式标记 `is_default: true`，不要只靠 `id=default` 约定。
3. `targets` 是 Judge 的显式语义来源，边是图连接表达；两者应保持一致。

### VariableHandle

职责：

- 模板拼装
- JSON 聚合
- 字段提取和重新映射

建议结构：

```yaml
- id: var_merge
  type: VariableHandle
  name: 变量处理
  outputs:
    - key: result
      type: string
  data:
    mode: template
    template: "${llm_a.result}\n${llm_b.result}"
```

### Script

职责：

- 执行受控脚本逻辑

建议结构：

```yaml
- id: script_score
  type: Script
  name: 本地脚本处理
  outputs:
    - key: result
      type: object
  data:
    language: python
    entrypoint: main
    code: |
      def main(inputs):
          return {"result": inputs.get("content", "")}
  runtime:
    retry:
      max_attempts: 2
      on_error: throw
```

### End

职责：

- 聚合工作流最终输出

建议结构：

```yaml
- id: end
  type: End
  name: 结束
  data:
    response:
      mode: text
      template: "${llm_answer.result}"
```

---

## UI 元数据规范

执行 DSL 与 UI 元数据分开存放。

建议：

```yaml
workflow:
  ui:
    viewport:
      x: 0
      y: 0
      zoom: 1
    nodes:
      start:
        position:
          x: 100
          y: 120
      llm_answer:
        position:
          x: 420
          y: 120
```

### 为什么不建议把 `x/y` 直接混在节点顶层

1. 顶层节点应该主要表达执行语义。
2. `x/y` 属于展示信息，不该影响 parser 和 engine。
3. 后续若支持 group、折叠、颜色、画布视口，继续混在节点上会越来越乱。

如果为了兼容历史文件，导入阶段可以把旧字段 `x/y` 转成 `workflow.ui.nodes[node_id].position`。

---

## 元数据与扩展字段

### `metadata`

工作流基础信息，建议包含：

```yaml
metadata:
  id: fill_blank_score
  name: 填空题评分
  description: 对填空题作答进行评分
  tags: [score, education]
  source:
    platform: alibaba-bailian
    imported_from: llm_dsl/fill_blank_score.yml
```

### `extensions`

DSL2Py 自身扩展能力，例如：

- 编辑器偏好
- 发布配置
- 测试基线

### `vendor`

平台透传区，例如：

```yaml
vendor:
  alibaba_bailian:
    original_app:
      mode: workflow
      subMode: task
```

这样可以保留导入来源信息，但不让执行器依赖它。

---

## 兼容策略

### 对阿里百炼 DSL 的兼容

当前已有 DSL 基本可视为“阿里百炼风格输入”。

建议导入映射如下：

| 现有字段 | Canonical 字段 |
|------|------|
| `version` | `dsl_version` 或 `metadata.source_version` |
| `app.name` | `metadata.name` |
| `workflow.globalConfig` | `workflow.globals` |
| `workflow.graph.nodes` | `workflow.graph.nodes` |
| `workflow.graph.edges` | `workflow.graph.edges` |
| `config.inputParams` | `inputs` |
| `config.outputParams` | `outputs` |
| `config.nodeParam` | `data` |
| `x/y` | `workflow.ui.nodes.<id>.position` |
| `sourceHandle/targetHandle` | `source_handle/target_handle` |

### 对 Dify 的兼容

建议策略不是直接让 engine 读取 Dify 文件，而是：

1. 定义 Dify importer
2. 将 Dify DSL 转为 Canonical DSL
3. 由 Canonical DSL 进入执行和编辑
4. 如有需要，再定义 Dify exporter

这样能把平台兼容复杂度限制在 adapter 层。

---

## 校验规则

标准 DSL 最少应校验以下内容：

1. `dsl_version` 存在且版本可识别
2. `kind == workflow`
3. `workflow.graph.nodes` 和 `workflow.graph.edges` 为列表
4. 节点 `id` 唯一
5. 节点 `type` 已注册或可标记为未知类型
6. 图中恰好一个 `Start`
7. 图中至少一个 `End`
8. 所有边的 `source` 和 `target` 必须指向已存在节点
9. Judge 的 `branches.targets` 与图边关系一致
10. UI 字段缺失时不影响执行

---

## 最小示例

```yaml
dsl_version: dsl2py/v1alpha1
kind: workflow
metadata:
  id: simple_qa
  name: 简单问答
  description: 最小工作流示例
workflow:
  globals:
    history_max_round: 5
  graph:
    nodes:
      - id: start
        type: Start
        name: 开始
        outputs:
          - key: question
            type: string
            description: 用户问题
        data: {}

      - id: llm_answer
        type: LLM
        name: AI回答
        outputs:
          - key: result
            type: string
            description: 模型输出
        data:
          prompt:
            system: 你是一个友好的助手，请简洁回答用户的问题。
            user: "${start.question}"
          model:
            provider: dashscope
            model: qwen-max
            params:
              temperature: 0.7
          response:
            mode: text

      - id: end
        type: End
        name: 结束
        data:
          response:
            mode: text
            template: "${llm_answer.result}"

    edges:
      - id: edge_start_llm
        source: start
        target: llm_answer
        source_handle: out
        target_handle: in
      - id: edge_llm_end
        source: llm_answer
        target: end
        source_handle: out
        target_handle: in

  ui:
    viewport:
      x: 0
      y: 0
      zoom: 1
    nodes:
      start:
        position:
          x: 80
          y: 120
      llm_answer:
        position:
          x: 360
          y: 120
      end:
        position:
          x: 680
          y: 120
```

---

## 迁移建议

建议按 3 步推进：

1. 先定 Canonical DSL
   文档和校验器先基于这份规范稳定下来。

2. 再做阿里百炼 importer
   先把现有 YAML 批量转换成 Canonical DSL，验证执行兼容。

3. 最后做编辑器和其他平台适配
   编辑器只读写 Canonical DSL，Dify 等平台通过独立 importer/exporter 接入。

---

## 当前建议结论

现阶段最适合 DSL2Py 的路线不是“继续沿用某个平台格式作为内部标准”，而是：

1. 立刻确立 DSL2Py Canonical DSL
2. 把现有阿里百炼风格 YAML 视作第一种 import source
3. 可视化编辑器只服务 Canonical DSL
4. Dify 等平台后续通过 adapter 接入

这条路线前期多做一点抽象，后面会省掉很多兼容债务。
