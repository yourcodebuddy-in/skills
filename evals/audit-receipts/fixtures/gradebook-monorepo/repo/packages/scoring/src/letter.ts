export type Band = {
  letter: string;
  min: number;
};

/** The default scale, highest band first. */
export const DEFAULT_SCALE: readonly Band[] = [
  { letter: "A", min: 90 },
  { letter: "B", min: 80 },
  { letter: "C", min: 70 },
  { letter: "D", min: 60 },
  { letter: "F", min: 0 },
];

/** The letter for a percentage on a scale given highest band first. */
export const letterGrade = (percent: number, scale: readonly Band[] = DEFAULT_SCALE): string => {
  if (!Number.isFinite(percent)) {
    throw new RangeError(`letterGrade needs a finite percentage, got ${percent}`);
  }
  if (scale.length === 0) {
    throw new RangeError("letterGrade needs a scale with at least one band");
  }
  const whole = Math.trunc(percent);
  const band = scale.find((candidate) => whole >= candidate.min);
  return (band ?? scale[scale.length - 1]!).letter;
};
