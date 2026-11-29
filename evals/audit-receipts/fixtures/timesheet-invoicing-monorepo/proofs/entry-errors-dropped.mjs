// validateEntry lists every field that is wrong; the entries route answers only "invalid input".
import { copyTree, finish, lastJson, runScript } from "./_lib.mjs";

const { dir, cleanup } = copyTree();
try {
  const result = runScript(
    dir,
    `
import { startApp, makeTeam } from "./apps/web/test/helpers.ts";
import { validateEntry } from "./packages/timecalc/src/validate.ts";
const app = await startApp();
const team = await makeTeam(app, "acme");
const input = { date: "10/03/2026", minutes: 2000, projectId: team.projectId };
const response = await app.request("POST", "/api/workspaces/" + team.workspaceId + "/entries", { cookie: team.member, body: input });
const patchResponse = await app.request("POST", "/api/workspaces/" + team.workspaceId + "/entries", { cookie: team.member, body: { date: "2026-03-10", duration: "an hour", projectId: team.projectId } });
await app.close();
console.log(JSON.stringify({ status: response.status, body: response.body, second: patchResponse.body, issues: validateEntry(input).issues }));
`,
  );
  const out = lastJson(result.stdout, result.stderr);
  finish(out.status === 400 && out.body.error === "invalid input" && Object.keys(out.body).length === 1 && out.issues.length === 2, [
    `POST an entry with a DD/MM/YYYY date and 2000 minutes -> ${out.status} ${JSON.stringify(out.body)}`,
    `POST with duration "an hour" -> ${JSON.stringify(out.second)}`,
    `what validateEntry knew: ${JSON.stringify(out.issues)}`,
  ]);
} finally {
  cleanup();
}
