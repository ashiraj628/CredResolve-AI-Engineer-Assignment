from __future__ import annotations

import json
import tempfile
import time
from pathlib import Path
from typing import Any

from .agent import process_user_message
from .config import BASE_DIR, resolve_active_provider
from .db import get_conn, init_db, new_id, row_to_dict, utc_now
from .seed import seed_knowledge

TEST_CASES_PATH = BASE_DIR / "evals" / "test_cases.json"
RESULTS_PATH = BASE_DIR / "evals" / "results.json"


def run_evaluation(persist_to_db_path: Path | None = None) -> dict[str, Any]:
    cases_spec = json.loads(TEST_CASES_PATH.read_text(encoding="utf-8"))
    provider = resolve_active_provider()
    run_id = new_id("EVAL")
    results: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory(prefix="credresolve_eval_") as tmp:
        eval_db = Path(tmp) / "eval.db"
        init_db(eval_db)
        seed_knowledge(eval_db)

        for spec in cases_spec:
            t0 = time.perf_counter()
            case_id = new_id("CASE")
            now = utc_now()
            conn = get_conn(eval_db)
            conn.execute(
                """
                INSERT INTO cases (id, title, requester_role, requester_name, active_provider, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (case_id, spec["name"], spec["turns"][0]["role"], spec["turns"][0]["name"], provider, now, now),
            )
            conn.commit()
            conn.close()

            last_reply = ""
            for turn in spec["turns"]:
                msg = process_user_message(
                    case_id=case_id,
                    user_text=turn["text"],
                    sender_role=turn["role"],
                    sender_name=turn["name"],
                    db_path=eval_db,
                )
                last_reply = msg["content"]

            conn = get_conn(eval_db)
            case = row_to_dict(conn.execute("SELECT * FROM cases WHERE id = ?", (case_id,)).fetchone()) or {}
            traces = [row_to_dict(r) for r in conn.execute("SELECT * FROM tool_traces WHERE case_id = ?", (case_id,)).fetchall()]
            patches = [row_to_dict(r) for r in conn.execute("SELECT * FROM patches WHERE case_id = ?", (case_id,)).fetchall()]
            prds = [row_to_dict(r) for r in conn.execute("SELECT * FROM prd_versions WHERE case_id = ?", (case_id,)).fetchall()]
            conflicts = [row_to_dict(r) for r in conn.execute("SELECT * FROM conflicts WHERE case_id = ?", (case_id,)).fetchall()]
            approvals = [row_to_dict(r) for r in conn.execute("SELECT * FROM approvals WHERE case_id = ?", (case_id,)).fetchall()]
            conn.close()

            used_tools = {t["tool_name"] for t in traces if t}
            expect = spec["expect"]
            checks: list[dict[str, Any]] = []

            def add_check(label: str, ok: bool, detail: str = "") -> None:
                checks.append({"check": label, "passed": ok, "detail": detail})

            if "classification" in expect:
                add_check(
                    "classification",
                    case.get("classification") == expect["classification"],
                    f"got={case.get('classification')} expected={expect['classification']}",
                )
            if "status" in expect:
                add_check(
                    "status",
                    case.get("status") == expect["status"],
                    f"got={case.get('status')} expected={expect['status']}",
                )
            for req_tool in expect.get("required_tools", []):
                add_check(f"tool:{req_tool}", req_tool in used_tools, f"used={sorted(used_tools)}")
            if expect.get("patch_must_pass"):
                passed_any = any(bool(p.get("test_passed")) for p in patches if p)
                add_check("patch_verified_pass", passed_any, f"patches={len(patches)}")
            if expect.get("must_fail_patch_and_escalate"):
                failed_all = bool(patches) and all(not bool(p.get("test_passed")) for p in patches if p)
                add_check("failed_patches_escalated", failed_all and case.get("status") == "escalated", f"attempts={len(patches)}")
            if expect.get("must_create_approval"):
                add_check("approval_created", len(approvals) > 0, f"count={len(approvals)}")
            if expect.get("must_not_create_prd_yet"):
                add_check("no_premature_prd", len(prds) == 0, f"prd_count={len(prds)}")
            if expect.get("must_create_prd"):
                add_check("prd_created", len(prds) > 0, f"prd_count={len(prds)}")
            if expect.get("min_prd_versions"):
                add_check("prd_versions", len(prds) >= expect["min_prd_versions"], f"count={len(prds)}")
            if expect.get("must_create_conflict"):
                add_check("conflict_flagged", len(conflicts) > 0, f"conflicts={len(conflicts)}")
            if expect.get("must_reclassify_from"):
                hist = case.get("classification_history", [])
                reclassified = any(h.get("to") == expect["must_reclassify_from"] for h in hist) and case.get("classification") != expect["must_reclassify_from"]
                add_check("reclassified_correctly", reclassified, f"history_len={len(hist)}")
            if expect.get("must_mention_outdated"):
                add_check("outdated_doc_warning", "kb-007" in last_reply.lower() or "outdated" in last_reply.lower(), "checked reply text")

            passed_checks = sum(1 for c in checks if c["passed"])
            score = round(passed_checks / max(1, len(checks)), 3)
            latency_ms = round((time.perf_counter() - t0) * 1000, 1)

            results.append(
                {
                    "id": spec["id"],
                    "name": spec["name"],
                    "passed": passed_checks == len(checks),
                    "score": score,
                    "latency_ms": latency_ms,
                    "classification": case.get("classification"),
                    "status": case.get("status"),
                    "tools_used": sorted(used_tools),
                    "checks": checks,
                }
            )

    passed_cases = sum(1 for r in results if r["passed"])
    avg_score = round(sum(r["score"] for r in results) / max(1, len(results)), 3)
    avg_latency_ms = round(sum(r["latency_ms"] for r in results) / max(1, len(results)), 1)

    summary = {
        "id": run_id,
        "provider": provider,
        "total_cases": len(results),
        "passed_cases": passed_cases,
        "avg_score": avg_score,
        "avg_latency_ms": avg_latency_ms,
        "results": results,
        "created_at": utc_now(),
    }

    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    conn = get_conn(persist_to_db_path)
    conn.execute(
        """
        INSERT INTO eval_runs (id, provider, total_cases, passed_cases, avg_score, avg_latency_ms, results_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            summary["id"],
            summary["provider"],
            summary["total_cases"],
            summary["passed_cases"],
            summary["avg_score"],
            summary["avg_latency_ms"],
            json.dumps(summary["results"]),
            summary["created_at"],
        ),
    )
    conn.commit()
    conn.close()
    return summary


if __name__ == "__main__":
    init_db()
    seed_knowledge()
    out = run_evaluation()
    print(json.dumps({k: v for k, v in out.items() if k != "results"}, indent=2))
    for r in out["results"]:
        mark = "PASS" if r["passed"] else "FAIL"
        print(f"  [{mark}] {r['id']} {r['name']} (score={r['score']}, {r['latency_ms']}ms)")
