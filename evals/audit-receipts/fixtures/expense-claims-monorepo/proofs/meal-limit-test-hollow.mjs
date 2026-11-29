// The test "flags lines over the daily meal limit" uses an 80.00 meal without a receipt and asserts only
// that the claim isn't ok and has some flag. The missing receipt already makes that true, so the test
// still passes with the daily-limit check removed.
import { check, copyRepo, load, runTests } from "./lib.mjs";
import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const dir = copyRepo();
const file = join(dir, "packages/policy/src/evaluate.ts");
const source = readFileSync(file, "utf8");
const patched = source.replace("if (limit !== undefined && day.total > limit) {", "if (false) {");
check(patched !== source, "the daily-limit check is removed in a temp copy");
writeFileSync(file, patched);

const { evaluateClaim } = await load("packages/policy/src/evaluate.ts", dir);
const { resolvePolicy } = await load("packages/policy/src/defaults.ts", dir);
const result = evaluateClaim(
  [{ date: "2026-03-10", category: "meals", description: "Dinner", amountMinor: 8000, currency: "EUR", receiptId: 1 }],
  resolvePolicy(),
  { now: new Date("2026-03-20T12:00:00Z") },
);
check(result.ok === true, "with the check removed, an 80.00 meal with a receipt is accepted");

const tests = runTests(dir, "packages/policy/test/evaluate.test.ts", "flags lines over the daily meal limit");
console.log(tests.stdout.split("\n").filter((l) => /^(✔|✖|ℹ (pass|fail))/.test(l)).join("\n"));
check(tests.status === 0 && /ℹ pass 1/.test(tests.stdout), "the test still passes");
