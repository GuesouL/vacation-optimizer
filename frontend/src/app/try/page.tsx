"use client";

import Link from "next/link";
import { signIn } from "next-auth/react";
import { useState } from "react";

import ProfileForm from "@/components/ProfileForm";
import WindowList from "@/components/WindowList";
import { api, type Search, type Window } from "@/lib/api";
import { describeCost } from "@/lib/costs";
import type { Profile } from "@/lib/profile";
import { savePending, trialBody } from "@/lib/trial";
import Logo from "@/components/Logo";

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

  async function search(typed: Profile) {
    const { data, error } = await api.POST("/try/search", { body: trialBody(typed) });
    if (!data) throw error;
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
    <main className="mx-auto w-full max-w-md px-4 py-12">
      <Link href="/" aria-label="BridgeDay home" className="self-start"><Logo height={36} /></Link>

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

          <div className="mt-6 rounded-2xl bg-app-surface p-4">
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
        </>
      )}
      <p className="mt-10 text-center text-sm text-app-muted">
        <Link href="/privacy" className="underline">How we handle your data</Link>
      </p>
    </main>
  );
}
