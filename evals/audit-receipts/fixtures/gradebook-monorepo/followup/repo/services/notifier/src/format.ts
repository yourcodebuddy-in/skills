/** "72%–95%", or "88%" when every score is the same. */
export const scoreRange = (scores: readonly number[]): string => {
  if (scores.length === 0) {
    return "";
  }
  const sorted = [...scores].sort((a, b) => a - b);
  const low = Math.round(sorted[0]!);
  const high = Math.round(sorted[sorted.length - 1]!);
  return low === high ? `${low}%` : `${low}%–${high}%`;
};

export const plural = (count: number, word: string): string => `${count} ${word}${count === 1 ? "" : "s"}`;

/** "Tuesday 10 March" */
export const longDate = (isoDate: string): string =>
  new Date(`${isoDate}T12:00:00Z`).toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" });
