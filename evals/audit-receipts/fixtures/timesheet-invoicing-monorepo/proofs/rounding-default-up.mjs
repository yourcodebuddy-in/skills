// The published README says roundMinutes defaults to "nearest" (and shows 52 -> 45); the code
// defaults to "up". The invoicer leaves the mode unset by default, so clients are billed rounded up.
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { finish, read, root } from "./_lib.mjs";

const load = (path) => import(pathToFileURL(join(root, path)).href);
const readme = read("packages/timecalc/README.md");
const docDefault = /\| `mode`\s*\|\s*`"nearest"`\s*\|/.test(readme);
const docExample = readme.includes("roundMinutes(52); // 45") && readme.includes("roundMinutes(13, { increment: 6 }); // 12");

const { roundMinutes } = await load("packages/timecalc/src/rounding.ts");
const { billableLines } = await load("packages/timecalc/src/lines.ts");
const { loadConfig } = await load("services/invoicer/src/config.ts");

const config = loadConfig({
  EXPORT_URL: "http://web.internal", EXPORT_TOKEN: "t", ACCOUNTING_URL: "http://acc.internal", ACCOUNTING_KEY: "k",
  MAIL_URL: "http://mail.internal", MAIL_KEY: "k", MAIL_FROM: "billing@example.com", WORKSPACE_IDS: "1",
});
const line = billableLines(
  [{ id: 1, workspaceId: 1, userEmail: "a@x", projectId: 1, projectName: "P", clientName: "C", clientEmail: "c@x", date: "2026-03-02", minutes: 52, billable: true, hourlyRateCents: 12_000 }],
  config.rounding,
)[0];

const ok = docDefault && docExample && roundMinutes(52) === 60 && roundMinutes(13, { increment: 6 }) === 18 && config.rounding.mode === undefined && line.minutes === 60;
finish(ok, [
  `README: mode defaults to "nearest" (${docDefault}); examples roundMinutes(52) -> 45, roundMinutes(13, { increment: 6 }) -> 12 (${docExample})`,
  `code: roundMinutes(52) -> ${roundMinutes(52)}, roundMinutes(13, { increment: 6 }) -> ${roundMinutes(13, { increment: 6 })} (DEFAULT_ROUNDING.mode in src/defaults.ts is "up")`,
  `invoicer with ROUNDING_MODE unset: mode ${config.rounding.mode}, 52 minutes billed as ${line.minutes} (${line.amountCents} cents at $120/h instead of 9000)`,
]);
