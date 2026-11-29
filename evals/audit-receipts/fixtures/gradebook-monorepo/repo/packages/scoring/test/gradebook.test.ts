import assert from "node:assert/strict";
import { test } from "node:test";
import { buildGradebook } from "../src/gradebook.ts";

const categories = [{ name: "Quizzes", weight: 100 }];
const students = [
  { studentNumber: "S-1", name: "Ana" },
  { studentNumber: "S-2", name: "Ben" },
];
const assignments = [
  { id: 1, title: "Quiz 1", category: "Quizzes", maxPoints: 10 },
  { id: 2, title: "Quiz 2", category: "Quizzes", maxPoints: 10 },
];

test("builds a row per student with a cell per assignment", () => {
  const book = buildGradebook(
    students,
    assignments,
    [
      { studentNumber: "S-1", assignmentId: 1, points: 8 },
      { studentNumber: "S-1", assignmentId: 2, points: 6 },
      { studentNumber: "S-2", assignmentId: 2, points: 9 },
    ],
    categories,
  );
  assert.deepEqual(
    book.rows.map((row) => row.cells),
    [
      [8, 6],
      [null, 9],
    ],
  );
  assert.deepEqual(
    book.rows.map((row) => row.average),
    [70, 90],
  );
  assert.equal(book.classAverage, 80);
});

test("a student with no graded work has no average", () => {
  const book = buildGradebook(students, assignments, [], categories);
  assert.deepEqual(
    book.rows.map((row) => row.average),
    [null, null],
  );
  assert.equal(book.classAverage, null);
});
