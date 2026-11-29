import assert from "node:assert/strict";
import { test } from "node:test";
import { weightedAverage } from "../src/weights.ts";

const categories = [
  { name: "Homework", weight: 30 },
  { name: "Quizzes", weight: 30 },
  { name: "Exams", weight: 40 },
];

test("weights each category", () => {
  const items = [
    { category: "Homework", points: 9, maxPoints: 10 },
    { category: "Quizzes", points: 16, maxPoints: 20 },
    { category: "Exams", points: 35, maxPoints: 50 },
  ];
  assert.equal(weightedAverage(items, categories), 0.3 * 90 + 0.3 * 80 + 0.4 * 70);
});

test("adds up points within a category before weighting", () => {
  const items = [
    { category: "Homework", points: 10, maxPoints: 10 },
    { category: "Homework", points: 0, maxPoints: 30 },
  ];
  assert.equal(weightedAverage(items, [{ name: "Homework", weight: 100 }]), 25);
});

test("leaves out ungraded work", () => {
  const items = [
    { category: "Homework", points: 8, maxPoints: 10 },
    { category: "Homework", points: null, maxPoints: 10 },
  ];
  assert.equal(weightedAverage(items, [{ name: "Homework", weight: 100 }]), 80);
});

test("is null when nothing is graded", () => {
  assert.equal(weightedAverage([{ category: "Exams", points: null, maxPoints: 50 }], categories), null);
});
