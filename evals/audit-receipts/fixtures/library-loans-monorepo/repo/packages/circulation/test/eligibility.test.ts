import assert from "node:assert/strict";
import { test } from "node:test";

import { checkEligibility } from "../src/eligibility.ts";
import { FINE_BLOCK_CENTS, LOAN_LIMITS } from "../src/policy.ts";
import { aMember } from "../src/testing.ts";

const standing = { member: aMember(), owedCents: 0, openLoans: 0, today: "2026-03-10" };

test("a patron in good standing may borrow", () => {
  assert.deepEqual(checkEligibility(standing), { allowed: true, reasons: [] });
});

test("an expired card is refused", () => {
  const result = checkEligibility({ ...standing, member: aMember({ cardExpiresOn: "2026-03-09" }) });
  assert.deepEqual(result.reasons, ["card-expired"]);
});

test("a card that expires today still works", () => {
  const result = checkEligibility({ ...standing, member: aMember({ cardExpiresOn: "2026-03-10" }) });
  assert.equal(result.allowed, true);
});

test("a patron at the loan limit is refused", () => {
  const result = checkEligibility({ ...standing, openLoans: LOAN_LIMITS.adult });
  assert.deepEqual(result.reasons, ["loan-limit"]);
});

test("a child's loan limit is lower", () => {
  const result = checkEligibility({ ...standing, member: aMember({ category: "child" }), openLoans: LOAN_LIMITS.child });
  assert.equal(result.allowed, false);
});

test("a patron who owes the blocking amount is refused", () => {
  const result = checkEligibility({ ...standing, owedCents: FINE_BLOCK_CENTS, openLoans: LOAN_LIMITS.adult });
  assert.equal(result.allowed, false);
});

test("a patron who owes just under the blocking amount may borrow", () => {
  const result = checkEligibility({ ...standing, owedCents: FINE_BLOCK_CENTS - 1 });
  assert.equal(result.allowed, true);
});
