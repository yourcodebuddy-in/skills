import { mean, rowAverages } from "./stats.ts";
import type { Category, ScoredItem } from "./types.ts";
import { weightedAverage } from "./weights.ts";

export type GradebookStudent = {
  studentNumber: string;
  name: string;
};

export type GradebookAssignment = {
  id: number;
  title: string;
  category: string;
  maxPoints: number;
};

export type GradebookSubmission = {
  studentNumber: string;
  assignmentId: number;
  points: number | null;
};

export type GradebookRow = {
  student: GradebookStudent;
  cells: (number | null)[];
  average: number | null;
};

export type Gradebook = {
  rows: GradebookRow[];
  classAverage: number | null;
};

/** Submissions keyed by student number. */
export const groupByStudent = (submissions: readonly GradebookSubmission[]): Record<string, GradebookSubmission[]> =>
  submissions.reduce<Record<string, GradebookSubmission[]>>(
    (groups, submission) => ({
      ...groups,
      [submission.studentNumber]: [...(groups[submission.studentNumber] ?? []), submission],
    }),
    {},
  );

/**
 * One row per student with a cell per assignment (the points, or null when there's no
 * graded submission) and the student's weighted average.
 */
export const buildGradebook = (
  students: readonly GradebookStudent[],
  assignments: readonly GradebookAssignment[],
  submissions: readonly GradebookSubmission[],
  categories: readonly Category[],
): Gradebook => {
  const byStudent = groupByStudent(submissions);
  const rows = students.map((student) => {
    const own = byStudent[student.studentNumber] ?? [];
    const cells = assignments.map((assignment) => own.find((item) => item.assignmentId === assignment.id)?.points ?? null);
    const items: ScoredItem[] = assignments.map((assignment, index) => ({
      category: assignment.category,
      points: cells[index] ?? null,
      maxPoints: assignment.maxPoints,
    }));
    return { student, cells, average: weightedAverage(items, categories) };
  });
  return { rows, classAverage: mean(rowAverages(rows)) };
};
