const ISO_DAY = /^\d{4}-\d{2}-\d{2}$/;
const DAY_MS = 86_400_000;
const DAYS_PER_WEEK = 7;

export const isValidDay = (day: string): boolean => {
  if (!ISO_DAY.test(day)) {
    return false;
  }
  const date = new Date(`${day}T00:00:00Z`);
  return !Number.isNaN(date.getTime()) && date.toISOString().startsWith(day);
};

export const parseDay = (day: string): Date => {
  if (!isValidDay(day)) {
    throw new RangeError(`expected a day in YYYY-MM-DD form, got "${day}"`);
  }
  return new Date(`${day}T00:00:00Z`);
};

export const formatDay = (date: Date): string => date.toISOString().slice(0, 10);

export const addDays = (day: string, days: number): string =>
  formatDay(new Date(parseDay(day).getTime() + days * DAY_MS));

/** The Monday that starts the week holding `day`. */
export const startOfWeek = (day: string): string => {
  const offset = parseDay(day).getUTCDay() - 1;
  return addDays(day, -offset);
};

/** The seven days of the week that starts on `weekStart`. */
export const weekDays = (weekStart: string): string[] =>
  Array.from({ length: DAYS_PER_WEEK }, (_, index) => addDays(weekStart, index));
