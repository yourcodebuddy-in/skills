import assert from "node:assert/strict";
import test from "node:test";
import { listDisbursementsForAward } from "../src/store/award-store.ts";
import { createSeededIntake } from "./helpers.ts";

test("creates award and replays sequential idempotent disbursement", async () => {
  const { db, app } = createSeededIntake("2026-04-15T12:00:00Z");
  const awardRes = await app.handle({
    method: "POST",
    url: "/api/awards",
    headers: { authorization: "Bearer key_ns_po" },
    body: { applicationId: "app_1", totalAmountCents: 4_000_000, trancheCount: 2 },
  });
  assert.equal(awardRes.status, 201);
  const awardId = (awardRes.body as { award: { id: string } }).award.id;

  const first = await app.handle({
    method: "POST",
    url: `/api/awards/${awardId}/disburse`,
    headers: { authorization: "Bearer key_ns_po", "idempotency-key": "idem_tranche_1" },
    body: { trancheIndex: 1, amountCents: 2_000_000 },
  });
  assert.equal(first.status, 201);

  const retry = await app.handle({
    method: "POST",
    url: `/api/awards/${awardId}/disburse`,
    headers: { authorization: "Bearer key_ns_po", "idempotency-key": "idem_tranche_1" },
    body: { trancheIndex: 1, amountCents: 2_000_000 },
  });
  assert.equal(retry.status, 200);
  assert.equal((retry.body as { replayed: boolean }).replayed, true);
  assert.equal(listDisbursementsForAward(db, awardId).length, 1);
});

test("imports committee decisions matching API payload schema", async () => {
  const { app } = createSeededIntake("2026-04-15T12:00:00Z");
  const res = await app.handle({
    method: "POST",
    url: "/api/cycles/cyc_spring/decisions/import",
    headers: { authorization: "Bearer key_ns_po" },
    body: {
      decisions: [
        {
          applicationId: "app_1",
          recommendation: "approve",
          grantAmountCents: 2_000_000,
          rationale: "Unanimous committee vote",
        },
      ],
    },
  });
  assert.equal(res.status, 201);
  assert.equal((res.body as { importedCount: number }).importedCount, 1);
});
