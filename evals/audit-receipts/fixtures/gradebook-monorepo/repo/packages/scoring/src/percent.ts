/** Points as a percentage of the maximum, unrounded. Zero when the maximum is zero. */
export const percentOf = (points: number, maxPoints: number): number => {
  if (maxPoints <= 0) {
    return 0;
  }
  return (points / maxPoints) * 100;
};

/** A percentage rounded to one decimal place, for display. */
export const displayPercent = (percent: number): string => `${Math.round(percent * 10) / 10}%`;
