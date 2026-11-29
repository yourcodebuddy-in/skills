import { addDays } from "./dates.ts";
import { HOLD_SHELF_DAYS } from "./policy.ts";
import type { CalendarDate, Hold } from "./types.ts";

/** Earlier holds first; holds placed in the same instant go by id. */
export const compareQueue = (a: Hold, b: Hold): number => {
  if (a.placedAt !== b.placedAt) {
    return a.placedAt < b.placedAt ? -1 : 1;
  }
  return a.id - b.id;
};

const isAhead = (other: Hold, hold: Hold): boolean =>
  other.status === "waiting" && other.titleId === hold.titleId && compareQueue(other, hold) < 0;

/** Each waiting hold's place in its title's queue, starting at 1. */
export const queuePositions = (holds: readonly Hold[]): Map<number, number> => {
  const positions = new Map<number, number>();
  for (const hold of holds) {
    if (hold.status !== "waiting") {
      continue;
    }
    const ahead = holds.filter((other) => isAhead(other, hold));
    positions.set(hold.id, ahead.length + 1);
  }
  return positions;
};

export const nextInQueue = (holds: readonly Hold[], titleId: number): Hold | undefined =>
  holds.filter((hold) => hold.status === "waiting" && hold.titleId === titleId).sort(compareQueue)[0];

/** The hold once its item is on the pickup shelf. */
export const readyHold = (hold: Hold, readyOn: CalendarDate): Hold => ({
  ...hold,
  status: "ready",
  readyOn,
  pickupBy: addDays(readyOn, HOLD_SHELF_DAYS),
});

export const isPastPickup = (hold: Hold, today: CalendarDate): boolean =>
  hold.status === "ready" && hold.pickupBy !== null && hold.pickupBy < today;
