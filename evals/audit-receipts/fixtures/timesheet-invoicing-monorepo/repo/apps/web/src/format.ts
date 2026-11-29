import { formatDuration } from "@quarterhour/timecalc";

const MINUTES_PER_HOUR = 60;

export const formatHours = (minutes: number): string => formatDuration(minutes);

export const amountForMinutes = (minutes: number, hourlyRateCents: number): number =>
  Math.floor((minutes / MINUTES_PER_HOUR) * hourlyRateCents);

export const formatMoney = (cents: number): string =>
  `$${(cents / 100).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;

const WEEKDAY = new Intl.DateTimeFormat("en-US", { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" });

export const formatDayLabel = (day: string): string => WEEKDAY.format(new Date(`${day}T00:00:00Z`));
