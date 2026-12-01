import { beforeEach, describe, expect, it } from "vitest";

import type { Profile } from "./profile";
import { savePending, takePending, trialBody } from "./trial";

const profile: Profile = {
  name: "Sam",
  ptoBalance: 12,
  workWeek: [0, 1, 2, 3],
  skippedHolidays: ["Columbus Day"],
  skippedCompanyDays: null,
  renewal: { allowance: 15, month: 4, day: 1, carryoverMax: 5 },
};

// A tiny in-memory localStorage, since tests run outside a browser.
beforeEach(() => {
  const store = new Map<string, string>();
  globalThis.localStorage = {
    getItem: (k: string) => store.get(k) ?? null,
    setItem: (k: string, v: string) => void store.set(k, v),
    removeItem: (k: string) => void store.delete(k),
  } as Storage;
});

describe("trialBody", () => {
  it("maps the form to the API's fields", () => {
    expect(trialBody(profile)).toEqual({
      pto_balance: 12,
      work_week: [0, 1, 2, 3],
      skipped_holidays: ["Columbus Day"],
      skipped_company_days: [],
      pto_allowance: 15,
      pto_renews_on: { month: 4, day: 1 },
      pto_carryover_max: 5,
    });
  });
});

describe("pending profile", () => {
  it("comes back once", () => {
    savePending(profile, 1000);
    expect(takePending(2000)).toEqual(profile);
    expect(takePending(3000)).toBeNull();
  });

  it("is dropped after a day", () => {
    savePending(profile, 0);
    expect(takePending(25 * 60 * 60 * 1000)).toBeNull();
  });

  it("ignores junk", () => {
    localStorage.setItem("vo.pendingProfile", "{not json");
    expect(takePending()).toBeNull();
  });
});
