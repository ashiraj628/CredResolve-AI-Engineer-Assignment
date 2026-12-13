from sandbox_app.app.whatsapp import dispatch_reminder


def test_whatsapp_retries_on_429_and_succeeds():
    attempts = {"count": 0}

    def fake_send(_loan_id: str, _body: str) -> int:
        attempts["count"] += 1
        return 429 if attempts["count"] == 1 else 200

    res = dispatch_reminder(
        loan_id="LN-502",
        template="Hi {name}, EMI due on {due_date}.",
        params={"name": "Aman", "due_date": "2026-12-15"},
        send_fn=fake_send,
        max_retries=2,
    )
    assert res["ok"] is True
    assert res["attempts"] == 2


def test_whatsapp_rejects_missing_template_param_gracefully():
    res = dispatch_reminder(
        loan_id="LN-503",
        template="Hi {name}, EMI due on {due_date}.",
        params={"name": "Aman"},
        send_fn=lambda _l, _b: 200,
    )
    assert res["ok"] is False
    assert res["error"] == "MISSING_TEMPLATE_PARAM"
    assert "due_date" in res["missing_params"]


def test_whatsapp_does_not_retry_on_400_client_error():
    calls = {"count": 0}

    def fake_send(_loan_id: str, _body: str) -> int:
        calls["count"] += 1
        return 400

    res = dispatch_reminder(
        loan_id="LN-503",
        template="Hi {name}",
        params={"name": "Aman"},
        send_fn=fake_send,
        max_retries=3,
    )
    assert res["ok"] is False
    assert calls["count"] == 1
