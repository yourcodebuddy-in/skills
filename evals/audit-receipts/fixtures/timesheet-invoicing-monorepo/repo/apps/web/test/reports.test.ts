import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { logTime, makeTeam, startApp, type Team, type TestApp } from "./helpers.ts";

let app: TestApp;
let team: Team;
before(async () => {
  app = await startApp();
  team = await makeTeam(app, "acme");
});
after(() => app.close());

test("adds up hours per person and project", async () => {
  await logTime(app, team, team.member, "2026-03-10", 90);
  await logTime(app, team, team.member, "2026-03-11", 30, { billable: false });
  await logTime(app, team, team.manager, "2026-03-11", 60);
  const response = await app.request("GET", `/api/workspaces/${team.workspaceId}/reports/hours?from=2026-03-01&to=2026-04-01`, {
    cookie: team.manager,
  });
  assert.equal(response.status, 200);
  assert.deepEqual(response.body.rows, [
    { userEmail: "manager@acme.example", projectName: "Website", minutes: 60, billableMinutes: 60 },
    { userEmail: "member@acme.example", projectName: "Website", minutes: 120, billableMinutes: 90 },
  ]);
});

test("is for managers", async () => {
  const response = await app.request("GET", `/api/workspaces/${team.workspaceId}/reports/hours?from=2026-03-01&to=2026-04-01`, {
    cookie: team.member,
  });
  assert.equal(response.status, 403);
});
