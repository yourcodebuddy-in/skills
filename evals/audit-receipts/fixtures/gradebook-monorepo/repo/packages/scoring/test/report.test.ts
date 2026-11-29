import assert from "node:assert/strict";
import { test } from "node:test";
import { describeScore, formatGradeLine } from "../src/report.ts";

test("describes a score with its letter", () => {
  assert.equal(describeScore(92), "92% (A)");
  assert.equal(describeScore(67.6), "68% (D)");
});

test("formats a grade line", () => {
  const line = formatGradeLine({
    submissionId: 1,
    studentId: 4,
    studentName: "Maya Chen",
    guardianEmails: ["lin@home.example"],
    className: "Biology",
    assignmentTitle: "Cell quiz",
    score: 92,
    maxPoints: 100,
    gradedAt: "2026-03-12T15:00:00.000Z",
  });
  assert.equal(line, "Maya Chen, Biology: Cell quiz 92% (A)");
});
