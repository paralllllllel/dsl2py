# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**DSL2Py** is a lightweight workflow engine that converts YAML-based DSL (Domain-Specific Language) files into executable Python workflows. It was built as an alternative to LangChain to avoid memory leak issues and provide better control over workflow execution.

**Current Version**: v0.2.0 (API service complete)

## Running and Testing

### Start the workflow engine (CLI)
```bash
# Quick test with sample workflow
python3 main.py template.yml

# Or via Python API
python3 test_simple.py
```

### Start the API server
```bash
# Method 1: Direct Python
python3 app.py

# Method 2: With auto-reload (development)
python3 app.py --reload

# Method 3: Production with multiple workers
python3 app.py --workers 4
```

### Test the API
```bash
# Run API tests
python3 test_api.py

# Or access Swagger UI
# http://localhost:8000/docs
```

### Configuration
API keys are read from `config.ini` in the project root with this priority:
1. Explicit function parameters
2. Environment variables (`DASHSCOPE_API_KEY`, `DASHSCOPE_BASE_URL`)
3. Values in `config.ini`
4. Default values

## Core Architecture

### Execution Flow
```
YAML DSL → DSLParser → WorkflowGraph → WorkflowEngine (BFS) → Result
```

### Key Components

**1. Node System (Decorator-based Factory Pattern)**
- All nodes inherit from `BaseNode` (`nodes/base.py`)
- Nodes auto-register via `@NodeRegistry.register('NodeType')` decorator
- 6 built-in node types: Start, LLM, Judge, VariableHandle, Script, End
- To add a new node type: create class in `nodes/`, decorate with `@NodeRegistry.register()`, implement `execute(context, **kwargs)`

**2. Context Management (`core/context.py`)**
- `WorkflowContext` stores all node outputs as `{node_id: {field: value}}`
- Variable references like `${Start_node.imageurl}` are resolved recursively
- **Critical**: Unexecuted nodes (from unselected branches) resolve to empty strings, not the literal `${...}` text

**3. Workflow Graph (`core/workflow.py`)**
- Built from DSL using adjacency list representation
- `get_next_nodes()` handles conditional routing for Judge nodes
- Judge nodes return `target_ids` based on matched branch conditions

**4. Execution Engine (`core/engine.py` - BFS with branch support)**
- **Critical implementation details**:
  - Executes **current** node from queue, not downstream nodes
  - Start node is executed before BFS, then skipped in main loop
  - End nodes skip dependency checking (may have multiple upstream branches, only some execute)
  - Other nodes with multiple upstream: retry up to 3 times for dependencies, then force execute (handles multi-branch convergence)
  - Judge nodes save `target_ids` to context for routing
  - Uses `queued` set to prevent duplicate node enqueueing
  - Dependency checking: all upstream nodes must be in `visited` set before execution (except End nodes)

**5. LLM Integration (`utils/llm_client.py`, `nodes/llm.py`)**
- Uses OpenAI SDK for API compatibility (DashScope, OpenAI, Azure, etc.)
- Vision model detection:
  - Checks `capabilities` field for 'VU'
  - OR checks if `vlImageUrl` parameter exists
  - OR checks if model name contains 'vl' or 'vision'
- Vision models require `content` as list with `type: image_url` objects

**6. Script Node (`nodes/script.py`)**
- Executes user-provided Python code via `exec()`
- Must define a `main()` function that returns a dict
- Supports retry mechanism (configurable via `retryConfig`)
- Error handling strategies: `noop` (return null), `fallback` (use default value), `throw` (raise exception)
- Input parameters passed as `params` variable in script globals
- Script execution is sandboxed with limited globals (`json` module + input params)

### Critical Branch Routing Logic

**Judge Node Execution (`nodes/judge.py`)**:
1. Separate conditional branches from default branch
2. Evaluate conditional branches first (in order)
3. Only use default branch if no conditions match
4. **Must save `target_ids` to context** for engine to read
5. Returns `{branch_id, branch_label, target_ids}`

**Engine Routing**:
- `get_next_nodes()` reads `target_ids` from Judge node's context output
- Only queues the nodes in `target_ids`, skipping other downstream nodes

