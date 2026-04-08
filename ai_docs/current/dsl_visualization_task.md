# DSL 工作流可视化集成

## 基本信息

| 项目 | 内容 |
|------|------|
| 负责人 | Ethan |
| 创建时间 | 2026-04-08 |
| 状态 | 进行中 |

---

## 任务目标

为 `dsl2py` 项目添加一个基于 Web 的可视化编辑器，允许用户通过拖拽节点的方式查看、修改和保存 YAML 工作流文件，并保证 DSL 在“读取 -> 编辑 -> 保存”过程中结构稳定、语义不丢失。目标是在不改变现有执行引擎核心逻辑的前提下，提升工作流设计的直观性和开发效率。

---

## 进度追踪

### 已完成
- [x] 确定技术选型：React Flow + Vite + CSS Modules
- [x] 完成现有 DSL 图结构分析（`workflow.graph.nodes/edges` 适合映射为前端画布模型）

### 进行中
- [ ] 初始化前端脚手架 (基于 Vite + React)
- [ ] 设计 DSL <-> React Flow Data 的转换器 (Adapter)
- [ ] 明确布局信息与业务 DSL 字段的存储边界

### 待完成
- [ ] 开发自定义节点组件 (Start, End, LLM, Judge, Script, VariableHandle)
- [ ] 实现前端通过 FastAPI 接口读取/写入本地 YAML 文件
- [ ] 集成属性编辑器（Side Panel）用于修改节点配置
- [ ] 增加保存前校验，确保生成 DSL 可被现有解析器和执行引擎接受
- [ ] 增加最小回归测试，覆盖 DSL round-trip 与核心节点编辑场景

### 下一步
> 接下来需要：先定义 DSL round-trip 规则、可编辑目录范围和布局数据存储方案，再初始化 `frontend` 目录和基础画布。

---

## 技术方案

### 关键模块/文件预计

| 名称 | 路径 | 作用 |
|------|------|------|
| `WorkflowAdapter` | `frontend/src/utils/adapter.ts` | 负责 YAML 对象与 React Flow Nodes/Edges 的互相转换 |
| `NodeImplementations` | `frontend/src/components/nodes/` | 各类自定义节点的 React 实现 |
| `Editor Router` | `api/routes/editor.py` | 提供工作流列表、读取 DSL、保存 DSL 的编辑器接口 |
| `Frontend Entry` | `frontend/src/App.tsx` | 编辑器主入口，组织画布、工具栏、属性面板 |
| `Static Mount` | `api/server.py` | 在生产模式下挂载前端静态资源或保留独立部署入口 |

### 架构设计
```mermaid
graph LR
    YAML[Local YAML Files] <--> Backend[FastAPI Backend]
    Backend <--> Adapter[Frontend Adapter]
    Adapter <--> UI[React Flow Canvas]
    UI <--> Properties[Property Editor SidePanel]
```

### 数据边界

1. 执行语义数据
   由现有 YAML DSL 定义，包括节点类型、节点参数、边关系、Judge 分支等，保存时必须完整保留。

2. 展示布局数据
   由可视化编辑器使用，包括节点坐标、缩放视口、折叠状态等。需要明确以下两种方案之一：
   - 写回 YAML 的扩展字段，如 `meta.position`
   - 独立存储为单独布局文件，如 `xxx.layout.json`

3. 非识别字段保留策略
   Adapter 需要尽量保留未参与编辑的原始字段，避免前端保存后丢失未来扩展字段或手工补充配置。

### 接口设计约束

1. 编辑接口与执行接口分离
   编辑器相关 API 单独放在 `api/routes/editor.py`，避免与现有 `/workflow/run`、`/workflow/run-sync` 职责混杂。

2. 文件访问范围受限
   仅允许读取和保存预设工作流目录中的文件，例如 `examples/`、`llm_dsl/` 或配置中声明的白名单目录。禁止任意相对路径直传，避免路径穿越和误改系统文件。

3. 保存前校验
   保存 DSL 时必须复用现有解析/校验逻辑，至少经过 `DSLParser.validate()`，必要时增加编辑器专用的结构校验。

4. 前端依赖独立管理
   React 前端依赖通过 `frontend/package.json` 管理，不写入 Python 的 `requirements.txt`。

### Round-trip 设计原则

1. 读取 YAML 后转换为 React Flow 数据时，节点 `id`、`type`、边 `source/target/sourceHandle/targetHandle` 必须可逆。
2. Judge 节点的条件分支与默认分支需要有稳定映射，不能只在 UI 层推断。
3. 如果用户未修改某节点的高级字段，保存时应尽量原样保留。
4. 若前端无法识别某节点类型，应允许以“未知节点”方式展示，而不是直接丢弃。

---

## 关键决策

### 决策1: 使用 React Flow 而非完整 Fork 平台

**问题**: 是独立开发可视化功能还是重构 Langflow/Flowise？

**决策**: 在本项目内新增 `frontend` 目录，独立集成 React Flow 库。

**理由**: `dsl2py` 核心目标是轻量化。Langflow 等平台过于臃肿且 DSL 模式不匹配，自定义集成能保持项目简洁，并且更容易贴合本项目现有 DSL 结构。

### 决策2: 编辑器 API 单独建路由

**问题**: 编辑器读写接口是否复用现有 `workflow` 路由？

**决策**: 新增 `api/routes/editor.py`，由 `api/server.py` 统一注册。

**理由**: 工作流执行与工作流编辑是两类不同职责。拆分路由有利于权限控制、接口演进和后续维护。

### 决策3: 先定义 round-trip 规则，再开始组件开发

**问题**: 是否可以先做画布，再回头补 DSL 适配细节？

**决策**: 不先堆 UI，优先定义 Adapter 的输入输出契约、字段保留策略和布局存储方案。

**理由**: 这个项目的核心风险不在“能否画出来”，而在“保存后 DSL 是否还能稳定执行”。如果 round-trip 规则不先明确，越往后改动成本越高。

---

## 变更文件清单

### 新增文件

| 文件 | 说明 |
|------|------|
| `frontend/` | 完整的 React 前端工程目录 |
| `api/routes/editor.py` | 专门处理编辑器逻辑的 API 路由 |
| `frontend/package.json` | 前端依赖与构建脚本定义 |
| `frontend/src/utils/adapter.ts` | DSL 与 React Flow 数据的双向转换器 |

### 修改文件

| 文件 | 修改内容 |
|------|----------|
| `api/server.py` | 注册编辑器 API 路由，并视部署方式决定是否挂载前端静态目录 |
| `app.py` | 如有必要，仅补充前端开发模式相关启动说明，不承担应用挂载职责 |

### 暂不修改

| 文件 | 原因 |
|------|------|
| `requirements.txt` | 前端工程应独立管理依赖，不应混入 Python 依赖清单 |

---

## 风险与注意事项

### 风险1: 保存后 DSL 语义漂移

如果 Adapter 在转换时丢失字段、重排分支语义或错误生成 handle 关系，可能导致工作流还能打开但无法正确执行。

### 风险2: Judge 节点映射复杂

Judge 节点既有条件逻辑又影响路由，是最容易在前后端转换中失真的部分，需要优先定义数据结构。

### 风险3: 本地文件读写安全

编辑器如果直接接受任意路径，会带来路径穿越、误覆盖配置文件等风险，接口设计必须限制工作目录范围。

### 风险4: UI 布局与 DSL 语义耦合

如果把布局字段直接混入核心 DSL，又没有命名规范，后续可能污染执行模型；需要提前决定布局元数据的归属。

---

## 完成总结（任务完成后填写）

### 实现概述
[待填写]

### 经验教训
[待填写]
