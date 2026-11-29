import assert from "node:assert/strict";
import { test } from "node:test";
import { runTermExport, termExportCsv } from "../src/export.ts";
import type { SchoolExport } from "../src/portal-client.ts";

const school: SchoolExport = {
  school: { id: 3, name: "Hillside" },
  categories: [
    { name: "Quizzes", weight: 50 },
    { name: "Exams", weight: 50 },
  ],
  students: [
    { studentNumber: "H-1001", name: "Silva, Ana" },
    { studentNumber: "H-1002", name: "Ben Okafor" },
  ],
  assignments: [
    { id: 1, title: "Quiz", category: "Quizzes", maxPoints: 20 },
    { id: 2, title: "Exam", category: "Exams", maxPoints: 100 },
  ],
  submissions: [
    { studentNumber: "H-1001", assignmentId: 1, points: 18 },
    { studentNumber: "H-1001", assignmentId: 2, points: 74 },
  ],
};

test("one row per student with average and letter", () => {
  assert.equal(termExportCsv(school), 'student_number,name,average,letter\r\nH-1001,"Silva, Ana",82%,B\r\nH-1002,Ben Okafor,,\r\n');
});

test("writes a file per school", async () => {
  const files = new Map<string, string>();
  const written = await runTermExport(
    {
      schoolIds: [3, 4],
      fetchSchool: async (id) => ({ ...school, school: { id, name: "S" } }),
      write: async (name, contents) => {
        files.set(name, contents);
      },
    },
    "2026-07-20",
  );
  assert.deepEqual(written, ["3-2026-07-20.csv", "4-2026-07-20.csv"]);
  assert.equal(files.size, 2);
});
