// The only test of the fines block also sets openLoans to the loan limit, so it passes on the
// loan-limit refusal alone. With the fines check deleted, every eligibility test still passes.
import { done, patch, probe, runTests, withCopy } from "./_lib.mjs";

const result = withCopy((dir) => {
  patch(dir, "packages/circulation/src/eligibility.ts", "if (owedCents >= FINE_BLOCK_CENTS) {", "if (false) {");
  const tests = runTests(dir, ["packages/circulation/test/eligibility.test.ts"]);
  const broken = probe(
    dir,
    `
import { checkEligibility } from "@shelfwise/circulation";
import { aMember } from "@shelfwise/circulation/testing";
console.log(JSON.stringify(checkEligibility({ member: aMember(), owedCents: 50000, openLoans: 0, today: "2026-03-10" })));
`,
  );
  return { testsPass: tests.ok, broken };
});
console.log(result);
done(result.testsPass && result.broken.allowed === true, "the tests pass while a patron owing $500 is allowed to borrow");
