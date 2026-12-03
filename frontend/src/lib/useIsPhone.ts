import { useSyncExternalStore } from "react";

const PHONE = "(max-width: 47.99rem)"; // Tailwind's md breakpoint (48rem), minus a hair
const WIDE = "(min-width: 64rem)"; // Tailwind's lg breakpoint

/** True while the media query matches; false while rendering on the server. */
function useMedia(query: string): boolean {
  return useSyncExternalStore(
    (notify) => {
      const list = window.matchMedia(query);
      list.addEventListener("change", notify);
      return () => list.removeEventListener("change", notify);
    },
    () => window.matchMedia(query).matches,
    () => false,
  );
}

/**
 * True on phone-width screens. Used where something must exist on only one layout:
 * a modal that is merely hidden by CSS would still block the page behind it.
 */
export function useIsPhone(): boolean {
  return useMedia(PHONE);
}

/** True at Tailwind's lg width and up, where layouts switch to their laptop arrangement. */
export function useIsWide(): boolean {
  return useMedia(WIDE);
}
