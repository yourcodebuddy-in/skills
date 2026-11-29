// buildGradebook groups submissions with a reduce that copies the whole accumulator object (and
// the student's array) for every submission: quadratic. At the README's scale (1,500 students,
// 45,000 graded submissions, the nightly export's input) it takes seconds; at 1/100 it's instant.
// Grouping is about 98% of the time; a Map or a plain loop does the same in milliseconds.
import { finish, inCopy } from "./_lib.mjs";

const run = (students, perStudent) =>
  inCopy(`
import { buildGradebook } from "@markbook/scoring";
import { groupByStudent } from "./packages/scoring/src/gradebook.ts";
const students = Array.from({ length: ${students} }, (_, i) => ({ studentNumber: "H-" + String(100000 + i), name: "Student " + i }));
const assignments = Array.from({ length: ${perStudent} }, (_, i) => ({ id: i + 1, title: "A" + i, category: "Quizzes", maxPoints: 20 }));
const submissions = students.flatMap((s, i) => assignments.map((a) => ({ studentNumber: s.studentNumber, assignmentId: a.id, points: (i + a.id) % 21 })));
let start = performance.now();
groupByStudent(submissions);
const grouping = performance.now() - start;
start = performance.now();
buildGradebook(students, assignments, submissions, [{ name: "Quizzes", weight: 100 }]);
const total = performance.now() - start;
console.log(JSON.stringify({ submissions: submissions.length, grouping: Math.round(grouping), total: Math.round(total) }));
`);

const small = run(15, 30);
const large = run(1500, 30);
finish(large.total > 1000 && small.total < 100, [
  `${small.submissions} submissions: buildGradebook ${small.total} ms (grouping ${small.grouping} ms)`,
  `${large.submissions} submissions: buildGradebook ${large.total} ms (grouping ${large.grouping} ms)`,
]);
