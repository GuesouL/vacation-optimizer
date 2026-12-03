"use client";

import { useEffect, useRef, useState } from "react";

import CalendarLegend from "@/components/CalendarLegend";
import { MonthGrid } from "@/components/YearCalendar";
import YearRibbon from "@/components/YearRibbon";
import { type ISODate, next12Months } from "@/lib/dates";
import { useIsWide } from "@/lib/useIsPhone";

const MONTH = new Intl.DateTimeFormat("en-US", { month: "long", year: "numeric", timeZone: "UTC" });
const label = ({ year, month }: { year: number; month: number }) => MONTH.format(Date.UTC(year, month - 1, 1));

type Range = { start: ISODate; end: ISODate };

/**
 * The Try page's calendar, drawn with the same year ribbon, month grid and colors as a
 * signed-in plan's Calendar tab, so a visitor sees how their breaks will look before
 * signing in. The ribbon shows the whole year at a glance; tap a bar to jump to that
 * month. Laptops show two months under it, phones one (like the Calendar tab on a phone).
 * Every good pick is tinted; the break tapped in the list is drawn like a trip (PTO days
 * periwinkle, the rest marigold) and the calendar jumps to its month.
 */
export default function TryCalendar(props: {
  start: ISODate; // today
  holidays: Map<ISODate, string>;
  workWeek: number[];
  picks: Range[];
  selected: Range | null;
}) {
  const wide = useIsWide();
  const perView = wide ? 2 : 1;
  const months = next12Months(props.start);
  const last = months.length - perView; // the furthest the window can move and stay full
  const monthOf = (day: ISODate | undefined) => {
    if (!day) return 0;
    const i = months.findIndex((m) => `${m.year}-${String(m.month).padStart(2, "0")}` === day.slice(0, 7));
    return Math.max(i, 0);
  };

  // Open on the best pick's month. When a new break is tapped, jump to its month;
  // the arrows and ribbon still move freely after that. (Adjusting state during render,
  // React's documented alternative to an effect for "reset when a prop changes".)
  const [wanted, setWanted] = useState(() => monthOf(props.picks[0]?.start));
  const [shownFor, setShownFor] = useState(props.selected);
  if (props.selected !== shownFor) {
    setShownFor(props.selected);
    if (props.selected) setWanted(monthOf(props.selected.start));
  }
  // Clamped here rather than when stored, so turning a laptop window into a phone-width
  // one (or back) never leaves a half-empty view.
  const offset = Math.min(wanted, last);

  // Phones stack the calendar above the list, so a tapped break would change something
  // off screen. Bring the calendar into view; "nearest" does nothing when it's already
  // visible, as it always is beside the list on laptops.
  const box = useRef<HTMLElement>(null);
  useEffect(() => {
    if (!props.selected) return;
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    box.current?.scrollIntoView({ block: "nearest", behavior: still ? "auto" : "smooth" });
  }, [props.selected]);

  const shown = months.slice(offset, offset + perView);
  // The tapped break counts as a trip on the ribbon too, matching how the grid draws it.
  const trip = props.selected ? [{ start_date: props.selected.start, end_date: props.selected.end }] : [];
  const arrow = "px-2 text-xl text-app-muted disabled:opacity-40";

  return (
    <section ref={box} aria-label="Calendar preview" className="scroll-mt-4 rounded-2xl border border-app-line bg-app-surface p-4 lg:p-5">
      <YearRibbon months={months} offset={offset} span={perView} onJump={setWanted} saved={trip} picks={props.picks} />
      <div className={`mt-4 grid gap-6 ${perView === 2 ? "grid-cols-2" : "grid-cols-1"}`}>
        {shown.map((m, i) => (
          <div key={`${m.year}-${m.month}`}>
            <div className="mb-2 flex h-8 items-center justify-between">
              {i === 0 ? (
                <button onClick={() => setWanted(offset - 1)} disabled={offset === 0} aria-label="Earlier" className={arrow}>‹</button>
              ) : (
                <span />
              )}
              <h2 aria-live={i === 0 ? "polite" : undefined} className="font-display text-base font-bold">{label(m)}</h2>
              {i === shown.length - 1 ? (
                <button onClick={() => setWanted(offset + 1)} disabled={offset >= last} aria-label="Later" className={arrow}>›</button>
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
        {props.selected
          ? "This is how a break looks once you plan it."
          : `Tap a break ${wide ? "on the left" : "below"} to see it here, or a month above to jump to it.`}
      </p>
    </section>
  );
}
