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

test("logs time and lists the week", async () => {
  await logTime(app, team, team.member, "2026-03-10", 90, { description: "Homepage layout" });
  await logTime(app, team, team.member, "2026-03-11", 30, { billable: false });
  const week = await app.request("GET", `/api/workspaces/${team.workspaceId}/entries?week=2026-03-12`, { cookie: team.member });
  assert.equal(week.status, 200);
  assert.equal(week.body.weekStart, "2026-03-09");
  assert.equal(week.body.status, "open");
  assert.deepEqual(
    week.body.entries.map((entry: { minutes: number; billable: boolean }) => [entry.minutes, entry.billable]),
    [
      [90, true],
      [30, false],
    ],
  );
});

test("accepts a typed duration", async () => {
  const response = await app.request("POST", `/api/workspaces/${team.workspaceId}/entries`, {
    cookie: team.member,
    body: { date: "2026-03-16", duration: "1h 15m", projectId: team.projectId },
  });
  assert.equal(response.status, 201);
  assert.equal(response.body.minutes, 75);
});

test("says which fields are wrong", async () => {
  const response = await app.request("POST", `/api/workspaces/${team.workspaceId}/entries`, {
    cookie: team.member,
    body: { date: "10/03/2026", minutes: 0, projectId: team.projectId },
  });
  assert.equal(response.status, 400);
  assert.deepEqual(
    response.body.issues.map((issue: { field: string }) => issue.field),
    ["date", "minutes"],
  );
});

test("refuses a project from outside the workspace", async () => {
  const other = await makeTeam(app, "globex");
  const response = await app.request("POST", `/api/workspaces/${team.workspaceId}/entries`, {
    cookie: team.member,
    body: { date: "2026-03-10", minutes: 30, projectId: other.projectId },
  });
  assert.equal(response.status, 422);
});

test("hides the workspace from people outside it", async () => {
  const other = await makeTeam(app, "initech");
  const response = await app.request("GET", `/api/workspaces/${team.workspaceId}/entries`, { cookie: other.member });
  assert.equal(response.status, 404);
});

test("entries of another workspace aren't found from this one", async () => {
  const other = await makeTeam(app, "umbrella");
  const entry = await logTime(app, team, team.member, "2026-03-10", 60);
  const edit = await app.request("PATCH", `/api/workspaces/${other.workspaceId}/entries/${entry.id}`, {
    cookie: other.manager,
    body: { minutes: 5 },
  });
  assert.equal(edit.status, 404);
  const remove = await app.request("DELETE", `/api/workspaces/${other.workspaceId}/entries/${entry.id}`, { cookie: other.manager });
  assert.equal(remove.status, 404);
});

test("members change only their own entries", async () => {
  const entry = await logTime(app, team, team.manager, "2026-03-10", 60);
  const response = await app.request("PATCH", `/api/workspaces/${team.workspaceId}/entries/${entry.id}`, {
    cookie: team.member,
    body: { minutes: 5 },
  });
  assert.equal(response.status, 403);
});

test("edits an entry", async () => {
  const entry = await logTime(app, team, team.member, "2026-03-24", 60);
  const response = await app.request("PATCH", `/api/workspaces/${team.workspaceId}/entries/${entry.id}`, {
    cookie: team.member,
    body: { minutes: 45, description: "Call with client" },
  });
  assert.equal(response.status, 200);
  assert.equal(response.body.minutes, 45);
  assert.equal(response.body.description, "Call with client");
});

test("locks entries once the week is submitted", async () => {
  const entry = await logTime(app, team, team.member, "2026-03-03", 60);
  const submitted = await app.request("POST", `/api/workspaces/${team.workspaceId}/timesheets/2026-03-02/submit`, { cookie: team.member });
  assert.equal(submitted.status, 201);

  const edit = await app.request("PATCH", `/api/workspaces/${team.workspaceId}/entries/${entry.id}`, {
    cookie: team.member,
    body: { minutes: 120 },
  });
  assert.equal(edit.status, 409);
  const remove = await app.request("DELETE", `/api/workspaces/${team.workspaceId}/entries/${entry.id}`, { cookie: team.member });
  assert.equal(remove.status, 409);
  const add = await app.request("POST", `/api/workspaces/${team.workspaceId}/entries`, {
    cookie: team.member,
    body: { date: "2026-03-04", minutes: 30, projectId: team.projectId },
  });
  assert.equal(add.status, 409);
});

test("deletes an entry", async () => {
  const entry = await logTime(app, team, team.member, "2026-04-07", 60);
  const response = await app.request("DELETE", `/api/workspaces/${team.workspaceId}/entries/${entry.id}`, { cookie: team.member });
  assert.equal(response.status, 204);
  const week = await app.request("GET", `/api/workspaces/${team.workspaceId}/entries?week=2026-04-07`, { cookie: team.member });
  assert.equal(week.body.entries.length, 0);
});

test("filters a week by project and text", async () => {
  const second = await app.request("POST", `/api/workspaces/${team.workspaceId}/projects`, {
    cookie: team.manager,
    body: { name: "App", clientName: "Northwind", clientEmail: "accounts@northwind.example", hourlyRateCents: 10_000 },
  });
  await logTime(app, team, team.member, "2026-04-14", 30, { description: "Standup" });
  await logTime(app, team, team.member, "2026-04-15", 45, { description: "Checkout flow, 100% done" });
  await logTime(app, team, team.member, "2026-04-16", 60, { projectId: second.body.id, description: "Release notes" });
  const list = async (query: string) => {
    const response = await app.request("GET", `/api/workspaces/${team.workspaceId}/entries?week=2026-04-13&${query}`, { cookie: team.member });
    return response.body.entries.map((entry: { description: string }) => entry.description);
  };
  assert.deepEqual(await list(`project=${second.body.id}`), ["Release notes"]);
  assert.deepEqual(await list("q=checkout"), ["Checkout flow, 100% done"]);
  assert.deepEqual(await list("q=100%25"), ["Checkout flow, 100% done"]);
  assert.deepEqual(await list("q=nothing"), []);
});
