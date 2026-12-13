from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import PLATFORM_DB_PATH


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8].upper()}"


def get_conn(db_path: Path | None = None) -> sqlite3.Connection:
    target = db_path or PLATFORM_DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db(db_path: Path | None = None) -> None:
    conn = get_conn(db_path)
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS cases (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'gathering',
            -- gathering | investigating | awaiting_approval | pr_ready | escalated | resolved | reopened | closed
            classification TEXT NOT NULL DEFAULT 'undetermined',
            -- undetermined | bug | new_feature | enhancement | config_operational | duplicate
            classification_confidence REAL NOT NULL DEFAULT 0.0,
            classification_rationale TEXT NOT NULL DEFAULT '',
            classification_history_json TEXT NOT NULL DEFAULT '[]',
            context_json TEXT NOT NULL DEFAULT '{}',
            missing_info_json TEXT NOT NULL DEFAULT '[]',
            sufficiency_score REAL NOT NULL DEFAULT 0.0,
            requester_role TEXT NOT NULL DEFAULT 'ops_user',
            requester_name TEXT NOT NULL DEFAULT 'Operations Team',
            active_provider TEXT NOT NULL DEFAULT 'local',
            total_latency_ms REAL NOT NULL DEFAULT 0.0,
            total_tokens INTEGER NOT NULL DEFAULT 0,
            estimated_cost_usd REAL NOT NULL DEFAULT 0.0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS messages (
            id TEXT PRIMARY KEY,
            case_id TEXT NOT NULL,
            sender_role TEXT NOT NULL, -- user | agent | stakeholder | system
            sender_name TEXT NOT NULL,
            content TEXT NOT NULL,
            metadata_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            FOREIGN KEY (case_id) REFERENCES cases(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS tool_traces (
            id TEXT PRIMARY KEY,
            case_id TEXT NOT NULL,
            tool_name TEXT NOT NULL,
            input_json TEXT NOT NULL,
            output_json TEXT NOT NULL,
            status TEXT NOT NULL, -- ok | error | blocked_rbac
            latency_ms REAL NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (case_id) REFERENCES cases(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS prd_versions (
            id TEXT PRIMARY KEY,
            case_id TEXT NOT NULL,
            version INTEGER NOT NULL,
            title TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'draft', -- draft | conflict_pending | approved | superseded
            content_json TEXT NOT NULL,
            agreed_decisions_json TEXT NOT NULL DEFAULT '[]',
            change_summary TEXT NOT NULL DEFAULT '',
            created_by TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (case_id) REFERENCES cases(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS conflicts (
            id TEXT PRIMARY KEY,
            case_id TEXT NOT NULL,
            topic TEXT NOT NULL,
            existing_requirement TEXT NOT NULL,
            existing_stakeholder TEXT NOT NULL,
            new_requirement TEXT NOT NULL,
            new_stakeholder TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'open', -- open | resolved
            resolution_note TEXT,
            resolved_by TEXT,
            created_at TEXT NOT NULL,
            resolved_at TEXT,
            FOREIGN KEY (case_id) REFERENCES cases(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS patches (
            id TEXT PRIMARY KEY,
            case_id TEXT NOT NULL,
            file_path TEXT NOT NULL,
            branch_name TEXT NOT NULL,
            attempt_number INTEGER NOT NULL,
            rationale TEXT NOT NULL,
            diff_text TEXT NOT NULL,
            test_passed INTEGER NOT NULL, -- 0 | 1
            test_output TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'proposed', -- proposed | approved_pr | rejected | failed
            created_at TEXT NOT NULL,
            FOREIGN KEY (case_id) REFERENCES cases(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS tickets (
            id TEXT PRIMARY KEY,
            case_id TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            ticket_type TEXT NOT NULL, -- bug_fix | feature | compliance | escalation
            priority TEXT NOT NULL DEFAULT 'medium', -- low | medium | high | critical
            status TEXT NOT NULL DEFAULT 'open', -- open | in_progress | blocked | awaiting_validation | done | reopened
            assignee TEXT NOT NULL,
            blocker TEXT,
            follow_up_note TEXT,
            acceptance_criteria_json TEXT NOT NULL DEFAULT '[]',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (case_id) REFERENCES cases(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS approvals (
            id TEXT PRIMARY KEY,
            case_id TEXT NOT NULL,
            approval_type TEXT NOT NULL, -- pr_review | prd_signoff | compliance_override | conflict_resolution
            title TEXT NOT NULL,
            summary TEXT NOT NULL,
            required_role TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending', -- pending | approved | rejected
            decision_note TEXT,
            decided_by TEXT,
            created_at TEXT NOT NULL,
            decided_at TEXT,
            FOREIGN KEY (case_id) REFERENCES cases(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS knowledge_docs (
            id TEXT PRIMARY KEY,
            category TEXT NOT NULL, -- resolved_bug | product_doc | historical_prd | business_rule | feedback_correction
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            tags TEXT NOT NULL DEFAULT '',
            source TEXT NOT NULL DEFAULT 'internal',
            status TEXT NOT NULL DEFAULT 'active', -- active | outdated | superseded
            version TEXT NOT NULL DEFAULT '1.0',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS feedback (
            id TEXT PRIMARY KEY,
            case_id TEXT NOT NULL,
            target_type TEXT NOT NULL, -- classification | answer | patch | prd
            original_value TEXT NOT NULL,
            corrected_value TEXT NOT NULL,
            note TEXT NOT NULL,
            submitted_by TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (case_id) REFERENCES cases(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS audit_events (
            id TEXT PRIMARY KEY,
            case_id TEXT,
            actor_role TEXT NOT NULL,
            actor_name TEXT NOT NULL,
            action TEXT NOT NULL,
            details_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS eval_runs (
            id TEXT PRIMARY KEY,
            provider TEXT NOT NULL,
            total_cases INTEGER NOT NULL,
            passed_cases INTEGER NOT NULL,
            avg_score REAL NOT NULL,
            avg_latency_ms REAL NOT NULL,
            results_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )

    conn.commit()
    conn.close()


def log_audit(
    actor_role: str,
    actor_name: str,
    action: str,
    details: dict[str, Any],
    case_id: str | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    conn = get_conn(db_path)
    event_id = new_id("AUD")
    now = utc_now()
    conn.execute(
        """
        INSERT INTO audit_events (id, case_id, actor_role, actor_name, action, details_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (event_id, case_id, actor_role, actor_name, action, json.dumps(details), now),
    )
    conn.commit()
    conn.close()
    return {
        "id": event_id,
        "case_id": case_id,
        "actor_role": actor_role,
        "actor_name": actor_name,
        "action": action,
        "details": details,
        "created_at": now,
    }


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    d = dict(row)
    for key in list(d.keys()):
        if key.endswith("_json") and isinstance(d[key], str):
            clean_key = key[:-5]
            try:
                d[clean_key] = json.loads(d[key])
            except json.JSONDecodeError:
                d[clean_key] = d[key]
            del d[key]
    return d
