from __future__ import annotations

import sqlite3
from pathlib import Path

SANDBOX_DIR = Path(__file__).resolve().parent.parent
DB_PATH = SANDBOX_DIR / "data" / "collections.db"


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    target = db_path or DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target))
    conn.row_factory = sqlite3.Row
    return conn


def init_sandbox_db(db_path: Path | None = None) -> None:
    conn = get_connection(db_path)
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS payments (
            id TEXT PRIMARY KEY,
            loan_id TEXT NOT NULL,
            agent_id TEXT NOT NULL,
            amount REAL NOT NULL,
            status TEXT NOT NULL, -- settled | pending | reversed | failed
            payment_method TEXT NOT NULL,
            created_at_ist TEXT NOT NULL,
            created_at_utc TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS call_logs (
            id TEXT PRIMARY KEY,
            loan_id TEXT NOT NULL,
            agent_id TEXT NOT NULL,
            attempted_at_ist TEXT NOT NULL,
            outcome TEXT NOT NULL,
            block_reason TEXT
        );

        CREATE TABLE IF NOT EXISTS whatsapp_logs (
            id TEXT PRIMARY KEY,
            loan_id TEXT NOT NULL,
            template_name TEXT NOT NULL,
            status TEXT NOT NULL, -- delivered | failed | rate_limited
            http_status INTEGER,
            error_code TEXT,
            attempted_at_ist TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS agents (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            team TEXT NOT NULL,
            avg_calls_per_day INTEGER NOT NULL,
            avg_wrap_up_seconds INTEGER NOT NULL,
            promise_to_pay_rate REAL NOT NULL
        );
        """
    )

    existing = cur.execute("SELECT COUNT(*) FROM payments").fetchone()[0]
    if existing == 0:
        cur.executemany(
            """
            INSERT INTO payments (id, loan_id, agent_id, amount, status, payment_method, created_at_ist, created_at_utc)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                ("PAY-1001", "LN-501", "AG-01", 12500.0, "settled", "UPI", "2026-12-12 10:15:00", "2026-12-12 04:45:00"),
                ("PAY-1002", "LN-502", "AG-02", 8400.0, "settled", "IMPS", "2026-12-12 14:20:00", "2026-12-12 08:50:00"),
                ("PAY-1003", "LN-503", "AG-01", 15000.0, "reversed", "UPI", "2026-12-12 15:05:00", "2026-12-12 09:35:00"),
                ("PAY-1004", "LN-504", "AG-03", 9200.0, "pending", "NACH", "2026-12-12 17:40:00", "2026-12-12 12:10:00"),
                ("PAY-1005", "LN-505", "AG-02", 6100.0, "failed", "UPI", "2026-12-12 18:10:00", "2026-12-12 12:40:00"),
                ("PAY-1006", "LN-506", "AG-04", 11000.0, "settled", "NEFT", "2026-12-12 23:30:00", "2026-12-12 18:00:00"),
                ("PAY-1007", "LN-507", "AG-01", 7300.0, "settled", "UPI", "2026-12-13 01:15:00", "2026-12-12 19:45:00"),
                ("PAY-1008", "LN-508", "AG-03", 18000.0, "settled", "IMPS", "2026-12-13 09:30:00", "2026-12-13 04:00:00"),
                ("PAY-1009", "LN-509", "AG-04", 5500.0, "reversed", "UPI", "2026-12-13 10:05:00", "2026-12-13 04:35:00"),
            ],
        )

        cur.executemany(
            "INSERT INTO call_logs (id, loan_id, agent_id, attempted_at_ist, outcome, block_reason) VALUES (?, ?, ?, ?, ?, ?)",
            [
                ("CL-201", "LN-501", "AG-01", "2026-12-12 18:45:00", "connected", None),
                ("CL-202", "LN-502", "AG-02", "2026-12-12 19:02:00", "blocked", "COMPLIANCE_QUIET_HOURS_ACTIVE"),
                ("CL-203", "LN-503", "AG-03", "2026-12-12 19:18:00", "blocked", "COMPLIANCE_QUIET_HOURS_ACTIVE"),
                ("CL-204", "LN-504", "AG-01", "2026-12-12 20:05:00", "blocked", "COMPLIANCE_QUIET_HOURS_ACTIVE"),
            ],
        )

        cur.executemany(
            "INSERT INTO whatsapp_logs (id, loan_id, template_name, status, http_status, error_code, attempted_at_ist) VALUES (?, ?, ?, ?, ?, ?, ?)",
            [
                ("WA-301", "LN-501", "emi_reminder_v2", "delivered", 200, None, "2026-12-12 11:00:00"),
                ("WA-302", "LN-502", "emi_reminder_v2", "rate_limited", 429, "RATE_LIMIT_EXCEEDED", "2026-12-12 11:01:00"),
                ("WA-303", "LN-503", "emi_reminder_v2", "failed", 400, "MISSING_TEMPLATE_PARAM", "2026-12-12 11:02:00"),
                ("WA-304", "LN-504", "emi_reminder_v2", "rate_limited", 429, "RATE_LIMIT_EXCEEDED", "2026-12-12 11:02:10"),
            ],
        )

        cur.executemany(
            "INSERT INTO agents (id, name, team, avg_calls_per_day, avg_wrap_up_seconds, promise_to_pay_rate) VALUES (?, ?, ?, ?, ?, ?)",
            [
                ("AG-01", "Riya Sharma", "DPD-30", 62, 145, 0.28),
                ("AG-02", "Arjun Mehta", "DPD-30", 58, 162, 0.24),
                ("AG-03", "Priya Nair", "DPD-60", 44, 198, 0.19),
                ("AG-04", "Karan Verma", "DPD-90", 39, 210, 0.15),
            ],
        )

    conn.commit()
    conn.close()
