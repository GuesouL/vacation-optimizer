"""Email sign-in codes: sent, checked, spent once, and rate limited."""

from datetime import timedelta

import pytest

from vacation_optimizer import login, mailer


@pytest.fixture
def outbox(monkeypatch):
    sent = []
    monkeypatch.setattr(mailer, "send_email", lambda to, subject, text: sent.append((to, subject, text)))
    return sent


def last_code(outbox):
    return outbox[-1][1].split()[0]  # "123456 is your BridgeDay code"


def test_code_round_trip(client, outbox):
    client.headers.pop("Authorization")  # signing in needs no token
    assert client.post("/auth/email-code", json={"email": " Sam@Example.com "}).status_code == 204
    to, _subject, text = outbox[0]
    assert to == "sam@example.com"
    code = last_code(outbox)
    assert len(code) == 6 and code.isdigit() and code in text

    ok = client.post("/auth/verify-code", json={"email": "sam@example.com", "code": f"{code[:3]} {code[3:]}"})
    assert ok.status_code == 200, ok.text
    assert ok.json() == {"email": "sam@example.com"}
    # Spent: the same code can't sign in twice.
    again = client.post("/auth/verify-code", json={"email": "sam@example.com", "code": code})
    assert again.status_code == 400


def test_wrong_code_counts_and_locks_after_five_tries(client, outbox):
    client.post("/auth/email-code", json={"email": "sam@example.com"})
    code = last_code(outbox)
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(login.MAX_TRIES):
        response = client.post("/auth/verify-code", json={"email": "sam@example.com", "code": wrong})
        assert response.status_code == 400
        assert "isn't right" in response.json()["detail"]
    # Even the right code is refused now: guessing is capped per code.
    locked = client.post("/auth/verify-code", json={"email": "sam@example.com", "code": code})
    assert locked.status_code == 400
    assert "expired" in locked.json()["detail"]


def test_expired_code_is_refused(client, outbox, monkeypatch):
    client.post("/auth/email-code", json={"email": "sam@example.com"})
    code = last_code(outbox)
    later = login.now() + login.CODE_LIFETIME + timedelta(seconds=1)
    monkeypatch.setattr(login, "now", lambda: later)
    assert client.post("/auth/verify-code", json={"email": "sam@example.com", "code": code}).status_code == 400


def test_only_the_newest_code_works(client, outbox, monkeypatch):
    client.post("/auth/email-code", json={"email": "sam@example.com"})
    first = last_code(outbox)
    later = login.now() + login.RESEND_WAIT + timedelta(seconds=1)
    monkeypatch.setattr(login, "now", lambda: later)
    client.post("/auth/email-code", json={"email": "sam@example.com"})
    second = last_code(outbox)
    if first != second:
        assert client.post("/auth/verify-code", json={"email": "sam@example.com", "code": first}).status_code == 400
    assert client.post("/auth/verify-code", json={"email": "sam@example.com", "code": second}).status_code == 200


def test_one_code_a_minute_per_address(client, outbox):
    assert client.post("/auth/email-code", json={"email": "sam@example.com"}).status_code == 204
    response = client.post("/auth/email-code", json={"email": "sam@example.com"})
    assert response.status_code == 429
    assert len(outbox) == 1
    # A different address isn't held up.
    assert client.post("/auth/email-code", json={"email": "alex@example.com"}).status_code == 204


def test_global_hourly_ceiling(client, outbox, monkeypatch):
    monkeypatch.setenv("LOGIN_CODES_PER_HOUR", "2")
    for name in ("a", "b"):
        assert client.post("/auth/email-code", json={"email": f"{name}@example.com"}).status_code == 204
    assert client.post("/auth/email-code", json={"email": "c@example.com"}).status_code == 429


def test_bad_email_is_rejected(client, outbox):
    response = client.post("/auth/email-code", json={"email": "not-an-email"})
    assert response.status_code == 422
    assert outbox == []


def test_failed_send_does_not_store_a_code(client, monkeypatch):
    def broken(*args):
        raise RuntimeError("Resend answered 500")

    monkeypatch.setattr(mailer, "send_email", broken)
    assert client.post("/auth/email-code", json={"email": "sam@example.com"}).status_code == 502
    # No row was kept, so there's no one-minute wait before trying again.
    monkeypatch.setattr(mailer, "send_email", lambda *a: None)
    assert client.post("/auth/email-code", json={"email": "sam@example.com"}).status_code == 204


def test_unconfigured_email_says_so(client, monkeypatch):
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    response = client.post("/auth/email-code", json={"email": "sam@example.com"})
    assert response.status_code == 503
