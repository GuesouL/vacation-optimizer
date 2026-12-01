import type { Profile } from "./profile";

/**
 * Trying BridgeDay before signing in. The profile typed on /try is kept in this
 * browser only (localStorage), so after sign-in the home page can set the plan up
 * from it instead of asking the same questions twice.
 */

const KEY = "vo.pendingProfile";
const MAX_AGE_MS = 24 * 60 * 60 * 1000; // a day: an old leftover shouldn't surprise anyone

/** What `POST /try/search` takes. */
export function trialBody(profile: Profile) {
  return {
    pto_balance: profile.ptoBalance,
    work_week: profile.workWeek,
    skipped_holidays: profile.skippedHolidays,
    skipped_company_days: profile.skippedCompanyDays ?? [],
    ...(profile.renewal && {
      pto_allowance: profile.renewal.allowance,
      pto_renews_on: { month: profile.renewal.month, day: profile.renewal.day },
      pto_carryover_max: profile.renewal.carryoverMax,
    }),
  };
}

export function savePending(profile: Profile, now = Date.now()) {
  try {
    localStorage.setItem(KEY, JSON.stringify({ profile, savedAt: now }));
  } catch {
    // Private mode or storage off: they'll just fill the form in again after sign-in.
  }
}

/** The profile from /try, once: reading it clears it, so a plan is never set up twice. */
export function takePending(now = Date.now()): Profile | null {
  try {
    const raw = localStorage.getItem(KEY);
    localStorage.removeItem(KEY);
    if (!raw) return null;
    const { profile, savedAt } = JSON.parse(raw) as { profile: Profile; savedAt: number };
    if (!profile || typeof profile.ptoBalance !== "number" || now - savedAt > MAX_AGE_MS) return null;
    return profile;
  } catch {
    return null;
  }
}
