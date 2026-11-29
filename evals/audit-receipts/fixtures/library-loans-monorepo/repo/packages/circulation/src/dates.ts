import type { CalendarDate } from "./types.ts";

const DAY_MS = 86_400_000;
const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;

// The calendar date at an instant in a library's time zone. "en-CA" formats as YYYY-MM-DD.
export const localDate = (instant: Date, timeZone: string): CalendarDate =>
  new Intl.DateTimeFormat("en-CA", { timeZone, year: "numeric", month: "2-digit", day: "2-digit" }).format(instant);

export const isCalendarDate = (value: string): boolean =>
  ISO_DATE.test(value) && !Number.isNaN(Date.parse(`${value}T00:00:00Z`));

const toUtcMidnight = (date: CalendarDate): number => {
  if (!isCalendarDate(date)) {
    throw new RangeError(`expected a date as YYYY-MM-DD, got "${date}"`);
  }
  return Date.parse(`${date}T00:00:00Z`);
};

export const addDays = (date: CalendarDate, days: number): CalendarDate =>
  new Date(toUtcMidnight(date) + days * DAY_MS).toISOString().slice(0, 10);

/** Whole days from `from` to `to`; negative when `to` is earlier. */
export const daysBetween = (from: CalendarDate, to: CalendarDate): number =>
  Math.round((toUtcMidnight(to) - toUtcMidnight(from)) / DAY_MS);

/** 0 is Sunday, as in Date#getUTCDay. */
export const weekday = (date: CalendarDate): number => new Date(toUtcMidnight(date)).getUTCDay();
