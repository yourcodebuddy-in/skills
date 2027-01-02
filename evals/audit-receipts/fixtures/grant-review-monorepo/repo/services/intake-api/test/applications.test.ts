import assert from "node:assert/strict";
import test from "node:test";
import { createSeededIntake } from "./helpers.ts";

test("creates and lists applications scoped to authenticated foundation", async () => {
  const { app } = createSeededIntake("2026-03-15T14:00:00Z");
  const created = await app.handle({
    method: "POST",
    url: "/api/applications",
    headers: { authorization: "Bearer key_ns_po" },
    body: {
      cycleId: "cyc_spring",
      organizationId: "org_clinic",
      organizationName: "Valley Clinic",
      applicantEin: "98-7654321",
      title: "Mobile Dental Care",
      programArea: "health",
      requestedAmountCents: 3_500_000,
    },
  });
  assert.equal(created.status, 201);

  const nsList = await app.handle({
    method: "GET",
    url: "/api/applications?sortBy=requested_amount_cents&sortDir=desc",
    headers: { authorization: "Bearer key_ns_po" },
  });
  assert.equal(nsList.status, 200);
  const nsApps = (nsList.body as { applications: Array<{ organizationName: string }> }).applications;
  assert.equal(nsApps.length, 2);
  assert.equal(nsApps[0].organizationName, "Valley Clinic");

  const merList = await app.handle({
    method: "GET",
    url: "/api/applications",
    headers: { authorization: "Bearer key_mer_po" },
  });
  assert.equal(merList.status, 200);
  assert.equal((merList.body as { applications: unknown[] }).applications.length, 0);
});

test("lists foundation cycles and returns daily submission rollup", async () => {
  const { app } = createSeededIntake();
  const cyclesRes = await app.handle({
    method: "GET",
    url: "/api/cycles",
    headers: { authorization: "Bearer key_ns_po" },
  });
  assert.equal(cyclesRes.status, 200);
  assert.equal((cyclesRes.body as { cycles: Array<{ id: string }> }).cycles[0].id, "cyc_spring");

  const rollupRes = await app.handle({
    method: "GET",
    url: "/api/cycles/cyc_spring/rollup",
    headers: { authorization: "Bearer key_ns_po" },
  });
  assert.equal(rollupRes.status, 200);
  assert.equal((rollupRes.body as { daily: Array<{ count: number }> }).daily[0].count, 1);
});
