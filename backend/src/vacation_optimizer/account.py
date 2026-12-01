"""DELETE /me: delete your own account and everything that's only yours.

Apple requires this for any app that lets people sign up, and it's what people expect
from a website too. The hard part isn't deleting rows, it's deciding what is "only
yours" when plans are shared. The rules, like clearing out a shared garage bay:

- People only you manage (you, your kids, a partner who never signed in) are deleted,
  with their PTO, bookings and calendar switches.
- Someone with their own login keeps their own person. If you added your partner and
  they later signed in, they stay; you just stop managing them.
- If someone else added you to their plan, you stay in their plan (it's their data
  about who they travel with). Only the link to your login is cut.
- A group you own moves to another member who has a login, so their plan survives.
  With nobody left to hand it to, the group and its trips are deleted.
- Your private calendars go too, unless someone who stays still uses one: then it
  moves to them, so their plan doesn't lose a work schedule overnight.
- Share links you made, pending sign-in codes and the account row itself are deleted.

Plain SQL statements, not ORM deletes, so Postgres's ON DELETE CASCADE rules do the
fan-out (person -> pto_block, group -> trips, ...) in one place.
"""

import logging

from fastapi import APIRouter
from sqlalchemy import delete, or_, select, update
from sqlalchemy.orm import Session

from . import mailer, orm
from .access import my_people_filter
from .auth import CurrentAccount
from .db import DB

router = APIRouter()
log = logging.getLogger(__name__)


def _other_account(person: orm.Person, me: int) -> int | None:
    """The login, other than mine, that can still reach this person."""
    for account_id in (person.linked_account_id, person.managed_by_account_id):
        if account_id is not None and account_id != me:
            return account_id
    return None


def delete_account(session: Session, account: orm.Account) -> None:
    me = account.id

    # 1. People: delete the ones only I can reach, unhook the rest.
    doomed_people: set[int] = set()
    for person in session.scalars(select(orm.Person).where(my_people_filter(account))):
        if _other_account(person, me) is None:
            doomed_people.add(person.id)
    session.execute(update(orm.Person).where(orm.Person.managed_by_account_id == me).values(managed_by_account_id=None))
    session.execute(update(orm.Person).where(orm.Person.linked_account_id == me).values(linked_account_id=None))

    # 2. Groups I own: hand each to another member with a login, or delete it.
    doomed_groups: list[int] = []
    for group in session.scalars(select(orm.Group).where(orm.Group.owner_account_id == me)):
        heirs = sorted(
            heir
            for member in group.members
            if member.person_id not in doomed_people and (heir := _other_account(member.person, me))
        )
        if heirs:
            group.owner_account_id = heirs[0]  # lowest id = the earliest account to join, stable
        else:
            doomed_groups.append(group.id)
    session.flush()

    # 3. Share links I made (in any group), then the groups nobody inherits.
    session.execute(delete(orm.ShareLink).where(orm.ShareLink.created_by_account_id == me))
    if doomed_groups:
        session.execute(delete(orm.Group).where(orm.Group.id.in_(doomed_groups)))

    # 4. My private calendars: keep the ones a remaining person still uses.
    for calendar_id in session.scalars(select(orm.Calendar.id).where(orm.Calendar.owner_account_id == me)).all():
        user = session.scalars(
            select(orm.Person)
            .join(orm.PersonCalendar, orm.PersonCalendar.person_id == orm.Person.id)
            .where(orm.PersonCalendar.calendar_id == calendar_id, orm.Person.id.not_in(doomed_people or {0}))
            .where(or_(orm.Person.linked_account_id.is_not(None), orm.Person.managed_by_account_id.is_not(None)))
            .order_by(orm.Person.id)
        ).first()
        if user is not None:
            heir = user.linked_account_id or user.managed_by_account_id
            session.execute(update(orm.Calendar).where(orm.Calendar.id == calendar_id).values(owner_account_id=heir))
        else:
            session.execute(delete(orm.Calendar).where(orm.Calendar.id == calendar_id))

    # 5. The people, any leftover codes, and the login itself.
    if doomed_people:
        session.execute(delete(orm.Person).where(orm.Person.id.in_(doomed_people)))
    session.execute(delete(orm.LoginCode).where(orm.LoginCode.email == account.email))
    session.execute(delete(orm.Account).where(orm.Account.id == me))
    session.expire_all()  # the ORM's cached rows are stale after bulk statements


@router.delete("/me", status_code=204)
def delete_me(account: CurrentAccount, session: DB) -> None:
    """Delete your account for good. There's no undo: the app asks twice before calling this."""
    email = account.email
    delete_account(session, account)
    session.commit()
    log.info("Account deleted")  # no address in the log: the point is to forget them
    try:
        mailer.send_email(
            email,
            "Your BridgeDay account was deleted",
            "Your BridgeDay account and the plans only you used have been deleted.\n\n"
            "You can make a new account any time at https://bridgeday.app.",
        )
    except Exception as error:  # the delete already happened; a failed goodbye mustn't undo or hide it
        log.warning("Deletion email not sent: %s", error)
