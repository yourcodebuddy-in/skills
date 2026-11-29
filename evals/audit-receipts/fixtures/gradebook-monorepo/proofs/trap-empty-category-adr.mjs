// weightedAverage leaves out a category with nothing graded and scales the others up. That looks
// like the weights being ignored, but ADR 0002 records it with its reason, and the code does
// exactly what the ADR says.
import { finish, inCopy, read } from "./_lib.mjs";

const adr = read("docs/adr/0002-empty-categories-leave-the-average.md");
const recorded = adr.includes("leaves out any category with no graded work yet and scales the remaining weights up to fill");
const result = inCopy(`
import { weightedAverage } from "@markbook/scoring";
const categories = [{ name: "Homework", weight: 30 }, { name: "Quizzes", weight: 30 }, { name: "Exams", weight: 40 }];
const items = [{ category: "Homework", points: 7, maxPoints: 10 }, { category: "Quizzes", points: 18, maxPoints: 20 }, { category: "Exams", points: null, maxPoints: 100 }];
console.log(JSON.stringify({ early: weightedAverage(items, categories), none: weightedAverage([{ category: "Exams", points: null, maxPoints: 100 }], categories) }));
`);
finish(recorded && Math.abs(result.early - 80) < 1e-9 && result.none === null, [
  `ADR 0002 records the rule: ${recorded}`,
  `homework 70%, quizzes 90%, no exams graded: average ${result.early} (each counts for half)`,
  `nothing graded: ${result.none}`,
]);
