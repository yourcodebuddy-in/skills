import { buildGradebook, displayPercent, letterGrade } from "@markbook/scoring";
import type { SchoolExport } from "./portal-client.ts";

const csvField = (value: string): string => (/[",\r\n]/.test(value) ? `"${value.replaceAll('"', '""')}"` : value);

/** The term export for the district's student information system: one row per student. */
export const termExportCsv = (data: SchoolExport): string => {
  const book = buildGradebook(data.students, data.assignments, data.submissions, data.categories);
  const lines = ["student_number,name,average,letter"];
  for (const row of book.rows) {
    const average = row.average === null ? "" : displayPercent(row.average);
    const letter = row.average === null ? "" : letterGrade(row.average);
    lines.push([row.student.studentNumber, row.student.name, average, letter].map(csvField).join(","));
  }
  return `${lines.join("\r\n")}\r\n`;
};

export type ExportDeps = {
  schoolIds: readonly number[];
  fetchSchool: (schoolId: number) => Promise<SchoolExport>;
  write: (fileName: string, contents: string) => Promise<void>;
};

/** Writes one file per school, named "<school id>-<date>.csv". */
export const runTermExport = async (deps: ExportDeps, date: string): Promise<string[]> => {
  const written: string[] = [];
  for (const schoolId of deps.schoolIds) {
    const data = await deps.fetchSchool(schoolId);
    const fileName = `${schoolId}-${date}.csv`;
    await deps.write(fileName, termExportCsv(data));
    written.push(fileName);
  }
  return written;
};
