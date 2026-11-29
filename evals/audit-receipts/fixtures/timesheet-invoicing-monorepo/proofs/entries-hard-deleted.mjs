// ADR 0003 says entries are soft-deleted and rows are never removed; DELETE removes the row.
import { copyTree, finish, lastJson, read, runScript } from "./_lib.mjs";

const adr = read("docs/adr/0003-entries-are-soft-deleted.md");
const decided = adr.includes("Deleting an entry sets its `deleted_at` and keeps the row") && adr.includes("Nothing removes rows from `entries`");
const { dir, cleanup } = copyTree();
try {
  const result = runScript(
    dir,
    `
import { startApp, makeTeam, logTime } from "./apps/web/test/helpers.ts";
const app = await startApp();
const team = await makeTeam(app, "acme");
const entry = await logTime(app, team, team.member, "2026-03-10", 60, { description: "call" });
const del = await app.request("DELETE", "/api/workspaces/" + team.workspaceId + "/entries/" + entry.id, { cookie: team.member });
const rows = app.db.prepare("SELECT COUNT(*) AS n FROM entries WHERE id = ?").get(entry.id).n;
await app.close();
console.log(JSON.stringify({ status: del.status, rowsLeft: rows }));
`,
  );
  const out = lastJson(result.stdout, result.stderr);
  finish(decided && out.status === 204 && out.rowsLeft === 0, [
    `ADR 0003 records soft deletion: ${decided}`,
    `DELETE /api/workspaces/:id/entries/:entry -> ${out.status}; rows left with that id: ${out.rowsLeft}`,
    "store/entries.ts deleteEntry runs DELETE FROM entries.",
  ]);
} finally {
  cleanup();
}
