// The web app's week page prices time with its own copy of the amount rule (floor), while
// invoices use timecalc's amountCents (nearest cent). The two disagree.
import { copyTree, finish, lastJson, read, runScript } from "./_lib.mjs";

const { dir, cleanup } = copyTree();
try {
  const result = runScript(
    dir,
    `
import { amountCents } from "./packages/timecalc/src/money.ts";
import { amountForMinutes } from "./apps/web/src/format.ts";
const cases = [[50, 9500], [10, 9999], [20, 12500]].map(([minutes, rate]) => ({ minutes, rate, invoice: amountCents(minutes, rate), weekPage: amountForMinutes(minutes, rate) }));
console.log(JSON.stringify(cases));
`,
  );
  const cases = lastJson(result.stdout, result.stderr);
  const usedOnPage = read("apps/web/src/routes/pages.ts").includes("amountForMinutes(");
  const usedOnInvoice = read("packages/timecalc/src/lines.ts").includes("amountCents(");
  finish(usedOnPage && usedOnInvoice && cases.some((c) => c.invoice !== c.weekPage), [
    ...cases.map((c) => `${c.minutes} min at ${c.rate} c/h: invoice (timecalc amountCents) ${c.invoice}, week page (web format.ts amountForMinutes) ${c.weekPage}`),
    `week page uses amountForMinutes: ${usedOnPage}; invoice lines use amountCents: ${usedOnInvoice}`,
  ]);
} finally {
  cleanup();
}
