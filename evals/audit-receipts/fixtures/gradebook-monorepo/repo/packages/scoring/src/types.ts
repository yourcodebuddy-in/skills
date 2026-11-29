/** How late work is marked down. Percentages are of the points awarded. */
export type LatePolicy = {
  perDayPercent: number;
  maxPercent: number;
  graceMinutes: number;
};

/** A grading category and its weight, such as { name: "Exams", weight: 40 }. */
export type Category = {
  name: string;
  weight: number;
};

/** One piece of graded (or not yet graded) work for one student. */
export type ScoredItem = {
  category: string;
  points: number | null;
  maxPoints: number;
};

export type ClassStats = {
  count: number;
  mean: number | null;
  median: number | null;
  high: number | null;
  low: number | null;
};

/** One student from a roster file. */
export type RosterRow = {
  email: string;
  name: string;
  studentNumber: string;
  guardianEmail: string | null;
};

/** A released grade, as the portal's feed returns it and the notifier reads it. */
export type FeedItem = {
  submissionId: number;
  studentId: number;
  studentName: string;
  guardianEmails: string[];
  className: string;
  assignmentTitle: string;
  score: number;
  maxPoints: number;
  gradedAt: string;
};
