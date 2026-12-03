"""FastAPI app: the HTTP layer over the database and the optimizer engine."""

import logging
import os
import time
from datetime import date
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import account, districts, login, monitoring, orm, pdf_calendar, pdf_preview, reminders, schedule, sharing, trial, trips
from .access import (
    can_see_group,
    manages,
    my_group,
    my_person,
    my_groups,
    my_people_filter,
    not_found,
    owned_calendar,
    role_in,
    usable_calendar,
)
from .auth import CurrentAccount
from .db import DB
from .holidays import COMPANY_DAY_NAMES, FEDERAL_HOLIDAY_NAMES, company_calendar, federal_calendar
from .loader import pto_left
from .schemas import (
    AddMembersIn,
    CalendarIn,
    CalendarOut,
    EventIn,
    EventOut,
    GroupIn,
    GroupOut,
    GroupSummary,
    MemberOut,
    MeOut,
    PersonIn,
    PersonOut,
    PersonUpdate,
    PTOBlockIn,
    PTOBlockOut,
    SearchOut,
    SubscribeIn,
)
from .search import SearchParams, load_group, search_group
from .trips import Today

# Before the app exists, so Sentry's FastAPI integration can hook in.
_sentry_on = monitoring.start()

app = FastAPI(title="BridgeDay")

# Our own log lines (vacation_optimizer.*) go to the server output at INFO and up, so they
# show in Render's Logs tab. Without this, Python drops INFO lines that aren't uvicorn's.
log = logging.getLogger("vacation_optimizer")
if not log.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
    log.addHandler(_handler)
    log.setLevel(logging.INFO)
# One line at startup says whether PDF scans can be read, and if not, which setting is missing.
log.info("PDF AI reader: %s", pdf_calendar.ai_status()[1])
log.info("Error reports to Sentry: %s", "on" if _sentry_on else "off (set SENTRY_DSN to turn on)")

# A stopwatch on every request. The time goes back in a Server-Timing header, which
# the browser's Network tab shows as "Server Timing": so for a slow request you can
# tell time spent *here* (our code + the database) from time spent on the road
# (phone to Render and back). Like a scan tool's freeze frame: it records the
# conditions when the fault happened, not just that it happened.
# Slow requests also get a log line on Render, with the route but never the data.
SLOW_REQUEST = float(os.environ.get("SLOW_REQUEST_SECONDS", "1.0"))


