"use client";

import Link from "next/link";
import { signIn } from "next-auth/react";
import { useState } from "react";

import Logo from "@/components/Logo";
import ProfileForm from "@/components/ProfileForm";
import TryCalendar from "@/components/TryCalendar";
import WindowList from "@/components/WindowList";
import { api, type Search, type Window } from "@/lib/api";
import { describeCost } from "@/lib/costs";
import { addDays, type ISODate, today } from "@/lib/dates";
import { holidaysIn } from "@/lib/holidays";
import type { Profile } from "@/lib/profile";
import { savePending, trialBody } from "@/lib/trial";

const btn =
  "w-full rounded-xl bg-app-btn px-5 py-3.5 text-center text-[17px] font-semibold text-app-on-btn hover:bg-app-btn-hover";

/**
 * Try BridgeDay with no account: the same questions as setup, real results from the
 * same engine, and a sign-in only when you want to keep them.
 */
export default function TryPage() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [result, setResult] = useState<Search | null>(null);
  const [selected, setSelected] = useState<Window | null>(null);
  const [start] = useState<ISODate>(() => today());
  const [holidays, setHolidays] = useState<Map<ISODate, string>>(new Map());

  async function search(typed: Profile) {
    const { data, error } = await api.POST("/try/search", { body: trialBody(typed) });
    if (!data) throw error;
    setHolidays(await holidaysYouGet(start, typed));
    setProfile(typed);
    setResult(data);
    setSelected(null);
    window.scrollTo({ top: 0 });
  }

  function save() {
    if (!profile) return;
    savePending(profile); // the home page picks this up after sign-in
    signIn(undefined, { redirectTo: "/" });
  }

  return (
    // Results widen on laptops to make room for the calendar; the form stays narrow.
    <main className={`mx-auto w-full max-w-md px-4 py-12 ${result ? "lg:max-w-6xl lg:px-6" : ""}`}>
      <Link href="/" aria-label="BridgeDay home" className="inline-block"><Logo height={48} className="h-12 w-auto" /></Link>

      {!result ? (
        <>
          <h1 className="mt-6 text-3xl font-semibold tracking-tight">Try it, no account needed</h1>
          <p className="mt-2 text-app-muted">
            Tell us your PTO and holidays and we&rsquo;ll find your best breaks for the next 12 months.
            Nothing is saved unless you sign in.
          </p>
          <ProfileForm initialName="" submitLabel="Find my best breaks" savingLabel="Finding…" onSubmit={search} />
        </>
      ) : (
        <>
          <h1 className="mt-6 text-3xl font-semibold tracking-tight">
            {profile?.name ? `${profile.name}, here are your best breaks` : "Your best breaks"}
          </h1>
          <p className="mt-2 text-app-muted">
            With {profile?.ptoBalance} PTO days, ranked by days off per PTO day.
          </p>
          {result.message && <p className="mt-4 text-app-muted">{result.message}</p>}

          {/* Phones: the calendar first (your year at a glance), then the list.
              Laptops: the list on the left, the calendar on the right (kept in view while the list scrolls). */}
          <div className="flex flex-col lg:mt-6 lg:grid lg:grid-cols-[minmax(0,26rem)_minmax(0,1fr)] lg:items-start lg:gap-10">
            <div>
              <div className="mt-6 rounded-2xl bg-app-surface p-4 lg:mt-0">
                <p className="font-semibold">Keep these and plan with your family</p>
                <p className="mt-1 text-sm text-app-muted">
                  Sign in to save this plan, add a partner or kids with their school calendar, and book a trip.
                </p>
                <button onClick={save} className={`mt-3 ${btn}`}>Save my plan</button>
              </div>

              <WindowList
                title="Best breaks"
                empty="No break fits your PTO in the next 12 months."
                windows={result.windows}
                selected={selected}
                onSelect={setSelected}
                describe={describeCost}
                badge={(w) => (w.score ? `${w.score.toFixed(1)}×` : null)}
              />
              <WindowList
                title="Long weekends, no PTO needed"
                empty="None in the next 12 months."
                windows={result.free_long_weekends}
                selected={selected}
                onSelect={setSelected}
                describe={describeCost}
                badge={() => null}
              />
              <button onClick={() => setResult(null)} className="mt-8 w-full text-center text-app-muted underline">
                Change my answers
              </button>
            </div>
            <div className="order-first mt-6 lg:sticky lg:top-8 lg:order-none lg:mt-0">
              <TryCalendar
                start={start}
                holidays={holidays}
                workWeek={profile?.workWeek ?? [0, 1, 2, 3, 4]}
                picks={result.windows}
                selected={selected}
              />
            </div>
          </div>
        </>
      )}
      <p className="mt-10 text-center text-sm text-app-muted">
        <Link href="/privacy" className="underline">How we handle your data</Link>
      </p>
    </main>
  );
}

/**
 * The holidays this person gets over the next 12 months, by day, for the calendar:
 * federal ones and common company days, minus the ones they said they work. Same
 * rule as the search itself (see trialBody), so the dots match the results.
 */
async function holidaysYouGet(start: ISODate, profile: Profile): Promise<Map<ISODate, string>> {
  const years = [...new Set([start, addDays(start, 364)].map((d) => Number(d.slice(0, 4))))];
  const skipped = new Set([...profile.skippedHolidays, ...(profile.skippedCompanyDays ?? [])]);
  try {
    const lists = await Promise.all(
      (["federal", "company"] as const).flatMap((kind) => years.map((year) => holidaysIn(kind, year))),
    );
    return new Map(lists.flat().filter((h) => !skipped.has(h.name)).map((h) => [h.date, h.name]));
  } catch {
    return new Map(); // the calendar still draws the breaks, just without holiday dots
  }
}
