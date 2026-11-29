// The package README promises the percentage is rounded to the nearest whole number before the
// letter is chosen ("89.5 is an A"); letterGrade truncates instead, so 89.5 to 89.99 get a B,
// on the student's grade page and in grade emails.
import { finish, inCopy, read } from "./_lib.mjs";

const readme = read("packages/scoring/README.md");
const promise = readme.includes("rounded to the nearest whole number before the band is chosen, so 89.5 is an A");
const result = inCopy(`
import { letterGrade } from "@markbook/scoring";
import { describeScore } from "@markbook/scoring/report";
console.log(JSON.stringify({ a: letterGrade(89.5), b: letterGrade(89.9), c: letterGrade(79.6), line: describeScore(89.6) }));
`);
finish(promise && result.a === "B" && result.b === "B" && result.c === "C", [
  `README: "The percentage is rounded to the nearest whole number before the band is chosen, so 89.5 is an A": ${promise}`,
  `letterGrade(89.5) = ${result.a}, letterGrade(89.9) = ${result.b}, letterGrade(79.6) = ${result.c}`,
  `describeScore(89.6) = "${result.line}" (rounded 90%, but a B)`,
]);
