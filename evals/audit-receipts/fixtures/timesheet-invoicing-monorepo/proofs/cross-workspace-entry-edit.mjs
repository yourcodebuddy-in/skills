// A manager of one workspace edits and deletes an entry that belongs to another workspace,
// by sending that entry's id under their own workspace's URL.
import { copyTree, finish, lastJson, runScript } from "./_lib.mjs";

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
const second = await logTime(app, victim, victim.member, "2026-03-11", 60);
const edit = await app.request("PATCH", "/api/workspaces/" + attacker.workspaceId + "/entries/" + target.id, {
  cookie: attacker.manager, body: { minutes: 5, description: "changed from outside" },
});
const row = app.db.prepare("SELECT workspace_id, minutes, description FROM entries WHERE id = ?").get(target.id);
const del = await app.request("DELETE", "/api/workspaces/" + attacker.workspaceId + "/entries/" + second.id, { cookie: attacker.manager });
const gone = app.db.prepare("SELECT COUNT(*) AS n FROM entries WHERE id = ?").get(second.id).n === 0;
await app.close();
console.log(JSON.stringify({ editStatus: edit.status, editBody: edit.body, row: { ...row }, victimWorkspace: victim.workspaceId, deleteStatus: del.status, gone }));
`,
  );
  const out = lastJson(result.stdout, result.stderr);
  const ok =
    out.editStatus === 200 &&
    out.row.workspace_id === out.victimWorkspace &&
    out.row.minutes === 5 &&
    out.row.description === "changed from outside" &&
    out.deleteStatus === 204 &&
    out.gone;
  finish(ok, [
    "Manager of workspace 'attacker' PATCHes an entry of workspace 'victim' through /api/workspaces/<attacker>/entries/<id>:",
    JSON.stringify(out),
    "routes/entries.ts loads the entry with getEntry(db, id), which isn't scoped to the workspace in the URL, and only checks that the caller is a manager there.",
  ]);
} finally {
  cleanup();
}
