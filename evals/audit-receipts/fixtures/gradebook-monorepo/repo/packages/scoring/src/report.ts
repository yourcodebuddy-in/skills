import { letterGrade } from "./letter.ts";
import type { FeedItem } from "./types.ts";

/** "92% (A)" */
export const describeScore = (score: number): string => `${Math.round(score)}% (${letterGrade(score)})`;

/** One line of a grade email: "Maya Chen, Biology: Cell quiz 92% (A)". */
export const formatGradeLine = (item: FeedItem): string =>
  `${item.studentName}, ${item.className}: ${item.assignmentTitle} ${describeScore(item.score)}`;
