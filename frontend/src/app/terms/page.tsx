import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "Terms · BridgeDay",
  description: "The ground rules for using BridgeDay, in plain words.",
};

/**
 * Terms of use. Same plain style as /privacy. This is a starting draft, not legal
 * advice: worth a lawyer's read before BridgeDay charges money or grows large.
 * When you change it, bump UPDATED so people can tell.
 */

const UPDATED = "December 2026";

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="mt-8">
      <h2 className="font-display text-xl font-bold">{title}</h2>
      {children}
    </section>
  );
}

export default function TermsPage() {
  return (
    <main className="mx-auto w-full max-w-2xl px-5 py-12">
      <Link href="/" className="text-sm text-app-muted underline">BridgeDay</Link>
      <h1 className="mt-4 font-display text-3xl font-bold tracking-tight">Terms</h1>
      <p className="mt-3 text-app-muted">Last updated {UPDATED}. By using BridgeDay you agree to these.</p>

      <Section title="What BridgeDay is">
        <p className="mt-3">
          A free planner that suggests when to take days off, using the holidays, PTO and school calendars
          you give it. It&rsquo;s a suggestion tool, not HR, payroll or legal advice.
        </p>
      </Section>

      <Section title="Check before you book">
        <p className="mt-3">
          Holiday and school dates can be wrong or change, and PDF calendars are read automatically.
          Always confirm dates with your employer and your kids&rsquo; school before you request time off or
          pay for travel. We aren&rsquo;t responsible for bookings, missed days or costs based on what the
          app shows.
        </p>
      </Section>

      <Section title="Your account">
        <ul className="mt-3 list-disc space-y-2 pl-5">
          <li>Use an email you control, and keep sign-in codes to yourself.</li>
          <li>Only add people you plan with, like your family or travel group.</li>
          <li>You must be 13 or older to make an account. Kids can be added by a parent, but don&rsquo;t sign in themselves.</li>
          <li>You can delete your account any time from Settings.</li>
        </ul>
      </Section>

      <Section title="Fair use">
        <ul className="mt-3 list-disc space-y-2 pl-5">
          <li>Don&rsquo;t try to break, overload or get around the limits of the service.</li>
          <li>Don&rsquo;t upload files you don&rsquo;t have the right to share.</li>
          <li>We may close accounts that misuse the service.</li>
        </ul>
      </Section>

      <Section title="Your data">
        <p className="mt-3">
          What you enter is yours. We use it only to run BridgeDay, as described in the{" "}
          <Link href="/privacy" className="underline">privacy note</Link>.
        </p>
      </Section>

      <Section title="No guarantees">
        <p className="mt-3">
          BridgeDay is provided as is. It may be down sometimes, and features may change or end. To the
          extent the law allows, we aren&rsquo;t liable for losses from using it.
        </p>
      </Section>

      <Section title="Changes">
        <p className="mt-3">
          If these terms change in a way that matters, we&rsquo;ll update the date above and tell signed-in
          users in the app.
        </p>
      </Section>
    </main>
  );
}