class TimeRequests:
    """Plain ASGI middleware (not @app.middleware): it sees the same request dict the
    router fills in, so the log can name the route ("/groups/{group_id}"), never ids."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        started = time.perf_counter()

        async def send_timed(message):
            if message["type"] == "http.response.start":
                took = (time.perf_counter() - started) * 1000
                message["headers"] = [
                    *message.get("headers", []),
                    (b"server-timing", f"app;dur={took:.0f}".encode()),
                    (b"timing-allow-origin", b"*"),  # let the bridgeday.app page read it
                ]
            await send(message)

        await self.app(scope, receive, send_timed)
        took = time.perf_counter() - started
        if took >= SLOW_REQUEST:
            route = getattr(scope.get("route"), "path", "?")
            log.warning("slow request: %s %s took %.2fs", scope["method"], route, took)


app.add_middleware(TimeRequests)


# Browsers block a page on one address (localhost:3000) from calling an API on
# another (localhost:8000) unless the API says that page is allowed. That's CORS.
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("ALLOWED_ORIGINS", "http://localhost:3000").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


class Holiday(BaseModel):
    date: date
    name: str


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/holidays/{year}")
def holidays(year: int) -> list[Holiday]:
    """Observed federal holidays that fall in `year` (including next year's
    New Year's when it's observed on Dec 31)."""
    calendar = federal_calendar(date(year, 1, 1), date(year, 12, 31))
    return [Holiday(date=e.start, name=e.title) for e in calendar.events]


@app.get("/company-days/{year}")
def company_days(year: int) -> list[Holiday]:
    """Common company days in `year` (day after Thanksgiving, Christmas Eve,
    New Year's Eve), moved off weekends the way employers usually do."""
    calendar = company_calendar(date(year, 1, 1), date(year, 12, 31))
    return [Holiday(date=e.start, name=e.title) for e in calendar.events]


# --- Me -------------------------------------------------------------------


@app.get("/me")
def me(account: CurrentAccount, session: DB) -> MeOut:
    """Who's signed in, the people they manage, and the groups they can open."""
    people = session.scalars(
        select(orm.Person).where(my_people_filter(account)).order_by(orm.Person.id)
    ).all()
    groups = my_groups(session, account)
    return MeOut(
        email=account.email,
        name=account.name,
        reminders_on=account.reminders_on,
        self_person_id=next((p.id for p in people if p.linked_account_id == account.id), None),
        people=people,
        groups=[GroupSummary(id=g.id, name=g.name, role=role_in(account, g)) for g in groups],
    )


# --- People ---------------------------------------------------------------


@app.post("/people", status_code=201)
def create_person(body: PersonIn, account: CurrentAccount, session: DB) -> PersonOut:
    person = orm.Person(**body.columns(), managed_by_account_id=account.id)
    if body.is_self:
        already = session.scalars(
            select(orm.Person.id).where(orm.Person.linked_account_id == account.id)
        ).first()
        if already is not None:
            raise HTTPException(409, "You already have a profile for yourself")
        person.linked_account_id = account.id
    session.add(person)
    session.commit()
    return person


@app.put("/people/{person_id}")
def update_person(person_id: int, body: PersonUpdate, account: CurrentAccount, session: DB) -> PersonOut:
    """Edit a person you manage: name, PTO, renewal, work week. Replaces the old values."""
    person = my_person(session, account, person_id)
    if person.kind is orm.PersonKind.ADULT and body.pto_balance is None:
        raise HTTPException(422, "adults need a pto_balance")
    if person.kind is orm.PersonKind.CHILD and body.pto_balance is not None:
        raise HTTPException(422, "children don't have a pto_balance")
    for column, value in body.columns().items():
        setattr(person, column, value)
    session.commit()
    return person


@app.post("/people/{person_id}/calendars", status_code=204)
def subscribe(person_id: int, body: SubscribeIn, account: CurrentAccount, session: DB) -> None:
    """Turn a calendar on for a person (or update their excluded holidays)."""
    my_person(session, account, person_id)
    calendar = usable_calendar(session, account, body.calendar_id)
    names = {orm.CalendarKind.FEDERAL: FEDERAL_HOLIDAY_NAMES, orm.CalendarKind.COMPANY: COMPANY_DAY_NAMES}
    if calendar.kind in names:
        # A typo here would silently skip nothing, so only real holiday names are allowed.
        unknown = set(body.excluded_titles) - set(names[calendar.kind])
        if unknown:
            raise HTTPException(422, f"not on {calendar.name}: {', '.join(sorted(unknown))}")
    session.merge(orm.PersonCalendar(person_id=person_id, enabled=True, **body.model_dump()))
    session.commit()


@app.post("/people/{person_id}/pto-blocks", status_code=201)
def add_pto_block(
    person_id: int, body: PTOBlockIn, account: CurrentAccount, session: DB
) -> PTOBlockOut:
    my_person(session, account, person_id)
    block = orm.PTOBlock(person_id=person_id, **body.model_dump())
    session.add(block)
    try:
        session.commit()
    except IntegrityError as error:
        session.rollback()
        if trips.is_double_booking(error):
            raise HTTPException(409, "PTO is already booked on some of these days") from None
        raise
    return block


# --- Calendars ------------------------------------------------------------


@app.get("/calendars")
def list_calendars(
    account: CurrentAccount, session: DB, kind: orm.CalendarKind | None = None
) -> list[CalendarOut]:
    """Shared calendars plus this account's own. `?kind=SCHOOL` lists school districts."""
    owner = orm.Calendar.owner_account_id
    query = select(orm.Calendar).where(or_(owner.is_(None), owner == account.id))
    if kind is not None:
        query = query.where(orm.Calendar.kind == kind)
    return session.scalars(query.order_by(orm.Calendar.name)).all()


@app.post("/calendars", status_code=201)
def create_calendar(body: CalendarIn, account: CurrentAccount, session: DB) -> CalendarOut:
    calendar = orm.Calendar(**body.model_dump(), owner_account_id=account.id)
    session.add(calendar)
    session.commit()
    return calendar


@app.post("/calendars/{calendar_id}/events", status_code=201)
def add_event(calendar_id: int, body: EventIn, account: CurrentAccount, session: DB) -> EventOut:
    owned_calendar(session, account, calendar_id)
    event = orm.CalendarEvent(calendar_id=calendar_id, **body.model_dump())
    session.add(event)
    session.commit()
    return event


# --- Groups and the optimizer --------------------------------------------


def group_out(session: Session, group: orm.Group, account: orm.Account, today: date) -> GroupOut:
    people = []
    for member in group.members:
        person, mine = member.person, manages(account, member.person)
        left, next_year = pto_left(session, person, today) if mine else (None, None)
        # Free/busy privacy: other families see a name, never a balance or schedule.
        people.append(MemberOut(
            id=person.id,
            name=person.name,
            kind=person.kind,
            mine=mine,
            pto_balance=person.pto_balance if mine else None,
            work_week=person.work_week if mine else None,
            pto_left=left,
            pto_next_year=next_year,
        ))
    return GroupOut(id=group.id, name=group.name, role=role_in(account, group), people=people)


@app.post("/groups", status_code=201)
def create_group(body: GroupIn, account: CurrentAccount, session: DB, today: Today) -> GroupOut:
    for person_id in set(body.person_ids):
        my_person(session, account, person_id)  # other families join by invite instead
    group = orm.Group(
        name=body.name,
        owner_account_id=account.id,
        members=[orm.GroupMember(person_id=pid) for pid in dict.fromkeys(body.person_ids)],
    )
    session.add(group)
    session.commit()
    return group_out(session, group, account, today)


@app.get("/groups/{group_id}")
def get_group(group_id: int, account: CurrentAccount, session: DB, today: Today) -> GroupOut:
    return group_out(session, my_group(session, account, group_id), account, today)


@app.post("/groups/{group_id}/members")
def add_members(
    group_id: int, body: AddMembersIn, account: CurrentAccount, session: DB, today: Today
) -> GroupOut:
    """Bring more of your own people (a kid, a partner) into a group you're in."""
    group = my_group(session, account, group_id)
    already = {m.person_id for m in group.members}
    for person_id in dict.fromkeys(body.person_ids):
        my_person(session, account, person_id)
        if person_id not in already:
            group.members.append(orm.GroupMember(person_id=person_id))
    session.commit()
    return group_out(session, group, account, today)


@app.delete("/groups/{group_id}/members/{person_id}", status_code=204)
def remove_member(group_id: int, person_id: int, account: CurrentAccount, session: DB) -> None:
    """The owner can remove anyone; a member can take their own people out."""
    group = my_group(session, account, group_id)
    member = next((m for m in group.members if m.person_id == person_id), None)
    if member is None:
        raise not_found(orm.Person, person_id)
    if role_in(account, group) != "OWNER" and not manages(account, member.person):
        raise HTTPException(403, "You can only remove your own people")
    group.members.remove(member)
    session.commit()


@app.get("/groups/{group_id}/windows")
def optimize(
    group_id: int,
    account: CurrentAccount,
    session: DB,
    params: Annotated[SearchParams, Depends()],
) -> SearchOut:
    """Rank the vacation windows everyone in the group can share."""
    group = load_group(session, group_id)
    if group is None or not can_see_group(account, group):
        raise not_found(orm.Group, group_id)
    return search_group(session, group, params)


app.include_router(account.router)
app.include_router(login.router)
app.include_router(trial.router)
app.include_router(sharing.router)
app.include_router(trips.router)
app.include_router(schedule.router)
app.include_router(reminders.router)
app.include_router(districts.router)
app.include_router(pdf_preview.router)
