import assert from "node:assert/strict";
import { test } from "node:test";
import { DEFAULT_LATE_POLICY } from "@markbook/scoring";
import { atRiskCutoff, atRiskStudents } from "../src/grading/at-risk.ts";
import { previewLatePenalty } from "../src/grading/late-preview.ts";

const DUE = "2026-03-10T23:59:00.000Z";

test("no penalty before the due time", () => {
  assert.deepEqual(previewLatePenalty(DUE, new Date("2026-03-10T22:00:00Z"), DEFAULT_LATE_POLICY), { daysLate: 0, penaltyPercent: 0 });
});

test("no penalty inside the grace period", () => {
  assert.deepEqual(previewLatePenalty(DUE, new Date("2026-03-11T00:05:00Z"), DEFAULT_LATE_POLICY), { daysLate: 0, penaltyPercent: 0 });
});

test("previews the penalty for work two days late", () => {
  assert.deepEqual(previewLatePenalty(DUE, new Date("2026-03-12T23:00:00Z"), DEFAULT_LATE_POLICY), { daysLate: 2, penaltyPercent: 20 });
});

test("the at-risk cutoff is the bottom tenth", () => {
  assert.equal(atRiskCutoff([]), null);
  assert.equal(atRiskCutoff([55, 62, 71, 74, 78, 81, 83, 86, 88, 90, 93]), 62);
});

test("lists students at or under the cutoff, lowest first", () => {
  const row = (studentNumber: string, average: number | null) => ({ student: { studentNumber, name: studentNumber }, cells: [], average });
  const rows = [row("S-1", 72), row("S-2", 48), row("S-3", null), row("S-4", 65), row("S-5", 81)];
  assert.deepEqual(
    atRiskStudents(rows, 0.25).map((student) => student.studentNumber),
    ["S-2", "S-4"],
  );
});
