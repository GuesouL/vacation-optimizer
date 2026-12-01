"use client";

import { signOut } from "next-auth/react";
import { useState } from "react";

import { api, apiToken, errorMessage } from "@/lib/api";
import { card } from "@/components/ui";

/**
 * Settings: delete your account for good.
 *
 * Two steps on purpose, like a shop lift that needs both buttons held: the first tap
 * only opens the warning, and the real delete stays locked until you type "delete".
 * After the server says it's gone, this browser forgets everything too (the cached
 * API token and the plan ids kept in localStorage), then signs out.
 */
export default function DeleteAccount() {
  const [open, setOpen] = useState(false);
  const [typed, setTyped] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const ready = typed.trim().toLowerCase() === "delete";

  async function remove() {
    setBusy(true);
    setError(null);
    const { error } = await api.DELETE("/me");
    if (error) {
      setBusy(false);
      setError(errorMessage(error));
      return;
    }
    apiToken.clear();
    try {
      for (const key of Object.keys(localStorage)) if (key.startsWith("vo.")) localStorage.removeItem(key);
    } catch {
      // Private mode or blocked storage: nothing was saved there anyway.
    }
    signOut({ redirectTo: "/" });
  }

  if (!open) {
    return (
      <button
        onClick={() => setOpen(true)}
        className="mt-3 w-full rounded-lg px-4 py-2.5 text-sm font-medium text-app-danger underline"
      >
        Delete my account
      </button>
    );
  }

  return (
    <div className={`mt-6 ${card}`} role="region" aria-label="Delete account">
      <h2 className="font-bold text-app-danger">Delete your account?</h2>
      <p className="mt-2 text-sm">
        This deletes you, the people only you added, their PTO and trips, and your private calendars.
        It can&rsquo;t be undone.
      </p>
      <p className="mt-2 text-sm text-app-muted">
        Plans you share keep going for the others: a group you made moves to another member, and anyone
        with their own login keeps their own details.
      </p>
      <label className="mt-4 block text-sm">
        Type <b>delete</b> to confirm
        <input
          value={typed}
          onChange={(e) => setTyped(e.target.value)}
          autoComplete="off"
          className="mt-1 block w-full rounded-lg border border-app-line bg-app-surface px-3 py-2"
        />
      </label>
      {error && <p role="alert" className="mt-2 text-sm text-app-danger">{error}</p>}
      <div className="mt-4 flex gap-3">
        <button
          onClick={() => { setOpen(false); setTyped(""); setError(null); }}
          className="flex-1 rounded-lg border border-app-line bg-app-surface px-4 py-2.5 font-medium"
        >
          Cancel
        </button>
        <button
          onClick={remove}
          disabled={!ready || busy}
          className="flex-1 rounded-lg bg-app-danger px-4 py-2.5 font-medium text-white disabled:opacity-40"
        >
          {busy ? "Deleting…" : "Delete forever"}
        </button>
      </div>
    </div>
  );
}
