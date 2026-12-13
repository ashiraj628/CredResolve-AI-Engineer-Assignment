from __future__ import annotations

from typing import Callable


def render_template(template: str, params: dict[str, str]) -> str:
    """Render a WhatsApp template string.

    BUG (intentional for Scenario 5):
    Does not handle missing parameters or whitespace-only values safely.
    """
    return template.format(**params)


def dispatch_reminder(
    loan_id: str,
    template: str,
    params: dict[str, str],
    send_fn: Callable[[str, str], int],
    max_retries: int = 2,
) -> dict:
    """Dispatch a WhatsApp reminder with retry semantics.

    BUG (intentional for Scenario 5):
    - Drops 429 rate-limited messages without honoring backoff/retry cleanly.
    - Fails with unhandled KeyError on missing template params.
    """
    body = render_template(template, params)
    status_code = send_fn(loan_id, body)
    if status_code == 200:
        return {"ok": True, "status_code": 200, "attempts": 1, "body": body}
    return {"ok": False, "status_code": status_code, "attempts": 1, "error": "DELIVERY_FAILED"}
