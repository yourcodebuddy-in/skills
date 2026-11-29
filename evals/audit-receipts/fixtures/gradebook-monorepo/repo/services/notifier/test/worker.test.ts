import assert from "node:assert/strict";
import { test } from "node:test";
import { openState } from "../src/state.ts";
import { runDigest } from "../src/worker.ts";
import { fakeFeed, fakeMailbox, feedItem } from "./fakes.ts";

const now = () => new Date("2026-03-10T17:00:00Z");

test("reads every page and sends a digest and alerts", async () => {
  const items = [feedItem({ score: 90 }), feedItem({ score: 45 }), feedItem({ score: 78 })];
  const feed = fakeFeed(items);
  const mailbox = fakeMailbox();
  const state = openState(":memory:");
  const result = await runDigest({ state, passMark: 60, fetchFeed: feed.fetchFeed, send: mailbox.send, now }, "2026-03-10");
  assert.deepEqual(feed.calls, ["", "2"]);
  assert.deepEqual(result, { grades: 3, sent: 2 });
  assert.deepEqual(
    mailbox.sent.map((message) => message.key.split(":")[0]),
    ["digest", "alert"],
  );
  assert.equal(state.cursor(), "3");
});

test("a second run sends nothing new", async () => {
  const feed = fakeFeed([feedItem()]);
  const mailbox = fakeMailbox();
  const state = openState(":memory:");
  const deps = { state, passMark: 60, fetchFeed: feed.fetchFeed, send: mailbox.send, now };
  await runDigest(deps, "2026-03-10");
  const again = await runDigest(deps, "2026-03-11");
  assert.deepEqual(again, { grades: 0, sent: 0 });
  assert.equal(mailbox.sent.length, 1);
});

test("after a failed send, the next run sends only what's left", async () => {
  const items = [feedItem({ guardianEmails: ["a@home.example"] }), feedItem({ studentId: 8, studentName: "Sam Chen", guardianEmails: ["b@home.example"] })];
  const feed = fakeFeed(items, 10);
  const mailbox = fakeMailbox();
  const state = openState(":memory:");
  const deps = { state, passMark: 60, fetchFeed: feed.fetchFeed, send: mailbox.send, now };
  mailbox.failFor("b@home.example");
  await assert.rejects(runDigest(deps, "2026-03-10"), /mail API unavailable/);
  assert.equal(state.cursor(), "");
  mailbox.failFor(null);
  await runDigest(deps, "2026-03-10");
  assert.deepEqual(
    mailbox.sent.map((message) => message.to),
    ["a@home.example", "b@home.example"],
  );
});
