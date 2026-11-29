// ADR 3 records that fines count only days the loan's branch was open. overdueFine does exactly that,
// and check-in passes it the loan branch's calendar.
import { done, probe, read, withCopy } from "./_lib.mjs";

const adr = read("docs/adr/0003-fines-count-open-days.md").replace(/\s+/g, " ");
const recorded = adr.includes("number of days the loan's branch was open after the due date");
const usesLoanBranch = /branches\.get\(staff\.libraryId, loan\.branchId\)/.test(read("apps/desk/src/routes/returns.ts"));
const result = withCopy((dir) =>
  probe(
    dir,
    `
import { overdueFine, openDaysBetween, LOAN_RULES, addDays } from "@shelfwise/circulation";
const calendar = { closedWeekdays: [0, 1], closures: ["2026-03-12"] };
const cases: [string, number, number][] = [];
for (let offset = 1; offset <= 30; offset += 1) {
  const returned = addDays("2026-03-07", offset);
  const expected = Math.min(openDaysBetween("2026-03-07", returned, calendar) * LOAN_RULES.dvd.dailyFineCents, LOAN_RULES.dvd.maxFineCents);
  cases.push([returned, overdueFine("2026-03-07", returned, "dvd", calendar), expected]);
}
console.log(JSON.stringify({ sundayMonday: overdueFine("2026-03-07", "2026-03-10", "dvd", calendar), mismatches: cases.filter(([, a, b]) => a !== b) }));
`,
  ),
);
console.log({ recorded, usesLoanBranch, ...result });
done(recorded && usesLoanBranch && result.sundayMonday === 100 && result.mismatches.length === 0, "fines follow the recorded open-days rule");
