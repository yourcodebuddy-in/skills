import type { GradebookRow } from "./gradebook.ts";
import type { ClassStats } from "./types.ts";

export const mean = (values: readonly number[]): number | null => {
  if (values.length === 0) {
    return null;
  }
  let total = 0;
  for (const value of values) {
    total += value;
  }
  return total / values.length;
};

export const median = (values: readonly number[]): number | null => {
  if (values.length === 0) {
    return null;
  }
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  if (sorted.length % 2 === 1) {
    return sorted[middle]!;
  }
  return (sorted[middle - 1]! + sorted[middle]!) / 2;
};

export const classStats = (values: readonly number[]): ClassStats => ({
  count: values.length,
  mean: mean(values),
  median: median(values),
  high: values.length === 0 ? null : Math.max(...values),
  low: values.length === 0 ? null : Math.min(...values),
});

/** The averages of the rows that have one. */
export const rowAverages = (rows: readonly GradebookRow[]): number[] =>
  rows.flatMap((row) => (row.average === null ? [] : [row.average]));
