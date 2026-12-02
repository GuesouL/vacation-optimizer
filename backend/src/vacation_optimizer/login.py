"""Sign in without Google: we email a 6-digit code, you type it back.

Why a code and not a password: a password means storing hashes, a reset flow,
and being a target when other sites leak passwords. A code proves you own the
inbox, which is all Google sign-in proves too. Why a code and not a magic link:
on a phone (and later in an iPhone app), a link opens in whatever browser the
mail app picks, not the one you were signing in on. A code works anywhere.

The flow, like a shop's key-cutting log:
1. POST /auth/email-code   cut a key: store a keyed hash of a fresh code, email the code.
2. POST /auth/verify-code  try the key: 5 tries, 10 minutes, then it's scrapped.
The Next.js server calls step 2 from Auth.js, and only signs you in when it passes.
Accounts are matched by email, so a code and Google land in the same account.
"""

import hashlib
import hmac
import logging
import os
import secrets
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, func, select

from . import mailer, orm
from .auth import secret
from .db import DB
from .ratelimit import SlidingWindow

router = APIRouter()
log = logging.getLogger(__name__)

CODE_LIFETIME = timedelta(minutes=10)
MAX_TRIES = 5  # 5 guesses at 1 in a million each: a lucky guess is out of reach
RESEND_WAIT = timedelta(seconds=60)  # one code a minute per address
PER_EMAIL_PER_HOUR = 5  # so nobody can flood someone else's inbox through us


def global_hourly_limit() -> int:
    """Codes for everyone per hour. A ceiling that protects the email quota (Resend's
    free plan is 100 a day) and our sending reputation if someone scripts this."""
    return int(os.environ.get("LOGIN_CODES_PER_HOUR", "60"))


# Apple's App Review needs a way in that doesn't depend on reading someone's inbox.
# One fixed address + a long fixed code, set only on the server, off when either is
# missing. Like a master key kept in the office safe: it opens exactly one door (the
# demo account), the lock is long (10+ digits, not 6) and the door stops answering
# after a few wrong tries a minute, so guessing it is hopeless.
REVIEW_MIN_DIGITS = 10
REVIEW_TRIES_PER_MINUTE = 5
review_tries = SlidingWindow()


def review_login() -> tuple[str, str] | None:
    """(email, code) for the App Review demo account, or None when it's off."""
    email = os.environ.get("REVIEW_LOGIN_EMAIL", "").strip().lower()
    code = os.environ.get("REVIEW_LOGIN_CODE", "").strip()
    if not email or not (code.isdigit() and len(code) >= REVIEW_MIN_DIGITS):
        return None  # a short or non-numeric code is a mistake, so stay off rather than weak
    return email, code


class EmailIn(BaseModel):
    email: str = Field(max_length=320)

    @field_validator("email")
    @classmethod
    def looks_like_email(cls, value: str) -> str:
        value = value.strip().lower()
        local, _, domain = value.partition("@")
        if not local or "." not in domain or " " in value:
            raise ValueError("Enter a full email address, like you@example.com")
        return value


class CodeIn(EmailIn):
    code: str = Field(min_length=1, max_length=20)


class VerifiedOut(BaseModel):
    email: str


def code_hash(email: str, code: str) -> str:
    """HMAC, not plain SHA-256: there are only a million codes, so a plain hash could
    be reversed by trying them all. Keyed with the server secret, it can't."""
    return hmac.new(secret().encode(), f"{email}:{code}".encode(), hashlib.sha256).hexdigest()


def now() -> datetime:
    return datetime.now(UTC)


@router.post("/auth/email-code", status_code=204)
def send_code(body: EmailIn, session: DB) -> None:
    """Email a fresh code. Answers the same whether or not an account exists, so
    nobody can use this to find out who has signed up."""
    email, current = body.email, now()
    review = review_login()
    if review and email == review[0]:
        return  # the reviewer already has the fixed code; nothing to email
    # Housekeeping: codes are worthless after 10 minutes; keep a day for the limits below.
    session.execute(delete(orm.LoginCode).where(orm.LoginCode.created_at < current - timedelta(days=1)))

    recent = session.scalars(
        select(orm.LoginCode.created_at)
        .where(orm.LoginCode.email == email, orm.LoginCode.created_at > current - timedelta(hours=1))
        .order_by(orm.LoginCode.created_at.desc())
    ).all()
    if recent and recent[0] > current - RESEND_WAIT:
        raise HTTPException(429, "We just sent a code. Check your inbox, or wait a minute and ask again.")
    if len(recent) >= PER_EMAIL_PER_HOUR:
        raise HTTPException(429, "Too many codes for this address. Try again in an hour.")
    everyone = session.scalar(
        select(func.count()).select_from(orm.LoginCode).where(orm.LoginCode.created_at > current - timedelta(hours=1))
    )
    if everyone >= global_hourly_limit():
        log.warning("login code hourly limit reached (%s)", everyone)
        raise HTTPException(429, "Email sign-in is busy right now. Try again soon, or use Google.")

    code = f"{secrets.randbelow(1_000_000):06d}"  # secrets, not random: random is guessable
    session.add(orm.LoginCode(email=email, code_hash=code_hash(email, code), expires_at=current + CODE_LIFETIME))
    try:
        # The code leads the subject so a phone can offer it from the notification.
        mailer.send_email(
            email,
            f"{code} is your BridgeDay code",
            f"Your BridgeDay sign-in code is {code}.\n\n"
            "It works for 10 minutes. If you didn't ask for it, ignore this email: nobody can sign in without it.",
        )
    except mailer.EmailNotConfigured:
        session.rollback()
        raise HTTPException(503, "Email sign-in isn't set up on this server yet") from None
    except Exception:
        session.rollback()
        log.exception("sign-in code email failed")
        raise HTTPException(502, "We couldn't send the email. Try again in a minute.") from None
    session.commit()  # only after the email went out, so a failed send doesn't use up a slot


@router.post("/auth/verify-code")
def verify_code(body: CodeIn, session: DB) -> VerifiedOut:
    """Check a code. Only the newest code for an address counts, and each code is
    spent on success, so it can't be used twice."""
    email = body.email
    typed = "".join(ch for ch in body.code if ch.isdigit())  # "123 456" works too
    review = review_login()
    if review and email == review[0]:
        if not review_tries.allow(email, REVIEW_TRIES_PER_MINUTE):
            raise HTTPException(400, "That code has expired. Ask for a new one.")
        if not hmac.compare_digest(typed, review[1]):  # same time whether 1 or 9 digits match
            raise HTTPException(400, "That code isn't right. Check the email and try again.")
        log.info("App Review demo login used")
        return VerifiedOut(email=email)
    row = session.scalars(
        select(orm.LoginCode)
        .where(orm.LoginCode.email == email)
        .order_by(orm.LoginCode.created_at.desc(), orm.LoginCode.id.desc())
        .limit(1)
        .with_for_update()  # two tries at once can't both read "4 attempts"
    ).one_or_none()
    if row is None or row.expires_at < now() or row.attempts >= MAX_TRIES:
        raise HTTPException(400, "That code has expired. Ask for a new one.")
    row.attempts += 1
    if not hmac.compare_digest(row.code_hash, code_hash(email, typed)):
        session.commit()  # the failed try counts
        raise HTTPException(400, "That code isn't right. Check the email and try again.")
    session.delete(row)
    session.commit()
    return VerifiedOut(email=email)
