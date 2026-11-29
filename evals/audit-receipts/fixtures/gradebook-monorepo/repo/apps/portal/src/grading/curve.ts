/**
 * Moves a set of percentages so their mean is `target`, keeping each within 0 to 100.
 * Teachers use it when an assessment turned out harder than planned.
 */
export const curveToMean = (percents: readonly number[], target: number): number[] => {
  if (percents.length === 0) {
    return [];
  }
  const current = percents.reduce((total, value) => total + value, 0) / percents.length;
  const shift = target - current;
  return percents.map((value) => Math.min(100, Math.max(0, value + shift)));
};
