"""The optimizer: find the best vacation windows a whole group can share.

1. Build each person's day-by-day timeline: FREE, WORK or BUSY.
2. Slide a window of every allowed length across the date range.
3. Each person's PTO cost for a window = their WORK days inside it.
4. Drop windows with a BUSY day, or that cost more than anyone has left.
5. Rank what's left.

Prefix sums make step 3 one subtraction per window instead of a day-by-day
recount, like reading two odometer readings instead of counting every mile.
"""

from dataclasses import dataclass
from datetime import date, timedelta
from itertools import accumulate
from typing import Literal

from .models import DayStatus, Effect, Person, SearchResult, Window

SortOrder = Literal["best_value", "longest"]


def timeline(person: Person, start: date, end: date) -> list[DayStatus]:
    """One status per day from start to end, inclusive."""
    free: set[date] = set()  # a set, so a day listed in two calendars counts once
    busy: set[date] = set()
    for calendar in person.calendars:
        for event in calendar.events:
            if event.title in person.excluded_events or event.effect is Effect.NOTE:
                continue  # a half day is still a school day: it's for reading, not planning
            target = busy if event.effect is Effect.BUSY else free
            target.update(event.days())
    for block in person.committed_pto:
        free.update(block.days())

    statuses = []
    for offset in range((end - start).days + 1):
        day = start + timedelta(days=offset)
        if day in busy:  # BUSY is checked first, so it beats any day off
            statuses.append(DayStatus.BUSY)
        elif day in free or day.weekday() not in person.work_week:
            statuses.append(DayStatus.FREE)
        else:
            statuses.append(DayStatus.WORK)
    return statuses


@dataclass
class PTOYear:
    """One stretch between renewals, as day indexes [first, stop) into the search."""

    first: int
    stop: int
    budget: int  # PTO available here if no other new trip is taken
    fresh: int  # what a renewal brings before carryover: allowance minus booked days


def pto_years(person: Person, start: date, end: date) -> list[PTOYear] | None:
    """Split the search at each renewal date. None means the person can't take PTO (a kid).

    Like a service interval: each period starts with a fresh allowance, plus
    whatever carryover the employer lets roll in from the last one.
    """
    remaining = person.remaining_pto(start)
    total_days = (end - start).days + 1
    if remaining is None:
        return None
    if person.pto_allowance is None:
        # No yearly number: one balance for the whole search (the old behavior).
        return [PTOYear(0, total_days, remaining, remaining)]

    years = []
    first, budget = start, remaining
    while first <= end:
        renewal = person.next_renewal(first)
        last = min(end, renewal - timedelta(days=1))
        if years:  # a renewal: fresh allowance minus trips already booked, plus carryover
            fresh = person.pto_allowance - person.charged_days(first, renewal - timedelta(days=1))
            budget = fresh + min(person.pto_carryover_max, max(0, years[-1].budget))
        else:
            fresh = budget
        years.append(PTOYear((first - start).days, (last - start).days + 1, budget, fresh))
        first = renewal
    return years


def _affordable(years: list[PTOYear] | None, work: list[int], i: int, j: int, carry_max: int) -> int | None:
    """Total PTO for days i..j-1 if every PTO year it touches can pay its part, else None."""
    if years is None:  # kids: only free days work
        return 0 if work[j] == work[i] else None
    total = 0
    spent_before: int | None = None  # this trip's share in the previous PTO year
    for k, year in enumerate(years):
        lo, hi = max(i, year.first), min(j, year.stop)
        if lo >= hi:
            spent_before = None
            continue
        cost = work[hi] - work[lo]
        budget = year.budget
        if spent_before is not None:
            # The trip's first half also shrinks what carries over into this year.
            leftover = years[k - 1].budget - spent_before
            budget = year.fresh + min(carry_max, max(0, leftover))
        if cost > budget:
            return None
        total += cost
        spent_before = cost
    return total


def booking_cost(person: Person, as_of: date, start: date, end: date) -> int | None:
    """PTO an adult spends to book start..end (inclusive), or None if their PTO can't cover it.

    Same math as the search, so a trip the plan offered can always be booked:
    holidays and weekends are free, and a trip crossing a renewal date is paid
    from both PTO years.
    """
    if start < as_of:
        raise ValueError("can't book a trip that has already started")
    years = pto_years(person, as_of, end)
    if years is None:
        raise ValueError(f"{person.name} doesn't take PTO")
    work = _prefix_sums(timeline(person, as_of, end), DayStatus.WORK)
    first, stop = (start - as_of).days, (end - as_of).days + 1
    return _affordable(years, work, first, stop, person.pto_carryover_max)


