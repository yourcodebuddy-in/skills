import type { RoundingOptions } from "./types.ts";

export const DEFAULT_ROUNDING: Required<RoundingOptions> = {
  increment: 15,
  mode: "up",
};

export const MAX_ENTRY_MINUTES = 24 * 60;

export const MAX_DESCRIPTION_LENGTH = 500;
