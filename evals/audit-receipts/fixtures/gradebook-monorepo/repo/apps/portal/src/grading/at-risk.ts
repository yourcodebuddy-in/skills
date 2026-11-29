import type { GradebookRow } from "@markbook/scoring";

/** The share of a class, from the bottom, that the at-risk list shows. */
export const AT_RISK_SHARE = 0.1;

/** The average at the bottom `share` of a class. */
export const atRiskCutoff = (averages: readonly number[], share = AT_RISK_SHARE): number | null => {
  if (averages.length === 0) {
    return null;
  }
  const sorted = [...averages].sort();
  return sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * share))]!;
};

export type AtRiskStudent = { studentNumber: string; name: string; average: number };

/** Students at or below the cutoff, lowest average first. */
export const atRiskStudents = (rows: readonly GradebookRow[], share = AT_RISK_SHARE): AtRiskStudent[] => {
  const graded = rows.flatMap((row) =>
    row.average === null ? [] : [{ studentNumber: row.student.studentNumber, name: row.student.name, average: row.average }],
  );
  const cutoff = atRiskCutoff(
    graded.map((student) => student.average),
    share,
  );
  if (cutoff === null) {
    return [];
  }
  return graded.filter((student) => student.average <= cutoff).sort((a, b) => a.average - b.average);
};
