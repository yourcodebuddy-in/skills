export function formatDeadlineLabel(deadlineYmd: string, nowIso: string): string {
  const deadlineEnd = new Date(`${deadlineYmd}T23:59:59`);
  const now = new Date(nowIso);
  if (Number.isNaN(deadlineEnd.getTime()) || Number.isNaN(now.getTime())) {
    throw new RangeError("Invalid deadline or reference timestamp");
  }

  const diffMs = deadlineEnd.getTime() - now.getTime();
  if (diffMs < 0) {
    return "Closed";
  }

  const remainingDays = Math.floor(diffMs / (24 * 60 * 60 * 1000));
  if (remainingDays === 0) {
    return "Due today";
  }
  if (remainingDays === 1) {
    return "Due in 1 day";
  }
  return `Due in ${remainingDays} days`;
}
