"use client";

import { signIn, useSession } from "next-auth/react";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import Landing from "@/components/Landing";
import ProfileForm, { ErrorNote } from "@/components/ProfileForm";
import { api, errorMessage, type Me } from "@/lib/api";
import { ensureSelf, type Profile } from "@/lib/profile";
import { takePending } from "@/lib/trial";

export default function Home() {
  const router = useRouter();
  const { status } = useSession();
  const [me, setMe] = useState<Me | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Signed in and already in a group? Go straight to the plan.
  useEffect(() => {
    if (status !== "authenticated") return;
    api
      .GET("/me")
      .then(({ data, error }) => {
        if (!data) throw error;
        if (data.groups.length) {
          router.replace("/plan");
          return;
        }
        // Came from "Try it"? Set the plan up from those answers instead of asking again.
        const pending = takePending();
        if (pending) return start(data, pending);
        setMe(data);
      })
      .catch((err) => setError(errorMessage(err)));
  }, [status, router]); // eslint-disable-line react-hooks/exhaustive-deps -- start() only reads its arguments

  async function start(me: Me, profile: Profile) {
    // Two steps: you (with your holidays), then a group of one you can invite people to.
    const personId = await ensureSelf(me, profile);
    const group = await api.POST("/groups", {
      body: { name: `${profile.name}'s plan`, person_ids: [personId] },
    });
    if (!group.data) throw group.error;
    router.push("/plan");
  }

  // Signed out: the full home page. Signed in: the narrow setup form below.
  if (status === "unauthenticated") return <Landing onSignIn={() => signIn()} onTry={() => router.push("/try")} />;

  return (
    <main className="mx-auto w-full max-w-md px-4 py-12">
      <h1 className="text-3xl font-semibold tracking-tight">BridgeDay</h1>
      <p className="mt-2 text-app-muted">
        Find the most days off for the fewest PTO days.
      </p>

      {error ? (
        <div className="mt-8"><ErrorNote>{error}</ErrorNote></div>
      ) : !me ? (
        <p className="mt-8 text-app-muted">Loading…</p>
      ) : (
        <ProfileForm
          initialName={me.name}
          submitLabel="Find my best breaks"
          savingLabel="Setting up…"
          onSubmit={(profile) => start(me, profile)}
        />
      )}
    </main>
  );
}
