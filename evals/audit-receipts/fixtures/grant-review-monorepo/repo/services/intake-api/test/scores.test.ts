import assert from "node:assert/strict";
import test from "node:test";
import { getAllScoreRevisionsForApplication } from "../src/store/score-store.ts";
import { createSeededIntake } from "./helpers.ts";

const VALID_CRITERIA = [
  { criterionId: "impact", score: 85 },
  { criterionId: "feasibility", score: 80 },
  { criterionId: "stewardship", score: 90 },
  { criterionId: "equity", score: 85 },
];

test("appends score revisions and blocks conflicted reviewers by normalized EIN", async () => {
  const { db, app } = createSeededIntake();
  const rev1 = await app.handle({
    method: "POST",
    url: "/api/applications/app_1/scores",
    headers: { authorization: "Bearer key_rev1" },
    body: { criteria: VALID_CRITERIA, comment: "Initial score" },
  });
  assert.equal(rev1.status, 201);

  const rev2 = await app.handle({
    method: "POST",
    url: "/api/applications/app_1/scores",
    headers: { authorization: "Bearer key_rev1" },
    body: {
      criteria: [
        { criterionId: "impact", score: 95 },
        { criterionId: "feasibility", score: 90 },
        { criterionId: "stewardship", score: 90 },
        { criterionId: "equity", score: 90 },
      ],
      comment: "Post-panel calibration",
    },
  });
  assert.equal(rev2.status, 201);

  const revisions = getAllScoreRevisionsForApplication(db, "app_1");
  assert.equal(revisions.length, 2);
  assert.equal(revisions[1].revision, 2);

  const blocked = await app.handle({
    method: "POST",
    url: "/api/applications/app_1/scores",
    headers: { authorization: "Bearer key_rev2" },
    body: { criteria: VALID_CRITERIA, comment: "Should be blocked" },
  });
  assert.equal(blocked.status, 409);
});

test("rejects score submissions when cycle is closed", async () => {
  const { db, app } = createSeededIntake();
  db.prepare(`UPDATE cycles SET status = 'closed' WHERE id = 'cyc_spring'`).run();

  const res = await app.handle({
    method: "POST",
    url: "/api/applications/app_1/scores",
    headers: { authorization: "Bearer key_rev1" },
    body: { criteria: [], comment: "Late submission" },
  });
  assert.notEqual(res.status, 201);
});
