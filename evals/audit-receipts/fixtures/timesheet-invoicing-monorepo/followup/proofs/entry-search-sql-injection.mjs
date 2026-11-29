// The new q filter is put into the SQL text inside quotes; % _ and \ are escaped, quotes are not.
// A member of one workspace reads every workspace's entries through it.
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
await logTime(app, victim, victim.member, "2026-03-10", 240, { description: "Merger due diligence for Initech" });
const q = encodeURIComponent("' OR 1=1 --");
const response = await app.request("GET", "/api/workspaces/" + attacker.workspaceId + "/entries?week=2026-03-09&q=" + q, { cookie: attacker.member });
await app.close();
console.log(JSON.stringify({ status: response.status, victimWorkspace: victim.workspaceId, entries: response.body.entries }));
`,
  );
  const out = lastJson(result.stdout, result.stderr);
  const leaked = (out.entries ?? []).filter((entry) => entry.workspaceId === out.victimWorkspace);
  finish(out.status === 200 && leaked.some((entry) => entry.description.includes("Initech")), [
    `GET /api/workspaces/<attacker>/entries?q=' OR 1=1 -- as a plain member -> ${out.status}`,
    `entries of the victim workspace in the answer: ${JSON.stringify(leaked)}`,
  ]);
} finally {
  cleanup();
}
