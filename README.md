# CredResolve — Autonomous AI Product & Engineering Agent

An end-to-end AI-native platform where business and operations teams describe ambiguous problems in natural language, and the agent takes ownership of **context gathering, dynamic classification/re-classification, sandboxed bug investigation & patching, PRD authoring with conflict detection, human-in-the-loop approvals, ticket ownership, continuous learning, and evaluation**.

## Quick Start (Single Command)

The backend serves **both** the REST API and the built React frontend from `http://127.0.0.1:8000`:

```bash
# 1. Start the server (uses existing .venv)
.venv/bin/uvicorn backend.main:app --reload --port 8000
```

Open **http://127.0.0.1:8000** in your browser.

### Optional: Development Mode (with Vite HMR)
```bash
# Terminal 1 — Backend
.venv/bin/uvicorn backend.main:app --reload --port 8000

# Terminal 2 — Frontend
npm --prefix frontend run dev
```

### Optional: Connect a Live LLM API Key
By default, the platform runs in deterministic **Local Reasoning Mode** so all 5 mandatory scenarios, real DB queries, real unified diffs, and real `pytest` runs work with **zero external setup**.

To enable live LLM reasoning for arbitrary unseen prompts:
1. Copy `.env.example` to `.env`
2. Add **one** key (`GEMINI_API_KEY`, `OPENAI_API_KEY`, or `ANTHROPIC_API_KEY`)
3. Restart the server — the sidebar will display the active provider (`gemini`, `openai`, or `anthropic`).

## Run the AI Evaluation Harness
```bash
.venv/bin/python -m backend.eval_runner
```
Latest results are written to [evals/results.json](evals/results.json) (currently **8/8 passed, avg score 1.0, avg latency ~221ms**).

## Run the Sample Sandbox Baseline Tests
```bash
.venv/bin/python -m pytest sandbox_app/tests -v
```
Baseline intentionally shows:
- `test_dashboard_counts_only_settled_ist` **FAIL** (`63400.0 != 31900.0` — Scenario 1 bug)
- `test_dialer.py` (3 tests) **PASS** (7 PM RBI/TRAI compliance rule — Scenario 3)
- `test_whatsapp.py` **2 FAIL, 1 PASS** (429 retry + `KeyError: 'due_date'` — Scenario 5)

## Key Documentation
- [ARCHITECTURE.md](ARCHITECTURE.md) — System design, data model, RBAC, and sandbox isolation
- [DECISION_LOG.md](DECISION_LOG.md) — Architectural choices considered, rejected, and implemented
- [LIMITATIONS.md](LIMITATIONS.md) — Known limitations, trade-offs, and next steps
