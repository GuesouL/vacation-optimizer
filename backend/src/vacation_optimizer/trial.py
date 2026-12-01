"""POST /try/search: rank breaks for someone who hasn't signed in yet.

The point is "try before you buy": a visitor types their PTO and holidays and sees
real results straight away, and is asked to sign in only to save them. Nothing is
written to the database: the person is built in memory, searched, and forgotten,
like a test drive that never puts the car in your name.

Only what the onboarding form asks is accepted (one adult, federal holidays and
common company days). Kids and school calendars need saved data, so they come
after sign-in.
"""

from datetime import timedelta

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, model_validator

from .holidays import (
    COMPANY_DAY_NAMES,
    FEDERAL_HOLIDAY_NAMES,
    company_calendar,
    federal_calendar,
)
from .models import Person
from .ratelimit import limit_trial
from .schemas import RenewsOn, SearchOut
from .search import SearchParams, rank
from .trips import Today

router = APIRouter()

TRIAL_DAYS = 365  # a year ahead, the same as a fresh plan
TRIAL_LIMIT = 10  # enough to impress, small enough that saving the plan is the next step


class TrialIn(BaseModel):
    pto_balance: int = Field(ge=0, le=365)
    work_week: list[int] = Field(default=[0, 1, 2, 3, 4], min_length=1, max_length=7, description="Mon=0 ... Sun=6")
    skipped_holidays: list[str] = Field(default=[], max_length=20, description="Federal holidays their job doesn't give")
    skipped_company_days: list[str] = Field(default=[], max_length=20, description="Common company days they don't get")
    pto_allowance: int | None = Field(default=None, ge=0, le=365)
    pto_renews_on: RenewsOn | None = None
    pto_carryover_max: int | None = Field(default=None, ge=0, le=365)

    @model_validator(mode="after")
    def check(self):
        if any(day not in range(7) for day in self.work_week):
            raise ValueError("work_week days must be 0 (Mon) through 6 (Sun)")
        # Only names we know: the list can't be used to smuggle anything else in.
        known = set(FEDERAL_HOLIDAY_NAMES) | set(COMPANY_DAY_NAMES)
        if not set(self.skipped_holidays + self.skipped_company_days) <= known:
            raise ValueError("Unknown holiday name")
        return self


@router.post("/try/search", dependencies=[Depends(limit_trial)])
def try_search(body: TrialIn, today: Today) -> SearchOut:
    """Best breaks for the next year from a profile that isn't saved anywhere."""
    end = today + timedelta(days=TRIAL_DAYS - 1)
    # Holidays through the end of next year, so a renewal's holidays are known (same as loader).
    load_end = end + timedelta(days=366)
    federal = federal_calendar(today, load_end)
    company = company_calendar(today, load_end)
    # Company days a person doesn't tick are "excluded", exactly like a saved profile.
    person = Person(
        name="You",
        pto_balance=body.pto_balance,
        work_week=frozenset(body.work_week),
        calendars=[federal, company],
        excluded_events=set(body.skipped_holidays) | set(body.skipped_company_days),
        pto_allowance=body.pto_allowance,
        pto_renews_on=(body.pto_renews_on.month, body.pto_renews_on.day) if body.pto_renews_on else (1, 1),
        pto_carryover_max=body.pto_carryover_max or 0,
    )
    return rank([person], SearchParams(start=today, end=end, limit=TRIAL_LIMIT))
