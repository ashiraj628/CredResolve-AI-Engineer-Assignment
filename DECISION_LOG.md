# Architectural Decision Log

Per Section 6 of the assignment brief, this log captures the approaches considered, rejected, and implemented, along with the reasoning behind each decision.

## 1. Custom Tool Orchestrator vs. Heavy Agent Framework (LangGraph / CrewAI)
- **Considered**: LangGraph, CrewAI, AutoGen.
- **Rejected**: Heavy frameworks obscure control flow, complicate live modification during evaluation interviews, and introduce brittle dependency stacks without solving the core problem.
- **Implemented**: A clean, ~450-line Python orchestrator (`backend/agent.py`) + explicit tool registry (`backend/tools.py`). Every tool call, latency, input, and output is directly persisted to SQLite (`tool_traces`).

## 2. Dual-Mode LLM Execution (Live Provider + Deterministic Local Fallback)
- **Considered**: Requiring an OpenAI/Gemini API key to start the app.
- **Rejected**: Reviewers without a pre-configured key would hit immediate startup failures or empty demos.
- **Implemented**: `backend/llm.py` supports **Gemini**, **OpenAI**, and **Anthropic** via plain `httpx` REST calls when `.env` provides a key, and gracefully falls back to a deterministic evidence-grounded engine (`local`) so all 5 mandatory scenarios, real DB queries, real unified diffs, and real `pytest` runs work out of the box.

## 3. Isolated Temp-Directory Patch Verification vs. Mutating Working Tree
- **Considered**: Modifying `sandbox_app/` files directly and running `git checkout` afterward.
- **Rejected**: Risky for concurrent requests, leaves dirty state on crash, and makes Scenario 1 / Scenario 5 demos non-repeatable.
- **Implemented**: `tool_propose_and_verify_patch()` copies `sandbox_app/` to a `tempfile.TemporaryDirectory()`, applies the candidate patch, runs real `pytest`, captures the unified diff + test stdout/stderr, and cleans up automatically.

## 4. SQLite (WAL) vs. Postgres + Redis + Vector DB
- **Considered**: Docker Compose with Postgres, Redis, and Qdrant/Chroma.
- **Rejected**: Adds operational friction for a 7-day assignment where local reproducibility matters most.
- **Implemented**: Single-file SQLite (`backend/data/platform.db`) with WAL mode, foreign keys, and clean relational schema. All knowledge retrieval uses deterministic token-weighted scoring with explicit `status` (`active` vs `outdated`) tie-breaking.

## 5. Honest Escalation on Scenario 5 vs. Faking a Passing Retry
- **Considered**: Making Attempt 2 pass `pytest` to show a "happy ending".
- **Rejected**: Section 4 (Scenario 5) explicitly evaluates failure handling, revisiting assumptions, and escalation when tests fail.
- **Implemented**: Attempt 1 genuinely fails with `KeyError: 'due_date'`; Attempt 2 genuinely revisits the assumption to add `string.Formatter()` validation, then fails `test_whatsapp_does_not_retry_on_400_client_error`; hitting `MAX_FIX_RETRIES=2` triggers a `critical` escalation ticket with both diffs and full tracebacks.

## 6. Single-Origin Deployment (FastAPI Serving Built React SPA)
- **Considered**: Requiring reviewers to run two separate dev servers (`uvicorn` + `vite`).
- **Implemented**: FastAPI mounts `frontend/dist` at `/` while keeping `/api/*` for REST calls. One command (`uvicorn backend.main:app`) launches the complete working product.
