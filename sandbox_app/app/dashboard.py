from __future__ import annotations

import sqlite3
from pathlib import Path
from .db import get_connection, init_sandbox_db


def get_daily_collection_summary(target_date: str, db_path: Path | None = None) -> dict:
    """Return daily collection totals for the dashboard.

    BUG (intentional for Scenario 1):
    1. Includes 'reversed' and 'pending' payments because it only excludes 'failed'.
    2. Filters on `created_at_utc` instead of `created_at_ist`, misattributing
       late-night IST payments across calendar days.
    """
    init_sandbox_db(db_path)
    conn: sqlite3.Connection = get_connection(db_path)
    cur = conn.cursor()

    rows = cur.execute(
        """
        SELECT id, amount, status, created_at_utc, created_at_ist
        FROM payments
        WHERE substr(created_at_utc, 1, 10) = ?
          AND status != 'failed'
        """,
        (target_date,),
    ).fetchall()
    conn.close()

    total_collected = sum(float(r["amount"]) for r in rows)
    return {
        "date": target_date,
        "total_collected": round(total_collected, 2),
        "transaction_count": len(rows),
        "included_statuses": sorted({r["status"] for r in rows}),
        "payment_ids": [r["id"] for r in rows],
        "timezone_basis": "UTC",
    }
