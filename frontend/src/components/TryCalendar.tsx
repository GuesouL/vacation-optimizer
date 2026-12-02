"use client";

import { useState } from "react";

import CalendarLegend from "@/components/CalendarLegend";
import { MonthGrid } from "@/components/YearCalendar";
import { type ISODate, next12Months } from "@/lib/dates";

const MONTH = new Intl.DateTimeFormat("en-US", { month: "long", year: "numeric", timeZone: "UTC" });
const label = ({ year, month }: { year: number; month: number }) => MONTH.format(Date.UTC(year, month - 1, 1));

type Range = { start: ISODate; end: ISODate };

/**
 * The Try page's calendar, laptops only: two months side by side, drawn with the same
 * month grid and colors as a signed-in plan's Calendar tab, so a visitor sees how their
 * breaks will look before signing in. Every good pick is tinted; the break tapped in the
 * list is drawn like a trip (PTO days periwinkle, the rest marigold) and the calendar
 * jumps to its month.
 */
export default function TryCalendar(props: {
  start: ISODate; // today
  holidays: Map<ISODate, string>;
  workWeek: number[];
  picks: Range[];
  selected: Range | null;
}) {
  const months = next12Months(props.start);
  const last = months.length - 2; // the first month that still has one after it
  const monthOf = (day: ISODate | undefined) => {
    if (!day) return 0;
    const i = months.findIndex((m) => `${m.year}-${String(m.month).padStart(2, "0")}` === day.slice(0, 7));
    return Math.min(Math.max(i, 0), last);
  };

  // Open on the best pick's month. When a new break is tapped, jump to its month;
  // the arrows still move freely after that. (Adjusting state during render, React's
  // documented alternative to an effect for "reset when a prop changes".)
  const [offset, setOffset] = useState(() => monthOf(props.picks[0]?.start));
  const [shownFor, setShownFor] = useState(props.selected);
  if (props.selected !== shownFor) {
    setShownFor(props.selected);
    if (props.selected) setOffset(monthOf(props.selected.start));
  }

  const shown = months.slice(offset, offset + 2);
  const arrow = "px-2 text-xl text-app-muted disabled:opacity-40";

  return (
    <section aria-label="Calendar preview" className="rounded-2xl border border-app-line bg-app-surface p-5">
      <div className="grid grid-cols-2 gap-6">
        {shown.map((m, i) => (
          <div key={`${m.year}-${m.month}`}>
            <div className="mb-2 flex h-8 items-center justify-between">
              {i === 0 ? (
                <button onClick={() => setOffset((o) => o - 1)} disabled={offset === 0} aria-label="Earlier" className={arrow}>‹</button>
              ) : (
                <span />
              )}
              <h2 aria-live={i === 0 ? "polite" : undefined} className="font-display text-base font-bold">{label(m)}</h2>
              {i === shown.length - 1 ? (
                <button onClick={() => setOffset((o) => o + 1)} disabled={offset >= last} aria-label="Later" className={arrow}>›</button>
              ) : (
                <span />
              )}
            </div>
            <MonthGrid
              large
              heading={false}
              year={m.year}
              month={m.month}
              start={props.start}
              holidays={props.holidays}
              workWeek={props.workWeek}
              selected={props.selected}
              picks={props.picks}
            />
          </div>
        ))}
      </div>
      <CalendarLegend />
      <p className="mt-3 text-sm text-app-muted">
        {props.selected ? "This is how a break looks once you plan it." : "Tap a break on the left to see it here."}
      </p>
    </section>
  );
}
