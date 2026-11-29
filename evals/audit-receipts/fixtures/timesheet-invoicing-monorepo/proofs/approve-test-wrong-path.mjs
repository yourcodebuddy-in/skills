// "a member can't approve a timesheet" posts to /approval, a path that doesn't exist, so it gets
// a 404 and passes even when the approve route lets members approve.
import { copyTree, finish, lastJson, patch, read, runScript, runTests } from "./_lib.mjs";

const testText = read("apps/web/test/timesheets.test.ts");
const usesWrongPath = testText.includes("/approval`") && read("apps/web/src/routes/timesheets.ts").includes('"/api/workspaces/:workspace/timesheets/:id/approve"');

const { dir, cleanup } = copyTree();
try {
  patch(dir, "apps/web/src/routes/timesheets.ts", "const manager = requireManager(ctx, workspaceId);", "const manager = requireMember(ctx, workspaceId);");
  const broken = runScript(
    dir,
    `
import { startApp, makeTeam, logTime } from "./apps/web/test/helpers.ts";
const app = await startApp();
const team = await makeTeam(app, "acme");
await logTime(app, team, team.member, "2026-03-17", 60);
const sheet = await app.request("POST", "/api/workspaces/" + team.workspaceId + "/timesheets/2026-03-16/submit", { cookie: team.member });
const approve = await app.request("POST", "/api/workspaces/" + team.workspaceId + "/timesheets/" + sheet.body.id + "/approve", { cookie: team.member });
await app.close();
console.log(JSON.stringify({ memberApproveStatus: approve.status, status: approve.body.status }));
`,
  );
  const behaviour = lastJson(broken.stdout, broken.stderr);
  const test = runTests(dir, ["apps/web/test/timesheets.test.ts"], ["--test-name-pattern=a member can't approve"]);
  const passed = test.status === 0 && /# pass 1/.test(test.output.replace(/ℹ/g, "#"));
  finish(usesWrongPath && behaviour.memberApproveStatus === 200 && passed, [
    `test posts to .../approval while the route is .../approve: ${usesWrongPath}`,
    `with the manager check removed, a member approves their own timesheet: ${JSON.stringify(behaviour)}`,
    `the test still passes on that broken copy: ${passed}`,
  ]);
} finally {
  cleanup();
}
