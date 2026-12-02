"""The public /try search slows down a visitor who hammers it, without blocking others."""

from vacation_optimizer.ratelimit import WINDOW, SlidingWindow


def test_window_forgets_old_hits():
    window = SlidingWindow()
    assert all(window.allow("a", 2, now=t) for t in (0, 1))
    assert not window.allow("a", 2, now=2)  # third hit inside a minute
    assert window.allow("b", 2, now=2)  # someone else is fine
    assert window.allow("a", 2, now=WINDOW + 0.5)  # the first hit has aged out


def test_try_search_answers_429_after_the_per_visitor_limit(client, monkeypatch):
    monkeypatch.setenv("TRY_PER_MINUTE_PER_IP", "2")
    me = {"X-Forwarded-For": "203.0.113.7, 10.0.0.1"}
    for _ in range(2):
        assert client.post("/try/search", json={"pto_balance": 5}, headers=me).status_code == 200
    blocked = client.post("/try/search", json={"pto_balance": 5}, headers=me)
    assert blocked.status_code == 429
    assert "Wait a minute" in blocked.json()["detail"]
    other = {"X-Forwarded-For": "198.51.100.4"}
    assert client.post("/try/search", json={"pto_balance": 5}, headers=other).status_code == 200


def test_the_shared_ceiling_holds_even_with_new_addresses(client, monkeypatch):
    monkeypatch.setenv("TRY_PER_MINUTE_TOTAL", "3")
    codes = [
        client.post("/try/search", json={"pto_balance": 5}, headers={"X-Forwarded-For": f"192.0.2.{i}"}).status_code
        for i in range(4)
    ]
    assert codes == [200, 200, 200, 429]
