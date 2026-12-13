from __future__ import annotations

import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .agent import process_user_message
from .config import BASE_DIR, resolve_active_provider
from .db import get_conn, init_db, log_audit, new_id, row_to_dict, utc_now
from .eval_runner import run_evaluation
from .rbac import list_roles, require_permission
from .seed import seed_knowledge
from sandbox_app.app.db import init_sandbox_db


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    seed_knowledge()
    init_sandbox_db()
    yield


app = FastAPI(
    title="CredResolve Autonomous AI Product & Engineering Agent",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CreateCaseRequest(BaseModel):
    title: str
    message: str
    requester_name: str = "Operations User"


class SendMessageRequest(BaseModel):
    message: str
    sender_name: str = "Operations User"
    as_stakeholder: bool = False


class ApprovalDecisionRequest(BaseModel):
    decision: str  # approved | rejected
    note: str = ""
    actor_name: str = "Reviewer"


class ConflictResolutionRequest(BaseModel):
    resolution_note: str
    decision: str = "keep_existing"  # keep_existing | accept_new | hybrid
    actor_name: str = "Product Manager"


class TicketUpdateRequest(BaseModel):
    status: str | None = None
    blocker: str | None = None
    follow_up_note: str | None = None
    actor_name: str = "Owner"


class FeedbackRequest(BaseModel):
    target_type: str = "classification"
    original_value: str
    corrected_value: str
    note: str = ""
    actor_name: str = "Reviewer"


class KnowledgeCreateRequest(BaseModel):
    category: str
    title: str
    content: str
    tags: str = ""
    status: str = "active"


def _role_header(x_user_role: str | None) -> str:
    return (x_user_role or "admin").strip().lower()


def _guard(role: str, permission: str, case_id: str | None = None) -> None:
    try:
        require_permission(role, permission)
    except PermissionError as exc:
        log_audit(role, role, "rbac_denied", {"permission": permission, "reason": str(exc)}, case_id)
        raise HTTPException(status_code=403, detail=str(exc))


def _load_full_case(case_id: str) -> dict[str, Any]:
    conn = get_conn()
    case = row_to_dict(conn.execute("SELECT * FROM cases WHERE id = ?", (case_id,)).fetchone())
    if not case:
        conn.close()
        raise HTTPException(status_code=404, detail="Case not found")
    case["messages"] = [row_to_dict(r) for r in conn.execute("SELECT * FROM messages WHERE case_id = ? ORDER BY created_at ASC", (case_id,)).fetchall()]
    case["tool_traces"] = [row_to_dict(r) for r in conn.execute("SELECT * FROM tool_traces WHERE case_id = ? ORDER BY created_at ASC", (case_id,)).fetchall()]
    case["prd_versions"] = [row_to_dict(r) for r in conn.execute("SELECT * FROM prd_versions WHERE case_id = ? ORDER BY version DESC", (case_id,)).fetchall()]
    case["conflicts"] = [row_to_dict(r) for r in conn.execute("SELECT * FROM conflicts WHERE case_id = ? ORDER BY created_at DESC", (case_id,)).fetchall()]
    case["patches"] = [row_to_dict(r) for r in conn.execute("SELECT * FROM patches WHERE case_id = ? ORDER BY attempt_number ASC", (case_id,)).fetchall()]
    case["tickets"] = [row_to_dict(r) for r in conn.execute("SELECT * FROM tickets WHERE case_id = ? ORDER BY created_at DESC", (case_id,)).fetchall()]
    case["approvals"] = [row_to_dict(r) for r in conn.execute("SELECT * FROM approvals WHERE case_id = ? ORDER BY created_at DESC", (case_id,)).fetchall()]
    case["feedback"] = [row_to_dict(r) for r in conn.execute("SELECT * FROM feedback WHERE case_id = ? ORDER BY created_at DESC", (case_id,)).fetchall()]
    conn.close()
    return case


@app.get("/api/health")
def health():
    return {
        "ok": True,
        "provider": resolve_active_provider(),
        "roles": list_roles(),
    }


@app.get("/api/cases")
def list_cases():
    conn = get_conn()
    rows = [row_to_dict(r) for r in conn.execute("SELECT * FROM cases ORDER BY updated_at DESC").fetchall()]
    conn.close()
    return rows


@app.post("/api/cases")
def create_case(payload: CreateCaseRequest, x_user_role: str | None = Header(default=None)):
    role = _role_header(x_user_role)
    _guard(role, "case:create")

    case_id = new_id("CASE")
    now = utc_now()
    provider = resolve_active_provider()
    conn = get_conn()
    conn.execute(
        """
        INSERT INTO cases (id, title, requester_role, requester_name, active_provider, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (case_id, payload.title[:100], role, payload.requester_name, provider, now, now),
    )
    conn.commit()
    conn.close()

    log_audit(role, payload.requester_name, "case_created", {"title": payload.title}, case_id)
    process_user_message(case_id, payload.message, sender_role=role, sender_name=payload.requester_name)
    return _load_full_case(case_id)


@app.get("/api/cases/{case_id}")
def get_case(case_id: str):
    return _load_full_case(case_id)


@app.post("/api/cases/{case_id}/messages")
def send_message(case_id: str, payload: SendMessageRequest, x_user_role: str | None = Header(default=None)):
    role = _role_header(x_user_role)
    _guard(role, "case:comment", case_id)
    sender_role = "stakeholder" if payload.as_stakeholder else role
    process_user_message(case_id, payload.message, sender_role=sender_role, sender_name=payload.sender_name)
    return _load_full_case(case_id)


@app.post("/api/cases/{case_id}/reopen")
def reopen_case(case_id: str, payload: TicketUpdateRequest, x_user_role: str | None = Header(default=None)):
    role = _role_header(x_user_role)
    _guard(role, "case:comment", case_id)
    conn = get_conn()
    conn.execute("UPDATE cases SET status = 'reopened', updated_at = ? WHERE id = ?", (utc_now(), case_id))
    conn.execute("UPDATE tickets SET status = 'reopened', follow_up_note = ?, updated_at = ? WHERE case_id = ?", (payload.follow_up_note or "Reopened after unsuccessful validation.", utc_now(), case_id))
    conn.commit()
    conn.close()
    log_audit(role, payload.actor_name, "case_reopened", {"note": payload.follow_up_note or ""}, case_id)
    return _load_full_case(case_id)


@app.post("/api/approvals/{approval_id}/decide")
def decide_approval(approval_id: str, payload: ApprovalDecisionRequest, x_user_role: str | None = Header(default=None)):
    role = _role_header(x_user_role)
    conn = get_conn()
    apr = row_to_dict(conn.execute("SELECT * FROM approvals WHERE id = ?", (approval_id,)).fetchone())
    conn.close()
    if not apr:
        raise HTTPException(status_code=404, detail="Approval not found")

    perm_map = {
        "pr_review": "pr:approve",
        "prd_signoff": "prd:approve",
        "conflict_resolution": "conflict:resolve",
        "compliance_override": "admin:override",
    }
    _guard(role, perm_map.get(apr["approval_type"], "prd:approve"), apr["case_id"])

    now = utc_now()
    conn = get_conn()
    conn.execute(
        "UPDATE approvals SET status = ?, decision_note = ?, decided_by = ?, decided_at = ? WHERE id = ?",
        (payload.decision, payload.note, f"{payload.actor_name} ({role})", now, approval_id),
    )
    if payload.decision == "approved":
        if apr["approval_type"] == "pr_review":
            conn.execute("UPDATE patches SET status = 'approved_pr' WHERE case_id = ? AND test_passed = 1", (apr["case_id"],))
            conn.execute("UPDATE cases SET status = 'resolved', updated_at = ? WHERE id = ?", (now, apr["case_id"]))
            conn.execute("UPDATE tickets SET status = 'done', updated_at = ? WHERE case_id = ?", (now, apr["case_id"]))
        elif apr["approval_type"] == "prd_signoff":
            conn.execute("UPDATE prd_versions SET status = 'approved' WHERE case_id = ? AND status = 'draft'", (apr["case_id"],))
            conn.execute("UPDATE cases SET status = 'resolved', updated_at = ? WHERE id = ?", (now, apr["case_id"]))
            conn.execute("UPDATE tickets SET status = 'open', blocker = NULL, updated_at = ? WHERE case_id = ?", (now, apr["case_id"]))
    else:
        conn.execute("UPDATE cases SET status = 'reopened', updated_at = ? WHERE id = ?", (now, apr["case_id"]))
    conn.commit()
    conn.close()

    log_audit(role, payload.actor_name, f"approval_{payload.decision}", {"approval_id": approval_id, "type": apr["approval_type"], "note": payload.note}, apr["case_id"])
    return _load_full_case(apr["case_id"])


@app.post("/api/conflicts/{conflict_id}/resolve")
def resolve_conflict(conflict_id: str, payload: ConflictResolutionRequest, x_user_role: str | None = Header(default=None)):
    role = _role_header(x_user_role)
    conn = get_conn()
    cnf = row_to_dict(conn.execute("SELECT * FROM conflicts WHERE id = ?", (conflict_id,)).fetchone())
    conn.close()
    if not cnf:
        raise HTTPException(status_code=404, detail="Conflict not found")

    _guard(role, "conflict:resolve", cnf["case_id"])
    now = utc_now()
    conn = get_conn()
    conn.execute(
        "UPDATE conflicts SET status = 'resolved', resolution_note = ?, resolved_by = ?, resolved_at = ? WHERE id = ?",
        (f"[{payload.decision}] {payload.resolution_note}", f"{payload.actor_name} ({role})", now, conflict_id),
    )
    conn.execute(
        "UPDATE prd_versions SET status = 'draft' WHERE case_id = ? AND status = 'conflict_pending'",
        (cnf["case_id"],),
    )
    conn.commit()
    conn.close()
    log_audit(role, payload.actor_name, "conflict_resolved", {"conflict_id": conflict_id, "decision": payload.decision, "note": payload.resolution_note}, cnf["case_id"])
    return _load_full_case(cnf["case_id"])


@app.get("/api/tickets")
def list_tickets():
    conn = get_conn()
    rows = [row_to_dict(r) for r in conn.execute("SELECT * FROM tickets ORDER BY updated_at DESC").fetchall()]
    conn.close()
    return rows


@app.patch("/api/tickets/{ticket_id}")
def update_ticket(ticket_id: str, payload: TicketUpdateRequest, x_user_role: str | None = Header(default=None)):
    role = _role_header(x_user_role)
    _guard(role, "ticket:update")
    conn = get_conn()
    tkt = row_to_dict(conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone())
    if not tkt:
        conn.close()
        raise HTTPException(status_code=404, detail="Ticket not found")
    updates: dict[str, Any] = {"updated_at": utc_now()}
    if payload.status is not None:
        updates["status"] = payload.status
    if payload.blocker is not None:
        updates["blocker"] = payload.blocker
    if payload.follow_up_note is not None:
        updates["follow_up_note"] = payload.follow_up_note
    cols = ", ".join(f"{k} = ?" for k in updates)
    conn.execute(f"UPDATE tickets SET {cols} WHERE id = ?", [*updates.values(), ticket_id])
    conn.commit()
    updated = row_to_dict(conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone())
    conn.close()
    log_audit(role, payload.actor_name, "ticket_updated", {"ticket_id": ticket_id, "updates": updates}, tkt["case_id"])
    return updated


@app.post("/api/cases/{case_id}/feedback")
def submit_feedback(case_id: str, payload: FeedbackRequest, x_user_role: str | None = Header(default=None)):
    role = _role_header(x_user_role)
    _guard(role, "feedback:submit", case_id)
    fb_id = new_id("FB")
    now = utc_now()
    conn = get_conn()
    conn.execute(
        """
        INSERT INTO feedback (id, case_id, target_type, original_value, corrected_value, note, submitted_by, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (fb_id, case_id, payload.target_type, payload.original_value, payload.corrected_value, payload.note, f"{payload.actor_name} ({role})", now),
    )
    # Continuous learning: store correction directly in knowledge base!
    kb_id = new_id("KB")
    conn.execute(
        """
        INSERT INTO knowledge_docs (id, category, title, content, tags, source, status, version, created_at)
        VALUES (?, 'feedback_correction', ?, ?, 'feedback,correction,learning', ?, 'active', '1.0', ?)
        """,
        (
            kb_id,
            f"Human Correction ({payload.target_type}): {payload.original_value} -> {payload.corrected_value}",
            f"Correction on case {case_id}: {payload.note or 'No additional note provided.'}",
            f"human-feedback:{role}",
            now,
        ),
    )
    conn.commit()
    conn.close()
    log_audit(role, payload.actor_name, "feedback_recorded", {"feedback_id": fb_id, "kb_id": kb_id, "correction": payload.corrected_value}, case_id)
    return _load_full_case(case_id)


@app.get("/api/knowledge")
def list_knowledge():
    conn = get_conn()
    rows = [dict(r) for r in conn.execute("SELECT * FROM knowledge_docs ORDER BY created_at DESC").fetchall()]
    conn.close()
    return rows


@app.post("/api/knowledge")
def create_knowledge(payload: KnowledgeCreateRequest, x_user_role: str | None = Header(default=None)):
    role = _role_header(x_user_role)
    _guard(role, "knowledge:write")
    kb_id = new_id("KB")
    now = utc_now()
    conn = get_conn()
    conn.execute(
        """
        INSERT INTO knowledge_docs (id, category, title, content, tags, source, status, version, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, '1.0', ?)
        """,
        (kb_id, payload.category, payload.title, payload.content, payload.tags, f"manual:{role}", payload.status, now),
    )
    conn.commit()
    created = dict(conn.execute("SELECT * FROM knowledge_docs WHERE id = ?", (kb_id,)).fetchone())
    conn.close()
    log_audit(role, role, "knowledge_added", {"kb_id": kb_id, "title": payload.title})
    return created


@app.get("/api/audit")
def list_audit(case_id: str | None = None):
    conn = get_conn()
    if case_id:
        rows = [row_to_dict(r) for r in conn.execute("SELECT * FROM audit_events WHERE case_id = ? ORDER BY created_at DESC LIMIT 200", (case_id,)).fetchall()]
    else:
        rows = [row_to_dict(r) for r in conn.execute("SELECT * FROM audit_events ORDER BY created_at DESC LIMIT 200").fetchall()]
    conn.close()
    return rows


@app.get("/api/evals")
def list_eval_runs():
    conn = get_conn()
    rows = [row_to_dict(r) for r in conn.execute("SELECT * FROM eval_runs ORDER BY created_at DESC LIMIT 20").fetchall()]
    conn.close()
    return rows


@app.post("/api/evals/run")
def trigger_eval_run(x_user_role: str | None = Header(default=None)):
    role = _role_header(x_user_role)
    _guard(role, "eval:run")
    summary = run_evaluation()
    log_audit(role, role, "eval_run_completed", {"eval_id": summary["id"], "passed": summary["passed_cases"], "total": summary["total_cases"]})
    return summary


# Serve built frontend in production
DIST_DIR = BASE_DIR / "frontend" / "dist"
if DIST_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(DIST_DIR / "assets")), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        candidate = DIST_DIR / full_path
        if full_path and candidate.exists() and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(DIST_DIR / "index.html"))
