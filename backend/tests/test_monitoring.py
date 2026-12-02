"""Sentry stays off without a DSN, and never ships request details when on."""

from vacation_optimizer import monitoring


def test_off_without_a_dsn(monkeypatch):
    monkeypatch.delenv("SENTRY_DSN", raising=False)
    assert monitoring.start() is False


def test_scrub_strips_personal_details():
    event = {
        "request": {"url": "https://api/x", "headers": {"Authorization": "Bearer t"}, "data": {"name": "Noah"},
                    "cookies": {"a": "b"}, "query_string": "email=a@b.c"},
        "user": {"email": "a@b.c"},
        "exception": {"values": [{"type": "ValueError"}]},
    }
    cleaned = monitoring.scrub(event, {})
    assert cleaned["request"] == {"url": "https://api/x"}
    assert "user" not in cleaned
    assert cleaned["exception"]["values"][0]["type"] == "ValueError"
