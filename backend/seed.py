from __future__ import annotations

from pathlib import Path
from .db import get_conn, utc_now


SEED_DOCS = [
    {
        "id": "KB-001",
        "category": "business_rule",
        "title": "RBI/TRAI Recovery Agent Calling Hours Policy (Active)",
        "content": (
            "All outbound recovery calls must strictly occur between 08:00 and 19:00 IST (Asia/Kolkata). "
            "Calls after 19:00 IST are intentionally blocked by the dialer with code COMPLIANCE_QUIET_HOURS_ACTIVE. "
            "This is NOT a bug. Any override requires written Legal & Compliance approval and a documented regulatory exemption."
        ),
        "tags": "dialer,calling,7pm,19:00,compliance,rbi,trai,quiet hours,block",
        "source": "legal-compliance-wiki",
        "status": "active",
        "version": "2.4",
    },
    {
        "id": "KB-002",
        "category": "business_rule",
        "title": "Collection Dashboard Accounting Definition",
        "content": (
            "Official Finance rule: Daily collection totals MUST include ONLY payments with status = 'settled'. "
            "Payments in 'pending', 'reversed', or 'failed' status must be excluded. "
            "Reporting timezone is strictly IST (Asia/Kolkata), not UTC."
        ),
        "tags": "dashboard,collection,numbers,reconciliation,settled,reversed,pending,ist,utc",
        "source": "finance-handbook",
        "status": "active",
        "version": "3.1",
    },
    {
        "id": "KB-003",
        "category": "resolved_bug",
        "title": "BUG-412: Dashboard mismatch due to UTC boundary on NEFT settlements",
        "content": (
            "Previously, NEFT payments settled between 00:00 and 05:30 IST were attributed to the previous day "
            "because the dashboard queried created_at_utc instead of created_at_ist. Fixed by switching aggregation "
            "queries to IST calendar date."
        ),
        "tags": "dashboard,mismatch,utc,ist,timezone,numbers,bug",
        "source": "jira-archive",
        "status": "active",
        "version": "1.0",
    },
    {
        "id": "KB-004",
        "category": "resolved_bug",
        "title": "BUG-519: WhatsApp template failures & 429 drops",
        "content": (
            "WhatsApp reminder dispatch previously dropped HTTP 429 rate-limited messages without retry and threw "
            "unhandled KeyError when template parameters like due_date were missing. Mitigation requires exponential "
            "backoff retries ONLY for 429/5xx responses and schema validation before calling the provider."
        ),
        "tags": "whatsapp,429,rate limit,template,missing param,messages,delivery",
        "source": "jira-archive",
        "status": "active",
        "version": "1.0",
    },
    {
        "id": "KB-005",
        "category": "historical_prd",
        "title": "PRD-108: Agent Dialer Co-Pilot Phase 1 (2025)",
        "content": (
            "Phase 1 introduced automated call recording and manual disposition tagging. Average wrap-up time remained "
            "145-210 seconds per call (highest in DPD-60/90). Key dependencies: Telephony WebSocket stream, CRM disposition API, "
            "and DPD segment permissions. PII masking is mandatory before sending transcripts to any LLM."
        ),
        "tags": "agent,productivity,ai,copilot,wrap-up,dialer,disposition,prd,pii",
        "source": "confluence-prd",
        "status": "active",
        "version": "1.2",
    },
    {
        "id": "KB-006",
        "category": "product_doc",
        "title": "Reports Export Module (Existing Capability)",
        "content": (
            "An async CSV export endpoint already exists for Operations Leads (/api/reports/collections.csv) "
            "but is gated behind the 'reports:export' role permission and is missing scheduled PDF export."
        ),
        "tags": "download,reports,export,csv,pdf,enhancement,existing",
        "source": "product-docs",
        "status": "active",
        "version": "1.0",
    },
    {
        "id": "KB-007",
        "category": "business_rule",
        "title": "LEGACY Calling Window Doc (2022 - Outdated)",
        "content": (
            "Old pilot policy allowed calls until 21:00 IST for soft-bucket reminders. "
            "SUPERSEDED by KB-001 (RBI/TRAI 2024 Fair Practices Code mandating 08:00-19:00 IST)."
        ),
        "tags": "dialer,calling,9pm,21:00,legacy,outdated,superseded",
        "source": "legacy-wiki",
        "status": "outdated",
        "version": "0.9",
    },
    {
        "id": "KB-008",
        "category": "feedback_correction",
        "title": "Human Correction: Always verify config/policy before treating access blocks as bugs",
        "content": (
            "Past evaluation error: Agent initially classified a 7 PM dialer block as a software bug before checking "
            "compliance_rules.json. Rule learned: for any 'system is blocking X' report, run check_compliance_rules and "
            "search_knowledge first."
        ),
        "tags": "feedback,classification,block,compliance,bug,policy,correction",
        "source": "human-review",
        "status": "active",
        "version": "1.0",
    },
]


def seed_knowledge(db_path: Path | None = None) -> int:
    conn = get_conn(db_path)
    cur = conn.cursor()
    inserted = 0
    now = utc_now()
    for doc in SEED_DOCS:
        exists = cur.execute("SELECT 1 FROM knowledge_docs WHERE id = ?", (doc["id"],)).fetchone()
        if not exists:
            cur.execute(
                """
                INSERT INTO knowledge_docs (id, category, title, content, tags, source, status, version, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    doc["id"],
                    doc["category"],
                    doc["title"],
                    doc["content"],
                    doc["tags"],
                    doc["source"],
                    doc["status"],
                    doc["version"],
                    now,
                ),
            )
            inserted += 1
    conn.commit()
    conn.close()
    return inserted
