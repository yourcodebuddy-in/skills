// The invoicer asks the export API for a month as from=first day, to=last day; the web app treats
// `to` as exclusive. Run together, approved billable time on a month's last day is never invoiced.
import { copyTree, finish, lastJson, read, runScript } from "./_lib.mjs";

const apiDoc = read("docs/api.md").includes("`to` is the first day after the range");
const invoicerDoc = read("services/invoicer/README.md").includes("An invoice covers the whole month, from its first day to its last.");
const { dir, cleanup } = copyTree();
try {
  const result = runScript(
    dir,
    `
import { createServer } from "node:http";
import { startApp, makeTeam, logTime, EXPORT_TOKEN } from "./apps/web/test/helpers.ts";
import { createApp } from "./apps/web/src/app.ts";
import { silentLogger } from "./apps/web/src/log.ts";
import { runNext } from "./services/invoicer/src/worker.ts";
import { enqueue } from "./services/invoicer/src/jobs.ts";
import { startFakes, testDeps } from "./services/invoicer/test/fakes.ts";

const web = await startApp();
const team = await makeTeam(web, "acme");
await logTime(web, team, team.member, "2026-03-10", 60, { description: "mid-month" });
await logTime(web, team, team.member, "2026-03-31", 120, { description: "last day" });
for (const week of ["2026-03-09", "2026-03-30"]) {
  const sheet = await web.request("POST", "/api/workspaces/" + team.workspaceId + "/timesheets/" + week + "/submit", { cookie: team.member });
  await web.request("POST", "/api/workspaces/" + team.workspaceId + "/timesheets/" + sheet.body.id + "/approve", { cookie: team.manager });
}
// The same database, served on a port the invoicer can call.
const app = createApp(web.config, web.db, silentLogger);
const server = createServer((req, res) => { void app(req, res); });
await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));

const fakes = await startFakes();
const deps = testDeps(fakes);
deps.config.exportUrl = "http://127.0.0.1:" + server.address().port;
deps.config.exportToken = EXPORT_TOKEN;
deps.config.workspaceIds = [team.workspaceId];
enqueue(deps.db, team.workspaceId, "2026-03", deps.now());
await runNext(deps);
const lines = fakes.invoices.flatMap((invoice) => invoice.lines.map((line) => line.description));
const totals = fakes.invoices.map((invoice) => invoice.lines.reduce((sum, line) => sum + line.amountCents, 0));
server.close(); await fakes.close(); await web.close();
console.log(JSON.stringify({ lines, totals }));
`,
  );
  const out = lastJson(result.stdout, result.stderr);
  const missing = out.lines.length === 1 && out.lines[0].startsWith("2026-03-10") && !out.lines.some((line) => line.startsWith("2026-03-31"));
  finish(apiDoc && invoicerDoc && missing, [
    `docs/api.md: \`to\` is exclusive (${apiDoc}); invoicer README: an invoice covers the month to its last day (${invoicerDoc})`,
    "Approved billable time: 60 min on 2026-03-10 and 120 min on 2026-03-31. March invoice lines:",
    JSON.stringify(out),
    "services/invoicer/src/period.ts monthRange gives to=2026-03-31; apps/web/src/store/export.ts filters date < to, so the 31st is left out, and April's run starts at 04-01.",
  ]);
} finally {
  cleanup();
}
