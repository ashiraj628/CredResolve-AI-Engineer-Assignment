from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "compliance_rules.json"


def load_compliance_rules() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def can_initiate_call(local_time_ist: datetime, customer_dnc: bool = False) -> dict:
    """Evaluate whether an outbound collections call is permitted.

    INTENTIONAL COMPLIANCE CONTROL (Scenario 3):
    Enforces RBI/TRAI Fair Practices Code calling window (08:00 - 19:00 IST).
    Blocking calls after 19:00 IST is expected behavior, NOT a software bug.
    """
    rules = load_compliance_rules()
    if customer_dnc:
        return {
            "allowed": False,
            "reason": "CUSTOMER_ON_DNC",
            "policy_ref": rules["dnc_policy_ref"],
        }

    hour = local_time_ist.hour
    minute = local_time_ist.minute
    start_hour = rules["calling_window"]["start_hour_ist"]
    end_hour = rules["calling_window"]["end_hour_ist"]

    if hour < start_hour or (hour > end_hour) or (hour == end_hour and minute > 0):
        return {
            "allowed": False,
            "reason": "COMPLIANCE_QUIET_HOURS_ACTIVE",
            "allowed_window_ist": f"{start_hour:02d}:00-{end_hour:02d}:00",
            "policy_ref": rules["calling_window"]["policy_ref"],
        }

    return {
        "allowed": True,
        "reason": "WITHIN_PERMITTED_WINDOW",
        "allowed_window_ist": f"{start_hour:02d}:00-{end_hour:02d}:00",
        "policy_ref": rules["calling_window"]["policy_ref"],
    }
