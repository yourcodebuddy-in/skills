import assert from "node:assert/strict";
import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { after, before, test } from "node:test";
import { logTime, makeTeam, startApp, type Team, type TestApp } from "./helpers.ts";

let app: TestApp;
let team: Team;
before(async () => {
  app = await startApp();
  team = await makeTeam(app, "acme");
});
after(() => app.close());

const submit = (cookie: string, week: string) =>
  app.request("POST", `/api/workspaces/${team.workspaceId}/timesheets/${week}/submit`, { cookie });

test("submits a week and a manager approves it", async () => {
  await logTime(app, team, team.member, "2026-03-10", 90);
  await logTime(app, team, team.member, "2026-03-12", 30);
  const submitted = await submit(team.member, "2026-03-09");
  assert.equal(submitted.status, 201);
  assert.equal(submitted.body.status, "submitted");
  assert.equal(submitted.body.totalMinutes, 120);

  const waiting = await app.request("GET", `/api/workspaces/${team.workspaceId}/timesheets`, { cookie: team.manager });
  assert.deepEqual(
    waiting.body.timesheets.map((sheet: { id: number }) => sheet.id),
    [submitted.body.id],
  );

  const approved = await app.request("POST", `/api/workspaces/${team.workspaceId}/timesheets/${submitted.body.id}/approve`, {
    cookie: team.manager,
  });
  assert.equal(approved.status, 200);
  assert.equal(approved.body.status, "approved");

  const again = await app.request("POST", `/api/workspaces/${team.workspaceId}/timesheets/${submitted.body.id}/approve`, {
    cookie: team.manager,
  });
  assert.equal(again.status, 409);
});

test("a member can't approve a timesheet", async () => {
  await logTime(app, team, team.member, "2026-03-17", 60);
  const submitted = await submit(team.member, "2026-03-16");
  const response = await app.request("POST", `/api/workspaces/${team.workspaceId}/timesheets/${submitted.body.id}/approval`, {
    cookie: team.member,
  });
  assert.notEqual(response.status, 200);

  const waiting = await app.request("GET", `/api/workspaces/${team.workspaceId}/timesheets?status=submitted`, {
    cookie: team.manager,
  });
  assert.ok(waiting.body.timesheets.some((sheet: { id: number }) => sheet.id === submitted.body.id));
});

test("refuses to submit an empty week or a day that isn't a Monday", async () => {
  assert.equal((await submit(team.member, "2026-05-04")).status, 422);
  assert.equal((await submit(team.member, "2026-05-05")).status, 400);
});

test("refuses to submit a week twice", async () => {
  await logTime(app, team, team.member, "2026-03-24", 60);
  assert.equal((await submit(team.member, "2026-03-23")).status, 201);
  assert.equal((await submit(team.member, "2026-03-23")).status, 409);
});

test("tells the webhook about a submitted week", async () => {
  const received: unknown[] = [];
  const hook = createServer((req, res) => {
    let body = "";
    req.on("data", (chunk) => {
      body += chunk;
    });
    req.on("end", () => {
      received.push(JSON.parse(body));
      res.writeHead(204).end();
    });
  });
  await new Promise<void>((resolve) => hook.listen(0, "127.0.0.1", resolve));
  const hooked = await startApp({ notifyWebhookUrl: `http://127.0.0.1:${(hook.address() as AddressInfo).port}/hook` });
  try {
    const hookedTeam = await makeTeam(hooked, "hooli");
    await logTime(hooked, hookedTeam, hookedTeam.member, "2026-03-10", 60);
    await hooked.request("POST", `/api/workspaces/${hookedTeam.workspaceId}/timesheets/2026-03-09/submit`, {
      cookie: hookedTeam.member,
    });
    assert.deepEqual(received, [
      {
        type: "timesheet.submitted",
        workspaceId: hookedTeam.workspaceId,
        timesheetId: 1,
        userEmail: "member@hooli.example",
        weekStart: "2026-03-09",
      },
    ]);
  } finally {
    await hooked.close();
    hook.close();
  }
});
