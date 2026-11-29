const PERIOD = /^\d{4}-(0[1-9]|1[0-2])$/;

export interface DayRange {
  from: string;
  to: string;
}

/** The first and the last day of a billing period ("2026-03"). */
export const monthRange = (period: string): DayRange => {
  if (!PERIOD.test(period)) {
    throw new RangeError(`expected a period in YYYY-MM form, got "${period}"`);
  }
  const [year, month] = period.split("-").map(Number) as [number, number];
  const lastDay = new Date(Date.UTC(year, month, 0)).getUTCDate();
  return { from: `${period}-01`, to: `${period}-${String(lastDay).padStart(2, "0")}` };
};

/** The calendar month before `now`, in UTC. */
export const previousPeriod = (now: Date): string =>
  new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth() - 1, 1)).toISOString().slice(0, 7);

export const periodLabel = (period: string): string =>
  new Intl.DateTimeFormat("en-US", { month: "long", year: "numeric", timeZone: "UTC" }).format(new Date(`${period}-01T00:00:00Z`));
