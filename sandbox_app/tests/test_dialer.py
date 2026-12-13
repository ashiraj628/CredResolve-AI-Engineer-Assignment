from datetime import datetime
from sandbox_app.app.dialer import can_initiate_call


def test_allows_call_during_permitted_hours():
    result = can_initiate_call(datetime(2026, 12, 12, 18, 45))
    assert result["allowed"] is True
    assert result["reason"] == "WITHIN_PERMITTED_WINDOW"


def test_blocks_call_after_7pm_ist():
    result = can_initiate_call(datetime(2026, 12, 12, 19, 1))
    assert result["allowed"] is False
    assert result["reason"] == "COMPLIANCE_QUIET_HOURS_ACTIVE"


def test_blocks_call_when_customer_on_dnc():
    result = can_initiate_call(datetime(2026, 12, 12, 11, 0), customer_dnc=True)
    assert result["allowed"] is False
    assert result["reason"] == "CUSTOMER_ON_DNC"
