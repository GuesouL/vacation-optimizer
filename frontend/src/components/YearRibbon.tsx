"use client";

import { monthFill } from "@/lib/calendar";
import type { ISODate } from "@/lib/dates";

const MONTH = new Intl.DateTimeFormat("en-US", { month: "long", year: "numeric", timeZone: "UTC" });
const LETTER = new Intl.DateTimeFormat("en-US", { month: "narrow", timeZone: "UTC" });
const label = ({ year, month }: { year: number; month: number }) => MONTH.format(Date.UTC(year, month - 1, 1));

/**
 * The year ribbon: twelve bars, one per month. Marigold where a trip falls, pale gold
 * with a marigold base where a good pick starts. The month(s) on screen get a ring and a
 * bold letter; tap a bar to jump there. Used by a plan's Calendar tab and the Try page.
 */
export default function YearRibbon(props: {
  months: { year: number; month: number }[];
  offset: number; // the first month on screen
  span?: number; // how many months are on screen from there (Try page laptops show two)
  onJump: (offset: number) => void;
  saved: { start_date: ISODate; end_date: ISODate }[];
  picks: { start: ISODate; end: ISODate }[];
}) {
  const span = props.span ?? 1;
  return (
    <div className="grid grid-cols-12 gap-[3px]" role="group" aria-label="Jump to a month">
      {props.months.map((m, i) => {
        const fill = monthFill(m.year, m.month, props.saved, props.picks);
        const on = i >= props.offset && i < props.offset + span;
        return (
          <button
            key={`${m.year}-${m.month}`}
            onClick={() => props.onJump(i)}
            aria-label={`${label(m)}${fill === "trip" ? ": trip" : fill === "pick" ? ": good pick" : ""}`}
            aria-current={on ? "true" : undefined}
            className={`grid justify-items-center gap-[3px] text-[0.7rem] ${on ? "font-bold text-foreground" : "text-app-muted"}`}
          >
            <i
              className={`block h-[34px] w-full rounded-[5px] ${
                fill === "trip"
                  ? "bg-app-accent"
                  : fill === "pick"
                    ? "bg-app-soft shadow-[inset_0_-4px_0_var(--app-accent)]"
                    : "bg-app-tile"
              } ${on ? "ring-2 ring-foreground" : ""}`}
            />
            {LETTER.format(Date.UTC(m.year, m.month - 1, 1))}
          </button>
        );
      })}
    </div>
  );
}
