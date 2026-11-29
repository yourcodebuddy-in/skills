const CLOCK = /^(\d{1,2}):([0-5]\d)$/;
const DECIMAL_HOURS = /^\d{1,2}(?:\.\d{1,2})?$/;
const UNITS = /^(?:(\d{1,2})\s*h)?\s*(?:(\d{1,4})\s*m)?$/;

const MINUTES_PER_HOUR = 60;

/**
 * Reads a duration the way people type it: "1:30", "1.5" (hours) or "1h 30m".
 * Returns whole minutes, or null when the text isn't a duration.
 */
export const parseDuration = (text: string): number | null => {
  const value = text.trim().toLowerCase();
  if (value === "") {
    return null;
  }
  const clock = CLOCK.exec(value);
  if (clock) {
    return Number(clock[1]) * MINUTES_PER_HOUR + Number(clock[2]);
  }
  if (DECIMAL_HOURS.test(value)) {
    return Math.round(Number(value) * MINUTES_PER_HOUR);
  }
  const units = UNITS.exec(value);
  if (units && (units[1] !== undefined || units[2] !== undefined)) {
    return Number(units[1] ?? 0) * MINUTES_PER_HOUR + Number(units[2] ?? 0);
  }
  return null;
};

/** Formats minutes as h:mm, for example 90 as "1:30". */
export const formatDuration = (minutes: number): string => {
  const hours = Math.floor(minutes / MINUTES_PER_HOUR);
  const rest = minutes % MINUTES_PER_HOUR;
  return `${hours}:${String(rest).padStart(2, "0")}`;
};
