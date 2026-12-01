"""DELETE /me: what goes, and what stays for the other people in a shared plan."""

import pytest
from conftest import sign_in
from sqlalchemy import select
from test_schedule import attach, kid, make_calendar
from test_sharing import db, make_link, me_adult, owner_with_group

from vacation_optimizer import mailer, orm


@pytest.fixture
def outbox(monkeypatch):
    sent = []
    monkeypatch.setattr(mailer, "send_email", lambda to, subject, text: sent.append((to, subject)))
    return sent


def account_id(client, email):
    return db(client).scalar(select(orm.Account.id).where(orm.Account.email == email))


def test_a_solo_account_leaves_nothing_behind(client, outbox):
    pat, group_id = owner_with_group(client)
    noah = kid(client, "Noah")
    school = make_calendar(client)
    attach(client, noah, school)
    make_link(client, group_id, "VIEW")
    me = account_id(client, "parent@example.com")

    assert client.delete("/me").status_code == 204

    session = db(client)
    assert session.get(orm.Account, me) is None
    assert session.get(orm.Person, pat) is None and session.get(orm.Person, noah) is None
    assert session.get(orm.Group, group_id) is None
    assert session.get(orm.Calendar, school) is None
    assert session.scalars(select(orm.ShareLink).where(orm.ShareLink.group_id == group_id)).all() == []
    assert outbox == [("parent@example.com", "Your BridgeDay account was deleted")]


def test_a_shared_group_moves_to_the_member_who_stays(client, outbox):
    pat, group_id = owner_with_group(client)
    invite = make_link(client, group_id, "INVITE")
    sign_in(client, "lee@example.com")
    lee = me_adult(client, "Lee Jones", 3)
    client.post(f"/links/{invite['token']}/accept", json={"person_ids": [lee]})

    sign_in(client, "parent@example.com")
    assert client.delete("/me").status_code == 204

    sign_in(client, "lee@example.com")
    group = client.get(f"/groups/{group_id}").json()
    assert [p["id"] for p in group["people"]] == [lee]  # Pat is gone, the plan isn't
    assert client.get("/me").json()["groups"] == [{"id": group_id, "name": "Smith + Lee trip", "role": "OWNER"}]
    # Pat's invite link went with Pat.
    assert client.post(f"/links/{invite['token']}/accept", json={"person_ids": [lee]}).status_code == 404


def test_a_member_leaving_doesnt_touch_the_owners_group(client, outbox):
    pat, group_id = owner_with_group(client)
    invite = make_link(client, group_id, "INVITE")
    sign_in(client, "lee@example.com")
    lee = me_adult(client, "Lee Jones", 3)
    client.post(f"/links/{invite['token']}/accept", json={"person_ids": [lee]})

    assert client.delete("/me").status_code == 204

    sign_in(client, "parent@example.com")
    group = client.get(f"/groups/{group_id}").json()
    assert [p["id"] for p in group["people"]] == [pat]
    assert client.get("/me").json()["groups"][0]["role"] == "OWNER"


def test_someone_with_their_own_login_keeps_their_person_and_calendar(client, outbox):
    me_adult(client, "Pat Smith", 10)
    partner = client.post("/people", json={"name": "Sam", "kind": "ADULT", "pto_balance": 5}).json()["id"]
    shifts = make_calendar(client, "WORK", "Sam's shifts")
    attach(client, partner, shifts)
    # Sam later signs in with their own login and is linked to the person Pat made.
    sign_in(client, "sam@example.com")
    client.get("/me")
    sam_account = account_id(client, "sam@example.com")
    session = db(client)
    session.get(orm.Person, partner).linked_account_id = sam_account
    session.commit()

    sign_in(client, "parent@example.com")
    assert client.delete("/me").status_code == 204

    session.expire_all()
    sam = session.get(orm.Person, partner)
    assert (sam.managed_by_account_id, sam.linked_account_id) == (None, sam_account)
    assert session.get(orm.Calendar, shifts).owner_account_id == sam_account  # handed over, not lost


def test_a_failed_goodbye_email_doesnt_undo_the_delete(client):
    # No outbox fixture: the mailer isn't configured in tests, so sending raises.
    client.get("/me")  # the first signed-in request makes the account
    me = account_id(client, "parent@example.com")
    assert client.delete("/me").status_code == 204
    assert db(client).get(orm.Account, me) is None
