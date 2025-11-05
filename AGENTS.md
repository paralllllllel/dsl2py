# Repository Guidelines

## Project Structure & Module Organization
- `core/` hosts parsing, registry, workflow graph, and engine code; keep orchestration logic consolidated here.
- `nodes/` implements node classes; extend `BaseNode` and register via `NodeRegistry.register` for new types.
- `utils/` stores shared helpers such as `log_config` and `llm_client`; avoid duplicating utility code inside nodes.
- `api/` contains the FastAPI surface and routers, with `app.py` wrapping `uvicorn` for local and production starts.
- DSL samples live in `examples/`; tests reside in `test_simple.py`, `test_api.py`, and the `tests/` package.

## Build, Test, and Development Commands
- Bootstrap: `python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`.
- Execute a DSL: `python main.py template.yml` or invoke `DSL2Py.quick_run(...)` within notebooks or scripts.
- Start the API: `python app.py --reload` during development or `bash start_api.sh` when mimicking production flags.
- Run checks: `python -m pytest` collects all `test_*.py`; `python test_simple.py` remains a quick smoke that streams to `main.log`.

## Coding Style & Naming Conventions
- Follow PEP 8 with 4-space indentation and add type hints when possible; match the existing Chinese-forward docstring tone unless context requires English.
- Keep constants uppercased (`MAX_RETRIES`), classes in `CapWords`, functions and variables in `snake_case`, and preserve YAML node identifiers for reference resolution.
- Reuse `utils.log_config.setup_all_logs` for new entry points to keep log rotation uniform; avoid ad-hoc logging setup.

## Testing Guidelines
- Place pytest cases under `tests/` with descriptive names (`test_parser_branching.py`) and mirror YAML node IDs for clarity.
- Assert on structured outputs instead of log text; stub LLM calls through helpers in `utils.llm_client`.
- Target parser edge cases, variable resolution, and workflow branching; pair new API endpoints with FastAPI client tests in `tests/api/`.

## Commit & Pull Request Guidelines
- Local Git history is unavailable here; emulate Conventional Commits (`feat:`, `fix:`, `docs:`) with imperative summaries ≤72 chars and optional scopes (`feat(parser): support nested judge`).
- Squash debug commits before opening a PR; include intent, test evidence (`python -m pytest`), and flag YAML schema or config changes.
- Link tracking issues when possible and attach screenshots or log excerpts for API-facing work; request reviews from owners of touched modules.

## Environment & Configuration Tips
- Export `DASHSCOPE_API_KEY` (and optional `DASHSCOPE_BASE_URL`) before exercising LLM-backed nodes or the API.
- Keep secrets out of YAML; prefer `${sys.*}` placeholders and document required runtime values in `config.ini` or deployment manifests.
