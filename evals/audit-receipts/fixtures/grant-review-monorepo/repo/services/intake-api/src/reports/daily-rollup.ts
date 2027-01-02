export interface DailySubmissionBucket {
  day: string;
  count: number;
  totalRequestedCents: number;
}

export function buildDailySubmissionRollup(
  rows: ReadonlyArray<{ submittedAt: string; requestedAmountCents: number }>,
): DailySubmissionBucket[] {
  const buckets = new Map<string, DailySubmissionBucket>();

  for (const row of rows) {
    const dt = new Date(row.submittedAt);
    if (Number.isNaN(dt.getTime())) {
      continue;
    }
    const year = dt.getFullYear();
    const month = String(dt.getMonth() + 1).padStart(2, "0");
    const day = String(dt.getDate()).padStart(2, "0");
    const key = `${year}-${month}-${day}`;

    const existing = buckets.get(key);
    if (existing) {
      existing.count += 1;
      existing.totalRequestedCents += row.requestedAmountCents;
    } else {
      buckets.set(key, {
        day: key,
        count: 1,
        totalRequestedCents: row.requestedAmountCents,
      });
    }
  }

  return Array.from(buckets.values()).sort((a, b) => a.day.localeCompare(b.day));
}
