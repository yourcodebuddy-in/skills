import type { CalendarDate } from "./types.ts";

const DATE_FORMAT = new Intl.DateTimeFormat("en-US", {
  timeZone: "UTC",
  weekday: "short",
  month: "short",
  day: "numeric",
});

/** 1234 → "$12.34" */
export const formatCents = (cents: number): string => {
  const sign = cents < 0 ? "-" : "";
  const abs = Math.abs(cents);
  return `${sign}$${Math.floor(abs / 100)}.${String(abs % 100).padStart(2, "0")}`;
};

/** "2026-03-10" → "Tue, Mar 10" */
export const formatDate = (date: CalendarDate): string => DATE_FORMAT.format(new Date(`${date}T00:00:00Z`));
