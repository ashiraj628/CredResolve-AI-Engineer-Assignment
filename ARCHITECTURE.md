# Architecture & System Design

## Design Philosophy
This system prioritizes **reliability, auditability, and safety over framework sprawl**:
- **Zero hidden magic**: Pure Python + FastAPI + SQLite + `httpx` + React.
- **No direct production mutations**: Every code patch is applied inside a temporary copy of `sandbox_app/` (`tempfile.TemporaryDirectory`), diffed with `difflib.unified_diff`, and verified by running real `pytest` subprocesses.
- **Evidence before action**: Before classifying or acting, the agent invokes authorized read tools (`search_knowledge`, `check_compliance_rules`, `search_app_logs`, `query_sandbox_db`, `read_sandbox_file`).
- **Human-in-the-loop by default**: Verified fixes produce `pr_review` approval gates; PRDs produce `prd_signoff` gates; conflicting stakeholder inputs preserve agreed decisions and open `conflict_resolution` gates.

## High-Level Architecture

```mermaid
flowchart LR
    UI["React + Tailwind UI<br/>(RBAC Role Switcher)"] -->|REST + X-User-Role| API["FastAPI Backend<br/>(backend/main.py)"]
    API --> RBAC["RBAC Policy Guard<br/>(backend/rbac.py)"]
    API --> AGENT["Autonomous Orchestrator<br/>(backend/agent.py)"]
    AGENT --> LLM["LLM Abstraction<br/>(Gemini / OpenAI / Anthropic / Local)"]
    AGENT --> TOOLS["Authorized Tool Layer<br/>(backend/tools.py)"]
    TOOLS --> SB["Collections Sandbox App<br/>(DB + Logs + Code + Pytest)"]
    TOOLS --> DB[("Platform SQLite DB<br/>Cases, PRDs, Conflicts, Patches,<br/>Tickets, Approvals, Knowledge, Audit")]
    EVAL["Eval Harness<br/>(backend/eval_runner.py)"] --> AGENT
```

## Core Modules

| Module | Responsibility |
| --- | --- |
| `sandbox_app/` | Realistic mini Collections Platform containing real SQLite data, structured logs, compliance config (`08:00–19:00 IST`), intentional bugs (`dashboard.py`, `whatsapp.py`), and `pytest` tests. |
| `backend/db.py` | Persistent SQLite schema for cases, messages, tool traces, versioned PRDs, conflicts, patches, tickets, approvals, knowledge docs, human feedback, audit logs, and eval runs. |
| `backend/rbac.py` | Explicit role policies (`ops_user`, `product_manager`, `engineer`, `admin`). Enforced on API endpoints with 403 responses logged to `audit_events`. |
| `backend/tools.py` | Sandboxed tools with path-traversal protection, read-only SQLite URI (`mode=ro`) for `query_sandbox_db`, unified diff generation, and isolated `pytest` verification. |
| `backend/agent.py` | Multi-turn orchestrator handling context gathering, classification & re-classification history, Scenario 1–5 resolution paths, conflict preservation, and cost/latency accounting. |
| `backend/llm.py` | Unified REST client via `httpx` with automatic fallback to local evidence-grounded mode on missing key or transient API failure. |
| `backend/eval_runner.py` | Runs `evals/test_cases.json` against isolated temporary SQLite databases and persists scored results to `evals/results.json` and `eval_runs`. |

## Data Safety & Failure Recovery
1. **Path Traversal Protection**: `_safe_sandbox_path()` enforces that all file reads/diffs remain strictly inside `sandbox_app/`.
2. **Read-Only DB Access**: `query_sandbox_db()` rejects non-`SELECT` statements and opens SQLite with `?mode=ro`.
3. **Bounded Patch Retries**: Controlled by `MAX_FIX_RETRIES` (default `2`). When automated tests still fail (Scenario 5), the agent halts, retains full failed diffs and `pytest` tracebacks, and escalates with a `critical` ticket.
4. **Conflict Preservation**: Contradictory stakeholder inputs create a new PRD version in `conflict_pending` status while explicitly copying forward `agreed_decisions` untouched.
5. **Outdated Knowledge Flagging**: `search_knowledge()` returns both `active` and `outdated` docs so the agent can warn operators when legacy policies (e.g., `KB-007`) conflict with active rules (`KB-001`).
