import type { FeedItem } from "@markbook/scoring";
import { describeScore } from "@markbook/scoring/report";
import type { Message } from "./mailer.ts";

/** One message to each guardian of a student whose grade is under the pass mark. */
export const alertsFor = (items: readonly FeedItem[], passMark: number): Message[] =>
  items
    .filter((item) => item.score < passMark)
    .flatMap((item) =>
      item.guardianEmails.map((to) => ({
        key: `alert:${item.submissionId}:${item.gradedAt}:${to}`,
        to,
        subject: `${item.studentName}: ${item.assignmentTitle} is below the pass mark`,
        text: [
          `${item.studentName} scored ${describeScore(item.score)} on ${item.assignmentTitle} in ${item.className}.`,
          `The pass mark is ${passMark}%. Their teacher can tell you how to catch up.`,
        ].join("\n"),
      })),
    );
