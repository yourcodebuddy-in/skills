export function formatCycleDate(isoTimestamp: string): string {
  const date = new Date(isoTimestamp);
  if (Number.isNaN(date.getTime())) {
    throw new RangeError(`Invalid ISO timestamp: ${isoTimestamp}`);
  }
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

export function isWithinCycleWindow(
  submittedAt: string,
  opensAt: string,
  closesAt: string,
): boolean {
  const submittedMs = Date.parse(submittedAt);
  const opensMs = Date.parse(opensAt);
  const closesMs = Date.parse(closesAt);
  if (Number.isNaN(submittedMs) || Number.isNaN(opensMs) || Number.isNaN(closesMs)) {
    throw new RangeError("Cycle window timestamps must be valid ISO-8601 strings");
  }
  return submittedMs >= opensMs && submittedMs <= closesMs;
}
