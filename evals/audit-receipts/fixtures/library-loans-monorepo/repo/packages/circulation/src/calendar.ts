import { addDays, weekday } from "./dates.ts";
import type { CalendarDate } from "./types.ts";

/** When a branch is open: weekdays it is always closed (0 is Sunday), and one-off closures. */
export type BranchCalendar = {
  closedWeekdays: readonly number[];
  closures: readonly CalendarDate[];
};

export const ALWAYS_OPEN: BranchCalendar = { closedWeekdays: [], closures: [] };

export const isOpen = (date: CalendarDate, calendar: BranchCalendar): boolean =>
  !(calendar.closedWeekdays.includes(weekday(date)) || calendar.closures.includes(date));

/** The date itself if the branch is open then, otherwise the next day it is. */
export const nextOpenDay = (date: CalendarDate, calendar: BranchCalendar): CalendarDate => {
  let day = date;
  for (let guard = 0; guard < 366; guard += 1) {
    if (isOpen(day, calendar)) {
      return day;
    }
    day = addDays(day, 1);
  }
  throw new RangeError("branch calendar has no open day in the next year");
};

/** Open days after `from`, up to and including `to`. */
export const openDaysBetween = (from: CalendarDate, to: CalendarDate, calendar: BranchCalendar): number => {
  let count = 0;
  for (let day = addDays(from, 1); day <= to; day = addDays(day, 1)) {
    if (isOpen(day, calendar)) {
      count += 1;
    }
  }
  return count;
};
