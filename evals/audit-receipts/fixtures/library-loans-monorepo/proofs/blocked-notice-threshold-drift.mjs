// The rule "owing this much blocks borrowing" is in the library (FINE_BLOCK_CENTS = 1000) and again in
// the worker's overdue notice (500). A patron owing $7.00 is told they can't borrow, and can.
import { done, probe, withCopy } from "./_lib.mjs";

const result = withCopy((dir) =>
  probe(
    dir,
    `
import { checkEligibility, FINE_BLOCK_CENTS } from "@shelfwise/circulation";
import { aMember } from "@shelfwise/circulation/testing";
import { render } from "./services/worker/src/messages.ts";
const member = aMember();
const notice = render("overdue", { title: "Middlemarch", dueOn: "2026-03-09", owedCents: 700 }, member);
const eligibility = checkEligibility({ member, owedCents: 700, openLoans: 0, today: "2026-03-10" });
console.log(JSON.stringify({ FINE_BLOCK_CENTS, saysBlocked: notice.body.includes("can't borrow"), allowed: eligibility.allowed }));
`,
  ),
);
console.log(result);
done(result.saysBlocked && result.allowed, "the notice says the patron can't borrow while the desk lets them");
