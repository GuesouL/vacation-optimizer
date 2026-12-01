"""Trying BridgeDay without an account: real results, nothing saved."""

import pytest
from conftest import YEAR_START
from sqlalchemy import func, select

from vacation_optimizer import orm, trips
from vacation_optimizer.api import app
from vacation_optimizer.db import get_session


@pytest.fixture(autouse=True)
def pinned_today(client):
    app.dependency_overrides[trips.today] = lambda: YEAR_START  # Sep 10, 2026
    client.headers.pop("Authorization")  # a visitor: no sign-in


def test_ranks_breaks_without_signing_in(client):
    response = client.post("/try/search", json={"pto_balance": 10})
    assert response.status_code == 200, response.text
    result = response.json()
    assert 0 < len(result["windows"]) <= 10
    assert all("2026-09-10" <= w["start"] <= "2027-09-09" for w in result["windows"])
    assert all(set(w["pto_cost"]) == {"You"} for w in result["windows"])
    # Columbus Day weekend needs no PTO.
    assert any(w["start"] == "2026-10-10" and w["end"] == "2026-10-12" for w in result["free_long_weekends"])


def test_saves_nothing(client):
    session = app.dependency_overrides[get_session]()
    before = [session.scalar(select(func.count()).select_from(t)) for t in (orm.Account, orm.Person)]
    client.post("/try/search", json={"pto_balance": 10})
    after = [session.scalar(select(func.count()).select_from(t)) for t in (orm.Account, orm.Person)]
    assert before == after


def test_skipped_holiday_is_not_a_free_day(client):
    with_columbus = client.post("/try/search", json={"pto_balance": 10}).json()
    without = client.post("/try/search", json={"pto_balance": 10, "skipped_holidays": ["Columbus Day"]}).json()
    columbus = ("2026-10-10", "2026-10-12")
    assert columbus in {(w["start"], w["end"]) for w in with_columbus["free_long_weekends"]}
    assert columbus not in {(w["start"], w["end"]) for w in without["free_long_weekends"]}


def test_company_days_count_unless_skipped(client):
    # Day after Thanksgiving (Fri Nov 27) as a company day makes Thu-Sun free.
    picked = client.post("/try/search", json={"pto_balance": 10}).json()
    skipped = client.post("/try/search", json={"pto_balance": 10, "skipped_company_days": ["Day after Thanksgiving"]}).json()
    thanksgiving = ("2026-11-26", "2026-11-29")
    assert thanksgiving in {(w["start"], w["end"]) for w in picked["free_long_weekends"]}
    assert thanksgiving not in {(w["start"], w["end"]) for w in skipped["free_long_weekends"]}


@pytest.mark.parametrize(
    "body",
    [
        {"pto_balance": -1},
        {"pto_balance": 10, "work_week": [7]},
        {"pto_balance": 10, "work_week": []},
        {"pto_balance": 10, "skipped_holidays": ["Not a holiday"]},
    ],
)
def test_rejects_bad_input(client, body):
    assert client.post("/try/search", json=body).status_code == 422
