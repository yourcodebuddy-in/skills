import { DEFAULT_ROUNDING } from "./defaults.ts";
import type { RoundingOptions } from "./types.ts";

export const roundMinutes = (minutes: number, options: RoundingOptions = {}): number => {
  const increment = options.increment ?? DEFAULT_ROUNDING.increment;
  const mode = options.mode ?? DEFAULT_ROUNDING.mode;
  if (!Number.isInteger(increment) || increment < 1) {
    throw new RangeError(`increment must be a whole number of minutes, got ${increment}`);
  }
  if (increment === 1) {
    return minutes;
  }
  const steps = minutes / increment;
  if (mode === "up") {
    return Math.ceil(steps) * increment;
  }
  if (mode === "down") {
    return Math.floor(steps) * increment;
  }
  return Math.round(steps) * increment;
};
