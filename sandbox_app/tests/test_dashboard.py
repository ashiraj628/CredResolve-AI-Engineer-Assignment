from pathlib import Path
from sandbox_app.app.dashboard import get_daily_collection_summary


def test_dashboard_counts_only_settled_ist(tmp_path: Path):
    db_file = tmp_path / "test_collections.db"
    summary = get_daily_collection_summary("2026-12-12", db_path=db_file)
    # Only PAY-1001 (12500), PAY-1002 (8400), PAY-1006 (11000) are settled on 2026-12-12 IST
    assert summary["total_collected"] == 31900.0
    assert summary["transaction_count"] == 3
    assert summary["included_statuses"] == ["settled"]
    assert summary["timezone_basis"] == "IST"