### Variable Reference Resolution

**Pattern**: `${node_id.field_name}` or `${sys.variable}`

**Resolution behavior**:
- If node executed and field exists: replace with value
- If node executed but field missing: keep literal (likely config error)
- If node not executed (branch not taken): replace with empty string

**Common usage**:
```yaml
promptContent: "Process this image: ${Start_node.imageurl}"
```

## Project Structure

```
dsl2py/
├── core/                 # Core workflow engine
│   ├── context.py       # Variable resolution & node output storage
│   ├── registry.py      # Node factory with decorator registration
│   ├── parser.py        # YAML DSL parser
│   ├── workflow.py      # Graph construction & traversal
│   └── engine.py        # BFS execution engine
├── nodes/               # Node implementations
│   ├── base.py         # Abstract base class
│   ├── start.py        # Workflow entry point
│   ├── llm.py          # LLM API calls (text & vision)
│   ├── judge.py        # Conditional routing
│   ├── variable.py     # Template rendering
│   └── end.py          # Result formatting
├── api/                # FastAPI service (v0.2.0)
│   ├── server.py       # FastAPI app setup
│   ├── models.py       # Pydantic data models
│   ├── tasks.py        # Async task manager
│   ├── workflow_cache.py  # Workflow runner cache (based on file mtime)
│   ├── config.py       # API configuration management
│   └── routes/         # API endpoints (workflow, status, admin, cache)
├── utils/
│   └── llm_client.py   # OpenAI-compatible LLM wrapper
├── main.py             # CLI entry & high-level API
├── app.py              # API server launcher
├── config.ini          # LLM API configuration
└── template.yml        # Sample complex workflow
```

## Common Debugging Issues

### Issue: Judge node routing all branches instead of selected one
**Cause**: Judge node didn't save `target_ids` to context
**Fix**: Add `context.set_value(self.id, 'target_ids', target_ids)` after branch matching

### Issue: Vision model not being called despite `vlImageUrl` parameter
**Cause**: Detection logic only checked `capabilities` field
**Fix**: Detection now also checks for `vlImageUrl` parameter and model name patterns

### Issue: End node not executing / BFS infinite loop
**Cause**: Dependency checking blocked nodes with multiple upstream branches
**Fix**: End nodes skip dependency check; other multi-upstream nodes force-execute after 3 retries

### Issue: Result shows `${NodeID.field}` instead of value
**Cause**: Unexecuted nodes (from unselected branches) weren't handled
**Fix**: Context resolution returns empty string for unexecuted nodes

## DSL Workflow Format

Workflows are defined in YAML with this structure:
- `workflow.graph.nodes[]`: Node definitions with id, type, name, config
- `workflow.graph.edges[]`: Connections between nodes (source/target)
- Node configs vary by type (see `DESIGN.md` for details)

Example minimal workflow in `examples/simple_workflow.yml`

## API Endpoints (v0.2.0)

9 REST endpoints available:
- `POST /workflow/run` - Async workflow execution
- `POST /workflow/run-sync` - Sync workflow execution
- `GET /task/{task_id}` - Query task status
- `GET /workflows` - List available workflows
- `GET /health` - Service health check
- Plus task management and cache control endpoints (see `API_GUIDE.md`)

Access Swagger docs at `http://localhost:8000/docs`

### Workflow Caching
- API layer caches loaded `WorkflowRunner` instances by file path
- Cache invalidation triggered by file modification time (`mtime`) changes
- Cache can be disabled in `config.ini` via `cache_enabled = false` in `[workflow]` section
- Manual cache control via `/cache/*` endpoints
- Each cached runner has isolated context (no cross-request contamination)

## Development Notes

- **Always use `python3`**, not `python` (system uses Python 3.x)
- LLM client uses OpenAI SDK for multi-vendor compatibility
- BFS execution is non-recursive to avoid stack overflow on large workflows
- Context objects are created per-execution (no global state) to prevent memory leaks
- Log messages use `logger.info()` for execution flow, `logger.debug()` for details
