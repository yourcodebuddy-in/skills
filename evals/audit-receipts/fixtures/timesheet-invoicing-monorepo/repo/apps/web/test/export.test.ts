import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { EXPORT_TOKEN, logTime, makeTeam, startApp, type Team, type TestApp } from "./helpers.ts";

let app: TestApp;
let team: Team;
const auth = { authorization: `Bearer ${EXPORT_TOKEN}` };

before(async () => {
  app = await startApp();
  team = await makeTeam(app, "acme");
  await logTime(app, team, team.member, "2026-03-30", 60, { description: "first" });
  await logTime(app, team, team.member, "2026-03-31", 30, { billable: false });
  await logTime(app, team, team.member, "2026-04-01", 45);
  const sheet = await app.request("POST", `/api/workspaces/${team.workspaceId}/timesheets/2026-03-30/submit`, { cookie: team.member });
  await app.request("POST", `/api/workspaces/${team.workspaceId}/timesheets/${sheet.body.id}/approve`, { cookie: team.manager });
  await logTime(app, team, team.member, "2026-04-07", 120);
});
after(() => app.close());

const exportPath = (query: string) => `/api/export/approved?workspace=${team.workspaceId}&${query}`;

test("needs the export token", async () => {
  const response = await app.request("GET", exportPath("from=2026-03-01&to=2026-05-01"));
  assert.equal(response.status, 401);
  const wrong = await app.request("GET", exportPath("from=2026-03-01&to=2026-05-01"), { headers: { authorization: "Bearer nope" } });
  assert.equal(wrong.status, 401);
});

test("exports approved entries only", async () => {
  const response = await app.request("GET", exportPath("from=2026-03-01&to=2026-05-01"), { headers: auth });
  assert.equal(response.status, 200);
  assert.deepEqual(
    response.body.entries.map((entry: { date: string }) => entry.date),
    ["2026-03-30", "2026-03-31", "2026-04-01"],
  );
  assert.equal(response.body.nextOffset, null);
  const [first] = response.body.entries;
  assert.equal(first.clientEmail, "accounts@northwind.example");
  assert.equal(first.hourlyRateCents, 12_000);
  assert.equal(first.billable, true);
});

test("treats `to` as the first day after the range", async () => {
  const response = await app.request("GET", exportPath("from=2026-03-01&to=2026-04-01"), { headers: auth });
  assert.deepEqual(
    response.body.entries.map((entry: { date: string }) => entry.date),
    ["2026-03-30", "2026-03-31"],
  );
});

test("pages through results", async () => {
  const first = await app.request("GET", exportPath("from=2026-03-01&to=2026-05-01&limit=2"), { headers: auth });
  assert.equal(first.body.entries.length, 2);
  assert.equal(first.body.nextOffset, 2);
  const second = await app.request("GET", exportPath("from=2026-03-01&to=2026-05-01&limit=2&offset=2"), { headers: auth });
  assert.equal(second.body.entries.length, 1);
  assert.equal(second.body.nextOffset, null);
});

test("checks the range", async () => {
  const response = await app.request("GET", exportPath("from=2026-04-01&to=2026-03-01"), { headers: auth });
  assert.equal(response.status, 400);
});
