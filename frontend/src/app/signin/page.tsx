"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { getProviders, signIn } from "next-auth/react";
import { type FormEvent, Suspense, useEffect, useState, useSyncExternalStore } from "react";

import { api, errorMessage } from "@/lib/api";
import { inIosApp } from "@/lib/inApp";
import { safeRedirect } from "@/lib/signin";
import Logo from "@/components/Logo";

/**
 * Our own sign-in page (Auth.js sends every signIn() here): Google, or a 6-digit
 * code emailed to any address. Two steps for the code: ask for it, then type it.
 *
 * Inside the iPhone app, Google is hidden: Google refuses to show its sign-in page
 * inside an app's built-in browser view. Accounts are matched by email, so someone
 * who signed up with Google gets into the same account with a code to that Gmail.
 */

const input = "mt-1 block w-full rounded-lg border border-app-line bg-app-surface px-3 py-2.5 text-[17px]";
const primary =
  "w-full rounded-xl bg-app-btn px-5 py-3 text-center text-[17px] font-semibold text-app-on-btn hover:bg-app-btn-hover disabled:opacity-60";
const secondary =
  "w-full rounded-xl border border-app-line bg-app-surface px-5 py-3 text-center text-[17px] font-semibold hover:border-app-muted";

const REFUSED: Record<string, string> = {
  wrong: "That code isn't right. Check the email and try again.",
  expired: "That code has expired or was tried too many times. Ask for a new one.",
  unavailable: "We couldn't reach the server. Wait a moment and try again.",
};

const noSubscribe = () => () => {}; // the user agent never changes while the page is open

function SignIn() {
  const params = useSearchParams();
  const redirectTo = safeRedirect(params.get("callbackUrl"));
  const [providers, setProviders] = useState<string[] | null>(null);
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [sentTo, setSentTo] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // The server renders "not in the app" (it can't know); the browser then reads its own
  // user agent. useSyncExternalStore is React's way to read an outside value like that.
  const inApp = useSyncExternalStore(noSubscribe, () => inIosApp(), () => false);

  useEffect(() => {
    getProviders().then((p) => setProviders(Object.keys(p ?? {})));
  }, []);
  const showGoogle = !inApp && !!providers?.includes("google");

  async function sendCode(event?: FormEvent) {
    event?.preventDefault();
    setBusy(true);
    setError(null);
    const { error } = await api.POST("/auth/email-code", { body: { email } }).catch((err) => ({ error: err }));
    setBusy(false);
    if (error) setError(errorMessage(error));
    else {
      setSentTo(email.trim().toLowerCase());
      setCode("");
    }
  }

  async function checkCode(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    const result = await signIn("email-code", { email: sentTo, code, redirect: false });
    if (result?.error) {
      setBusy(false);
      setError(REFUSED[result.code ?? ""] ?? REFUSED.wrong);
      return;
    }
    window.location.assign(redirectTo); // a full load, so every part of the app sees the new session
  }

  async function devLogin(event: FormEvent) {
    event.preventDefault();
    await signIn("dev", { email, redirectTo });
  }

  return (
    <main className="mx-auto flex w-full max-w-sm flex-col px-5 py-12">
      <Link href="/" aria-label="BridgeDay home" className="self-start"><Logo height={48} className="h-12 w-auto" /></Link>
      <h1 className="mt-8 font-display text-3xl font-bold tracking-tight">Sign in</h1>
      <p className="mt-2 text-app-muted">New here? Signing in creates your account.</p>

      {inApp && (
        <p className="mt-4 text-sm text-app-muted">
          Signed up with Google on the website? Use the same Gmail address here and you&rsquo;ll land in the same account.
        </p>
      )}

      {showGoogle && (
        <>
          <button onClick={() => signIn("google", { redirectTo })} className={`mt-8 flex items-center justify-center gap-2.5 ${secondary}`}>
            <svg aria-hidden="true" width="20" height="20" viewBox="0 0 48 48">
              <path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3C33.7 32.7 29.2 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.4-.4-3.5z" />
              <path fill="#FF3D00" d="M6.3 14.7l6.6 4.8C14.7 15.1 19 12 24 12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 16.3 4 9.7 8.3 6.3 14.7z" />
              <path fill="#4CAF50" d="M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2C29.2 35.1 26.7 36 24 36c-5.2 0-9.6-3.3-11.3-7.9l-6.5 5C9.5 39.6 16.2 44 24 44z" />
              <path fill="#1976D2" d="M43.6 20.5H42V20H24v8h11.3c-.8 2.2-2.2 4.2-4.1 5.6l6.2 5.2C37 39.2 44 34 44 24c0-1.3-.1-2.4-.4-3.5z" />
            </svg>
            Continue with Google
          </button>
          <p className="my-6 flex items-center gap-3 text-sm text-app-muted before:h-px before:flex-1 before:bg-app-line after:h-px after:flex-1 after:bg-app-line">
            or use your email
          </p>
        </>
      )}

      {sentTo == null ? (
        <form onSubmit={sendCode} className={showGoogle ? "" : "mt-8"}>
          <label className="block font-semibold">
            Email
            <input type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} className={input} />
          </label>
          <button type="submit" disabled={busy} className={`mt-4 ${primary}`}>
            {busy ? "Sending…" : "Email me a code"}
          </button>
          <p className="mt-3 text-sm text-app-muted">We&rsquo;ll send a 6-digit code. No password to remember.</p>
        </form>
      ) : (
        <form onSubmit={checkCode} className={showGoogle ? "" : "mt-8"}>
          <p>We sent a code to <b className="font-semibold">{sentTo}</b>. It works for 10 minutes.</p>
          <label className="mt-4 block font-semibold">
            6-digit code
            <input
              inputMode="numeric"
              autoComplete="one-time-code"
              pattern="[0-9 ]{6,14}"
              maxLength={14}
              required
              autoFocus
              value={code}
              onChange={(e) => setCode(e.target.value)}
              className={`${input} tracking-[0.3em]`}
            />
          </label>
          <button type="submit" disabled={busy} className={`mt-4 ${primary}`}>
            {busy ? "Checking…" : "Sign in"}
          </button>
          <div className="mt-3 flex justify-between text-sm">
            <button type="button" onClick={() => { setSentTo(null); setError(null); }} className="text-app-muted underline">
              Use a different email
            </button>
            <button type="button" disabled={busy} onClick={() => sendCode()} className="text-app-muted underline">
              Send a new code
            </button>
          </div>
        </form>
      )}

      {error && <p role="alert" className="mt-4 text-sm text-app-danger">{error}</p>}

      {providers?.includes("dev") && (
        <form onSubmit={devLogin} className="mt-10 border-t border-app-line pt-6">
          <p className="text-sm text-app-muted">Local development only: sign in as the email above, no code.</p>
          <button type="submit" className={`mt-3 ${secondary}`}>Dev login</button>
        </form>
      )}

      <p className="mt-10 text-sm text-app-muted">
        <Link href="/privacy" className="underline">How we handle your data</Link>
      </p>
    </main>
  );
}

export default function SignInPage() {
  // useSearchParams needs a Suspense boundary so the rest of the page can be built ahead of time.
  return (
    <Suspense>
      <SignIn />
    </Suspense>
  );
}
