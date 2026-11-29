import type { FeedItem } from "@markbook/scoring";
import { formatGradeLine } from "@markbook/scoring/report";
import { longDate, plural, scoreRange } from "./format.ts";
import type { Message } from "./mailer.ts";

/** The day's grade emails to guardians. */
export const buildDigests = (items: readonly FeedItem[], date: string): Message[] => {
  const groups = new Map<string, { to: string; items: FeedItem[] }>();
  for (const item of items) {
    for (const to of item.guardianEmails) {
      const groupKey = `${to}|${item.studentId}`;
      const group = groups.get(groupKey) ?? { to, items: [] };
      group.items.push(item);
      groups.set(groupKey, group);
    }
  }
  return [...groups.values()].map(({ to, items: own }) => {
    const ids = own.map((item) => item.submissionId).sort((a, b) => a - b);
    const names = [...new Set(own.map((item) => item.studentName))].join(" and ");
    return {
      key: `digest:${to}:${ids.join(",")}`,
      to,
      subject: `New grades for ${names}, ${longDate(date)}`,
      text: [
        `${plural(own.length, "new grade")} since yesterday:`,
        "",
        ...own.map(formatGradeLine),
        "",
        `Scores: ${scoreRange(own.map((item) => item.score))}`,
      ].join("\n"),
    };
  });
};
