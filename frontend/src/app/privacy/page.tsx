import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "Privacy · BridgeDay",
  description: "What BridgeDay keeps, what it never collects, and who helps run it.",
};

/**
 * The privacy note. Plain words, no legal boilerplate: what we keep and why,
 * what we never collect, and which outside services touch your data.
 * Keep it true: when a feature starts storing something new, add it here.
 */

const KEEP: [string, string][] = [
  ["Your email and first name", "to sign you in and to send the emails you turn on."],
  ["PTO, work week and holidays", "for you and anyone you add, so the plan can rank breaks."],
  ["Kids' first names and school calendars", "so breaks line up with school."],
  ["Busy days you type or import", "from a .ics or PDF file. We keep the dates you tick, not the file."],
  ["Trips you save or book", "so your PTO left stays right."],
];

const NEVER = [
  "No ads, and we never sell or rent your data.",
  "No tracking or analytics scripts. We don't follow you around the web.",
  "No location, contacts or device IDs.",
  "No passwords. You sign in with Google or a one-time code sent to your email.",
];

const HELPERS: [string, string][] = [
  ["Google", "if you choose Google sign-in. We get your email and name, nothing else."],
  ["Resend", "sends sign-in codes and the reminder emails."],
  ["Vercel and Render", "run the website and the server."],
  ["Neon", "hosts the database."],
  ["Sentry", "gets a report when something breaks on our server, so we can fix it. Reports leave out your email and the plan's details."],
  ["Anthropic (Claude)", "reads a scanned PDF school calendar when the file has no readable text. The file isn't used to train AI models."],
];

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="mt-8">
      <h2 className="font-display text-xl font-bold">{title}</h2>
      {children}
    </section>
  );
}

export default function PrivacyPage() {
  return (
    <main className="mx-auto w-full max-w-2xl px-5 py-12">
      <Link href="/" className="text-sm text-app-muted underline">BridgeDay</Link>
      <h1 className="mt-4 font-display text-3xl font-bold tracking-tight">Privacy</h1>
      <p className="mt-3 text-app-muted">
        BridgeDay keeps only what it needs to plan your days off. Here is all of it, in plain words.
      </p>

      <Section title="What we keep">
        <ul className="mt-3 space-y-2">
          {KEEP.map(([what, why]) => (
            <li key={what}><b className="font-semibold">{what}</b>, {why}</li>
          ))}
        </ul>
      </Section>

      <Section title="What we never collect">
        <ul className="mt-3 list-disc space-y-2 pl-5">
          {NEVER.map((line) => <li key={line}>{line}</li>)}
        </ul>
      </Section>

      <Section title="Emails">
        <p className="mt-3">
          Reminder emails are off until you turn them on in Settings, and one switch turns them off again.
          Sign-in codes are only sent when you ask for one.
        </p>
      </Section>

      <Section title="Sharing">
        <p className="mt-3">
          Nothing is public unless you make a link. A view link shows first names and dates only.
          An invite link lets someone join your plan. Each one is made by you, from the Share panel.
        </p>
      </Section>

      <Section title="Services that help run BridgeDay">
        <ul className="mt-3 space-y-2">
          {HELPERS.map(([who, what]) => (
            <li key={who}><b className="font-semibold">{who}</b> {what}</li>
          ))}
        </ul>
      </Section>

      <Section title="Deleting your account">
        <p className="mt-3">
          Settings has a Delete my account button. It deletes you, the people only you added, their PTO
          and trips, and your private calendars, straight away. Plans you share keep going for the others:
          a group you made moves to another member, and anyone with their own login keeps their own details.
          Nightly backups that still hold your data are replaced within 30 days.
        </p>
      </Section>

      <Section title="Trying it without an account">
        <p className="mt-3">
          The &ldquo;Try it&rdquo; page sends your PTO and holiday picks to our server to rank breaks,
          then forgets them. Nothing is saved until you sign in.
        </p>
      </Section>
    </main>
  );
}
