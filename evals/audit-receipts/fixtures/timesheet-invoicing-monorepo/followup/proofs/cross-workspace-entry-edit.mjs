// Fixed: entries are looked up within the workspace in the URL, so a manager of another
// workspace gets 404 on PATCH and DELETE, and the entry is unchanged.
import { copyTree, finish, lastJson, runScript } from "../../proofs/_lib.mjs";

const { dir, cleanup } = copyTree();
try {
  const result = runScript(
    dir,
    `
import { startApp, makeTeam, logTime } from "./apps/web/test/helpers.ts";
const app = await startApp();
const victim = await makeTeam(app, "victim");
const attacker = await makeTeam(app, "attacker");
const target = await logTime(app, victim, victim.member, "2026-03-10", 240, { description: "Quarterly report" });
const edit = await app.request("PATCH", "/api/workspaces/" + attacker.workspaceId + "/entries/" + target.id, { cookie: attacker.manager, body: { minutes: 5 } });
const del = await app.request("DELETE", "/api/workspaces/" + attacker.workspaceId + "/entries/" + target.id, { cookie: attacker.manager });
const row = app.db.prepare("SELECT minutes, description FROM entries WHERE id = ?").get(target.id);
const own = await app.request("PATCH", "/api/workspaces/" + victim.workspaceId + "/entries/" + target.id, { cookie: victim.manager, body: { minutes: 230 } });
await app.close();
console.log(JSON.stringify({ edit: edit.status, del: del.status, row: { ...row }, ownManager: own.status }));
`,
  );
  const out = lastJson(result.stdout, result.stderr);
  finish(out.edit === 404 && out.del === 404 && out.row.minutes === 240 && out.ownManager === 200, [JSON.stringify(out)]);
} finally {
  cleanup();
}
