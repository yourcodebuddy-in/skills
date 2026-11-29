import { amountCents } from "./money.ts";
import { roundMinutes } from "./rounding.ts";
import type { ApprovedEntry, InvoiceLine, RoundingOptions } from "./types.ts";

interface Group {
  first: ApprovedEntry;
  minutes: number;
}

/**
 * Turns approved entries into invoice lines: one line per day and project, with the
 * day's minutes for that project added up first and rounded once.
 */
export const billableLines = (entries: ApprovedEntry[], rounding: RoundingOptions = {}): InvoiceLine[] => {
  const groups = new Map<string, Group>();
  for (const entry of entries) {
    if (!entry.billable) {
      continue;
    }
    const key = `${entry.date}|${entry.projectId}`;
    const group = groups.get(key);
    if (group) {
      group.minutes += entry.minutes;
    } else {
      groups.set(key, { first: entry, minutes: entry.minutes });
    }
  }
  const lines: InvoiceLine[] = [];
  for (const { first, minutes } of groups.values()) {
    const rounded = roundMinutes(minutes, rounding);
    lines.push({
      date: first.date,
      projectId: first.projectId,
      projectName: first.projectName,
      minutes: rounded,
      hourlyRateCents: first.hourlyRateCents,
      amountCents: amountCents(rounded, first.hourlyRateCents),
    });
  }
  return lines.sort((a, b) => a.date.localeCompare(b.date) || a.projectId - b.projectId);
};

export const totalCents = (lines: InvoiceLine[]): number =>
  lines.reduce((sum, line) => sum + line.amountCents, 0);
