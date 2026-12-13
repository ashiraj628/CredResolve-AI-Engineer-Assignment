from __future__ import annotations

import difflib
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from .config import BASE_DIR, SANDBOX_DIR
from .db import get_conn, new_id, row_to_dict, utc_now

from sandbox_app.app.db import DB_PATH as SANDBOX_DB_PATH, init_sandbox_db


def record_trace(
    case_id: str,
    tool_name: str,
    tool_input: dict[str, Any],
    tool_output: Any,
    status: str,
    latency_ms: float,
    db_path: Path | None = None,
) -> dict[str, Any]:
    conn = get_conn(db_path)
    trace_id = new_id("TRC")
    now = utc_now()
    conn.execute(
        """
        INSERT INTO tool_traces (id, case_id, tool_name, input_json, output_json, status, latency_ms, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            trace_id,
            case_id,
            tool_name,
            json.dumps(tool_input, default=str),
            json.dumps(tool_output, default=str)[:8000],
            status,
            round(latency_ms, 2),
            now,
        ),
    )
    conn.commit()
    conn.close()
    return {
        "id": trace_id,
        "tool_name": tool_name,
        "status": status,
        "latency_ms": round(latency_ms, 2),
    }


def _safe_sandbox_path(rel_path: str) -> Path:
    resolved = (SANDBOX_DIR / rel_path).resolve()
    if SANDBOX_DIR.resolve() not in resolved.parents and resolved != SANDBOX_DIR.resolve():
        raise ValueError("Path traversal outside sandbox_app is blocked.")
    return resolved


def tool_search_knowledge(case_id: str, query: str, db_path: Path | None = None) -> list[dict[str, Any]]:
    t0 = time.perf_counter()
    tokens = [t.strip().lower() for t in query.replace(",", " ").split() if len(t.strip()) >= 2]
    conn = get_conn(db_path)
    rows = conn.execute("SELECT * FROM knowledge_docs").fetchall()
    conn.close()

    scored: list[tuple[int, dict[str, Any]]] = []
    for r in rows:
        d = dict(r)
        haystack = f"{d['title']} {d['content']} {d['tags']} {d['category']}".lower()
        score = sum(2 if tok in d["tags"].lower() else 1 for tok in tokens if tok in haystack)
        if score > 0 or not tokens:
            d["relevance_score"] = score
            scored.append((score, d))

    # Prefer active docs on ties, but still return outdated docs so conflicts/staleness are visible
    scored.sort(key=lambda x: (x[0], 1 if x[1]["status"] == "active" else 0), reverse=True)
    results = [item[1] for item in scored[:5]]
    record_trace(case_id, "search_knowledge", {"query": query}, results, "ok", (time.perf_counter() - t0) * 1000, db_path)
    return results


def tool_check_compliance_rules(case_id: str, db_path: Path | None = None) -> dict[str, Any]:
    t0 = time.perf_counter()
    cfg_path = _safe_sandbox_path("config/compliance_rules.json")
    data = json.loads(cfg_path.read_text(encoding="utf-8"))
    record_trace(case_id, "check_compliance_rules", {}, data, "ok", (time.perf_counter() - t0) * 1000, db_path)
    return data


def tool_list_sandbox_files(case_id: str, db_path: Path | None = None) -> list[str]:
    t0 = time.perf_counter()
    files = sorted(
        str(p.relative_to(SANDBOX_DIR))
        for p in SANDBOX_DIR.rglob("*")
        if p.is_file() and "__pycache__" not in str(p) and "data/" not in str(p) and "patches/" not in str(p)
    )
    record_trace(case_id, "list_sandbox_files", {}, {"count": len(files), "files": files}, "ok", (time.perf_counter() - t0) * 1000, db_path)
    return files


def tool_read_sandbox_file(case_id: str, rel_path: str, db_path: Path | None = None) -> dict[str, Any]:
    t0 = time.perf_counter()
    path = _safe_sandbox_path(rel_path)
    if not path.exists():
        err = {"error": f"File not found: {rel_path}"}
        record_trace(case_id, "read_sandbox_file", {"rel_path": rel_path}, err, "error", (time.perf_counter() - t0) * 1000, db_path)
        return err
    content = path.read_text(encoding="utf-8")
    out = {"rel_path": rel_path, "lines": len(content.splitlines()), "content": content}
    record_trace(case_id, "read_sandbox_file", {"rel_path": rel_path}, {"rel_path": rel_path, "lines": out["lines"]}, "ok", (time.perf_counter() - t0) * 1000, db_path)
    return out


def tool_search_app_logs(case_id: str, keyword: str, db_path: Path | None = None) -> dict[str, Any]:
    t0 = time.perf_counter()
    log_path = _safe_sandbox_path("logs/application.log")
    lines = log_path.read_text(encoding="utf-8").splitlines()
    kw = keyword.lower().strip()
    matches = [ln for ln in lines if not kw or kw in ln.lower()]
    out = {"keyword": keyword, "match_count": len(matches), "matches": matches[:20]}
    record_trace(case_id, "search_app_logs", {"keyword": keyword}, out, "ok", (time.perf_counter() - t0) * 1000, db_path)
    return out


def tool_query_sandbox_db(case_id: str, sql: str, db_path: Path | None = None) -> dict[str, Any]:
    t0 = time.perf_counter()
    cleaned = sql.strip()
    if not cleaned.lower().startswith("select"):
        err = {"error": "Only read-only SELECT queries are authorized on the sandbox DB."}
        record_trace(case_id, "query_sandbox_db", {"sql": sql}, err, "error", (time.perf_counter() - t0) * 1000, db_path)
        return err

    init_sandbox_db(SANDBOX_DB_PATH)
    conn = sqlite3.connect(f"file:{SANDBOX_DB_PATH}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        rows = [dict(r) for r in conn.execute(cleaned).fetchall()[:50]]
        out = {"sql": cleaned, "row_count": len(rows), "rows": rows}
        record_trace(case_id, "query_sandbox_db", {"sql": cleaned}, out, "ok", (time.perf_counter() - t0) * 1000, db_path)
        return out
    except Exception as exc:
        err = {"error": str(exc)}
        record_trace(case_id, "query_sandbox_db", {"sql": cleaned}, err, "error", (time.perf_counter() - t0) * 1000, db_path)
        return err
    finally:
        conn.close()


def _run_pytest_in_dir(root_dir: Path, test_target: str) -> tuple[bool, str]:
    cmd = [sys.executable, "-m", "pytest", test_target, "-q", "--tb=short"]
    proc = subprocess.run(
        cmd,
        cwd=str(root_dir),
        capture_output=True,
        text=True,
        timeout=30,
    )
    output = (proc.stdout + "\n" + proc.stderr).strip()
    return proc.returncode == 0, output


def tool_run_sandbox_tests(case_id: str, test_target: str = "sandbox_app/tests", db_path: Path | None = None) -> dict[str, Any]:
    t0 = time.perf_counter()
    passed, output = _run_pytest_in_dir(BASE_DIR, test_target)
    out = {"test_target": test_target, "passed": passed, "output": output}
    record_trace(case_id, "run_sandbox_tests", {"test_target": test_target}, out, "ok" if passed else "error", (time.perf_counter() - t0) * 1000, db_path)
    return out


def tool_propose_and_verify_patch(
    case_id: str,
    rel_path: str,
    new_content: str,
    rationale: str,
    test_target: str,
    branch_name: str,
    attempt_number: int = 1,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Generate a real unified diff and run pytest in an isolated temp copy of sandbox_app.

    Never mutates the live repository or production files.
    """
    t0 = time.perf_counter()
    orig_path = _safe_sandbox_path(rel_path)
    original_content = orig_path.read_text(encoding="utf-8")

    diff_lines = list(
        difflib.unified_diff(
            original_content.splitlines(keepends=True),
            new_content.splitlines(keepends=True),
            fromfile=f"a/sandbox_app/{rel_path}",
            tofile=f"b/sandbox_app/{rel_path}",
        )
    )
    diff_text = "".join(diff_lines)

    with tempfile.TemporaryDirectory(prefix="credresolve_patch_") as tmp:
        tmp_root = Path(tmp)
        tmp_sandbox = tmp_root / "sandbox_app"
        shutil.copytree(
            SANDBOX_DIR,
            tmp_sandbox,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "patches", "data"),
        )
        target_file = tmp_sandbox / rel_path
        target_file.write_text(new_content, encoding="utf-8")
        passed, test_output = _run_pytest_in_dir(tmp_root, test_target)

    patch_id = new_id("PAT")
    now = utc_now()
    status = "proposed" if passed else "failed"

    conn = get_conn(db_path)
    conn.execute(
        """
        INSERT INTO patches (id, case_id, file_path, branch_name, attempt_number, rationale, diff_text, test_passed, test_output, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            patch_id,
            case_id,
            f"sandbox_app/{rel_path}",
            branch_name,
            attempt_number,
            rationale,
            diff_text,
            1 if passed else 0,
            test_output,
            status,
            now,
        ),
    )
    conn.commit()
    conn.close()

    out = {
        "patch_id": patch_id,
        "branch_name": branch_name,
        "attempt_number": attempt_number,
        "file_path": f"sandbox_app/{rel_path}",
        "test_passed": passed,
        "test_output": test_output,
        "diff_text": diff_text,
        "status": status,
    }
    record_trace(
        case_id,
        "propose_and_verify_patch",
        {"rel_path": rel_path, "attempt_number": attempt_number, "test_target": test_target},
        {"patch_id": patch_id, "test_passed": passed, "status": status},
        "ok" if passed else "error",
        (time.perf_counter() - t0) * 1000,
        db_path,
    )
    return out


def tool_create_prd_version(
    case_id: str,
    title: str,
    content: dict[str, Any],
    agreed_decisions: list[str],
    change_summary: str,
    status: str = "draft",
    created_by: str = "Autonomous Agent",
    db_path: Path | None = None,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    conn = get_conn(db_path)
    cur = conn.cursor()
    row = cur.execute("SELECT COALESCE(MAX(version), 0) FROM prd_versions WHERE case_id = ?", (case_id,)).fetchone()
    next_version = int(row[0]) + 1
    if next_version > 1:
        cur.execute(
            "UPDATE prd_versions SET status = 'superseded' WHERE case_id = ? AND status IN ('draft', 'conflict_pending')",
            (case_id,),
        )
    prd_id = new_id("PRD")
    now = utc_now()
    cur.execute(
        """
        INSERT INTO prd_versions (id, case_id, version, title, status, content_json, agreed_decisions_json, change_summary, created_by, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            prd_id,
            case_id,
            next_version,
            title,
            status,
            json.dumps(content),
            json.dumps(agreed_decisions),
            change_summary,
            created_by,
            now,
        ),
    )
    conn.commit()
    created = row_to_dict(cur.execute("SELECT * FROM prd_versions WHERE id = ?", (prd_id,)).fetchone())
    conn.close()
    record_trace(case_id, "create_prd_version", {"title": title, "version": next_version}, {"prd_id": prd_id, "version": next_version, "status": status}, "ok", (time.perf_counter() - t0) * 1000, db_path)
    return created or {}


