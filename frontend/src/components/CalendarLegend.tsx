/**
 * The mockup's calendar legend: small squares, in the same order everywhere.
 * `schedules` adds the school, busy and note marks, for plans that have them.
 */
export default function CalendarLegend({ schedules = false }: { schedules?: boolean }) {
  const swatch = "inline-block h-2.5 w-2.5 rounded-[3px]";
  return (
    <p className="mt-4 flex flex-wrap gap-x-3 gap-y-2 text-xs text-app-muted">
      <span className="inline-flex items-center gap-1"><i className={`${swatch} bg-app-strong`} />Your PTO</span>
      <span className="inline-flex items-center gap-1"><i className={`${swatch} bg-app-accent`} />Trip</span>
      <span className="inline-flex items-center gap-1"><i className={`${swatch} bg-app-soft`} />Good pick</span>
      <span className="inline-flex items-center gap-1"><i className={`${swatch} rounded-full bg-app-holiday`} />Holiday</span>
      {schedules && (
        <>
          <span className="inline-flex items-center gap-1"><i className="inline-block h-1 w-2.5 rounded-sm bg-app-school" />No school</span>
          <span className="inline-flex items-center gap-1"><i className="inline-block h-1 w-2.5 rounded-sm bg-app-busy" />Busy</span>
          <span className="inline-flex items-center gap-1"><i className="inline-block h-[7px] w-[7px] rounded-full border border-app-note" />Half day / note</span>
        </>
      )}
    </p>
  );
}
