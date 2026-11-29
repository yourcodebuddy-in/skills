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

test("shows a week with its entries and totals", async () => {
  await logTime(app, team, team.member, "2026-03-10", 90, { description: "Homepage layout" });
  await logTime(app, team, team.member, "2026-03-11", 30);
  const response = await app.request("GET", `/workspaces/${team.workspaceId}/weeks/2026-03-09`, { cookie: team.member });
  assert.equal(response.status, 200);
  assert.match(response.headers.get("content-type") ?? "", /text\/html/);
  assert.match(response.text, /Homepage layout/);
  assert.match(response.text, /<td class="num">2:00<\/td>/);
  assert.match(response.text, /\$240\.00/);
  assert.match(response.text, /Open/);
});

test("escapes what people type", async () => {
  await logTime(app, team, team.member, "2026-03-17", 15, { description: "<b>bold</b> & more" });
  const response = await app.request("GET", `/workspaces/${team.workspaceId}/weeks/2026-03-16`, { cookie: team.member });
  assert.match(response.text, /&lt;b&gt;bold&lt;\/b&gt; &amp; more/);
});

test("needs a Monday", async () => {
  const response = await app.request("GET", `/workspaces/${team.workspaceId}/weeks/2026-03-11`, { cookie: team.member });
  assert.equal(response.status, 400);
});
