import type { Group } from "./api";

type Member = Group["people"][number];

/** The grey line under a name on the People tab: who they are, and their PTO if we know it. */
export function personLine(p: Member, selfId: number | null | undefined): string {
  const role =
    p.id === selfId ? "You"
    : p.kind === "CHILD" ? "Kid"
    : p.kind === "GUEST" ? "Guest"
    : p.mine ? "Adult you manage"
    : "Joined from an invite";
  if (p.kind !== "ADULT" || p.pto_left == null) return role;
  const left = `${p.pto_left} PTO ${p.pto_left === 1 ? "day" : "days"} left`;
  return `${role} · ${p.pto_balance != null ? `${p.pto_left} of ${p.pto_balance} PTO days left` : left}`;
}

/**
 * What to say when no break fits the group. When the search names who can't take any
 * break even alone (usually a kid whose school calendar has no dates yet), say who and
 * what to fix, instead of a bare "nothing fits" that leaves you guessing.
 */
export function nothingFits(blockedBy: string[] | undefined, fallback: string, canEdit = true): string {
  if (!blockedBy?.length) return fallback;
  const names =
    blockedBy.length === 1 ? blockedBy[0] : `${blockedBy.slice(0, -1).join(", ")} and ${blockedBy[blockedBy.length - 1]}`;
  const has = blockedBy.length === 1 ? "has" : "have";
  const why = `No break fits everyone because ${names} ${has} no days off in the next 12 months.`;
  // A read-only shared view can't edit anything, so only the plan itself says how to fix it.
  return canEdit ? `${why} If a school calendar has no dates yet, add them on the People tab.` : why;
}
