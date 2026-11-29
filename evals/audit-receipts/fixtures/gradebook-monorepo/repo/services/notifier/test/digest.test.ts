import assert from "node:assert/strict";
import { test } from "node:test";
import { buildDigests } from "../src/digest.ts";
import { feedItem } from "./fakes.ts";

test("one email lists all of a student's new grades", () => {
  const items = [feedItem({ score: 84, assignmentTitle: "Cell quiz" }), feedItem({ score: 71, assignmentTitle: "Lab report" })];
  const [digest, ...rest] = buildDigests(items, "2026-03-10");
  assert.equal(rest.length, 0);
  assert.equal(digest?.to, "lin.chen@home.example");
  assert.equal(digest?.subject, "New grades for Maya Chen, Tuesday 10 March");
  assert.match(digest!.text, /^2 new grades since yesterday:/);
  assert.match(digest!.text, /Maya Chen, Biology: Cell quiz 84% \(B\)/);
  assert.match(digest!.text, /Scores: 71%–84%/);
});

test("each guardian gets their own copy", () => {
  const digests = buildDigests([feedItem({ guardianEmails: ["a@home.example", "b@home.example"] })], "2026-03-10");
  assert.deepEqual(
    digests.map((digest) => digest.to),
    ["a@home.example", "b@home.example"],
  );
});

test("the key names the grades it covers", () => {
  const items = [feedItem(), feedItem()];
  const [digest] = buildDigests(items, "2026-03-10");
  assert.equal(digest?.key, `digest:lin.chen@home.example:${items[0]!.submissionId},${items[1]!.submissionId}`);
});

test("no grades, no emails", () => {
  assert.deepEqual(buildDigests([], "2026-03-10"), []);
});