def tool_log_conflict(
    case_id: str,
    topic: str,
    existing_requirement: str,
    existing_stakeholder: str,
    new_requirement: str,
    new_stakeholder: str,
    db_path: Path | None = None,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    conflict_id = new_id("CNF")
    now = utc_now()
    conn = get_conn(db_path)
    conn.execute(
        """
        INSERT INTO conflicts (id, case_id, topic, existing_requirement, existing_stakeholder, new_requirement, new_stakeholder, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'open', ?)
        """,
        (conflict_id, case_id, topic, existing_requirement, existing_stakeholder, new_requirement, new_stakeholder, now),
    )
    conn.commit()
    created = row_to_dict(conn.execute("SELECT * FROM conflicts WHERE id = ?", (conflict_id,)).fetchone())
    conn.close()
    record_trace(case_id, "log_conflict", {"topic": topic}, {"conflict_id": conflict_id}, "ok", (time.perf_counter() - t0) * 1000, db_path)
    return created or {}


def tool_create_ticket(
    case_id: str,
    title: str,
    description: str,
    ticket_type: str,
    priority: str,
    assignee: str,
    acceptance_criteria: list[str],
    status: str = "open",
    blocker: str | None = None,
    follow_up_note: str | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    ticket_id = new_id("TKT")
    now = utc_now()
    conn = get_conn(db_path)
    conn.execute(
        """
        INSERT INTO tickets (id, case_id, title, description, ticket_type, priority, status, assignee, blocker, follow_up_note, acceptance_criteria_json, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            ticket_id,
            case_id,
            title,
            description,
            ticket_type,
            priority,
            status,
            assignee,
            blocker,
            follow_up_note,
            json.dumps(acceptance_criteria),
            now,
            now,
        ),
    )
    conn.commit()
    created = row_to_dict(conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone())
    conn.close()
    record_trace(case_id, "create_ticket", {"title": title, "ticket_type": ticket_type}, {"ticket_id": ticket_id, "priority": priority}, "ok", (time.perf_counter() - t0) * 1000, db_path)
    return created or {}


def tool_request_approval(
    case_id: str,
    approval_type: str,
    title: str,
    summary: str,
    required_role: str,
    db_path: Path | None = None,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    approval_id = new_id("APR")
    now = utc_now()
    conn = get_conn(db_path)
    conn.execute(
        """
        INSERT INTO approvals (id, case_id, approval_type, title, summary, required_role, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)
        """,
        (approval_id, case_id, approval_type, title, summary, required_role, now),
    )
    conn.commit()
    created = row_to_dict(conn.execute("SELECT * FROM approvals WHERE id = ?", (approval_id,)).fetchone())
    conn.close()
    record_trace(case_id, "request_approval", {"approval_type": approval_type, "required_role": required_role}, {"approval_id": approval_id}, "ok", (time.perf_counter() - t0) * 1000, db_path)
    return created or {}
