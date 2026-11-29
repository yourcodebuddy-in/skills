// Fixed: a 400 for an entry now carries validateEntry's issues, naming each wrong field.
import { copyTree, finish, lastJson, runScript } from "../../proofs/_lib.mjs";

const { dir, cleanup } = copyTree();
try {
  const result = runScript(
    dir,
    `
import { startApp, makeTeam, logTime } from "./apps/web/test/helpers.ts";
const app = await startApp();
const team = await makeTeam(app, "acme");
const created = await app.request("POST", "/api/workspaces/" + team.workspaceId + "/entries", { cookie: team.member, body: { date: "10/03/2026", minutes: 2000, projectId: team.projectId } });
const entry = await logTime(app, team, team.member, "2026-03-10", 60);
const changed = await app.request("PATCH", "/api/workspaces/" + team.workspaceId + "/entries/" + entry.id, { cookie: team.member, body: { billable: "yes" } });
await app.close();
console.log(JSON.stringify({ created: created.body, changed: changed.body }));
`,
  );
  const out = lastJson(result.stdout, result.stderr);
  const fields = (body) => (body.issues ?? []).map((issue) => issue.field).join(",");
  finish(fields(out.created) === "date,minutes" && fields(out.changed) === "billable", [JSON.stringify(out)]);
} finally {
  cleanup();
}