def _prefix_sums(statuses: list[DayStatus], status: DayStatus) -> list[int]:
    """sums[i] = how many of the first i days have `status`."""
    return [0, *accumulate(1 if s is status else 0 for s in statuses)]


def find_windows(
    people: list[Person],
    start: date,
    end: date,
    min_days: int = 3,
    max_days: int = 16,
    sort: SortOrder = "best_value",
    explain: bool = True,
) -> SearchResult:
    total_days = (end - start).days + 1
    if len({p.name for p in people}) != len(people):
        # Everything below is keyed by name; a repeat would silently merge two people.
        raise ValueError("every person in a search needs a different name")
    work = {}
    busy = {}
    # Worked out once per search, not once per window: it doesn't change as the window slides.
    budgets = {p.name: pto_years(p, start, end) for p in people}
    for person in people:
        statuses = timeline(person, start, end)
        work[person.name] = _prefix_sums(statuses, DayStatus.WORK)
        busy[person.name] = _prefix_sums(statuses, DayStatus.BUSY)

    def costs(i: int, j: int) -> dict[str, int] | None:
        """PTO cost per person for days i..j-1, or None if the window is blocked."""
        result = {}
        for person in people:
            if busy[person.name][j] - busy[person.name][i]:
                return None
            cost = _affordable(budgets[person.name], work[person.name], i, j, person.pto_carryover_max)
            if cost is None:
                return None
            result[person.name] = cost
        return result

    def free_for_everyone(index: int) -> bool:
        if not 0 <= index < total_days:
            return False
        return all(
            work[p.name][index + 1] == work[p.name][index]
            and busy[p.name][index + 1] == busy[p.name][index]
            for p in people
        )

    windows = []
    for length in range(min_days, max_days + 1):
        for i in range(total_days - length + 1):
            j = i + length
            cost = costs(i, j)
            if cost is None:
                continue
            # Skip a window that could grow by a free day and still fit the length
            # limit: Fri-Sun of a Thanksgiving weekend is just a worse Thu-Sun.
            if length < max_days and (free_for_everyone(i - 1) or free_for_everyone(j)):
                continue
            windows.append(
                Window(start + timedelta(days=i), start + timedelta(days=j - 1), cost)
            )

    paid = [w for w in windows if w.bottleneck_cost > 0]
    free = sorted((w for w in windows if w.bottleneck_cost == 0), key=lambda w: w.start)
    if sort == "longest":
        paid.sort(key=lambda w: (-w.days, w.bottleneck_cost, w.start))
    else:
        # Ties are common, so the earliest window always wins a tie.
        paid.sort(key=lambda w: (-w.score, w.start, -w.days))

    message = None
    blocked_by: list[str] = []
    if not paid and not free:
        message = "No window fits everyone in this date range."
        if explain and len(people) > 1:
            blocked_by = blockers(people, start, end, min_days, max_days)
            if blocked_by:
                message = f"{' and '.join(blocked_by)} can't take any break in this date range, so none fits everyone."
    return SearchResult(paid, free, message, blocked_by)


def blockers(people: list[Person], start: date, end: date, min_days: int, max_days: int) -> list[str]:
    """Who can't take a single break on their own. Only asked when a group search came back
    empty, so it costs nothing on a normal search.

    Like a parallel circuit that's dead: test each branch alone to find the open one.
    The usual culprit is a kid with an empty school calendar: every weekday reads as a
    school day, so no 3-day stretch is ever free and every group window fails on them.
    """
    stuck = []
    for person in people:
        alone = find_windows([person], start, end, min_days, max_days, explain=False)
        if not alone.windows and not alone.free_long_weekends:
            stuck.append(person.name)
    return stuck


def distinct_windows(windows: list[Window]) -> list[Window]:
    """Keep each window only if it doesn't overlap a better-ranked one.

    Fri Oct 9-Mon Oct 12 and Sat Oct 10-Tue Oct 13 are the same Columbus Day
    break seen two ways. Walking the ranked list and skipping overlaps leaves
    one card per real opportunity.
    """
    kept: list[Window] = []
    for window in windows:
        if all(window.end < k.start or window.start > k.end for k in kept):
            kept.append(window)
    return kept
