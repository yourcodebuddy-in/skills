import assert from "node:assert/strict";
import { test } from "node:test";

import { sendPending } from "../src/dispatch.ts";
import { fakeGateway, queue, testDatabase } from "./helpers.ts";

const holdReady = { holdId: 1, title: "The Overstory", branch: "Main", pickupBy: "2026-03-17" };
const now = new Date("2026-03-10T04:30:00Z");

test("a patron who chose email gets an email", async () => {
  const db = testDatabase();
  const { gateway, sent } = fakeGateway();
  queue(db, 1, "hold-ready", holdReady);
  const counts = await sendPending(db, gateway, now);
  assert.equal(counts.sent, 1);
  assert.equal(sent[0]?.channel, "email");
  assert.equal(sent[0]?.to, "ada@example.org");
});

test("a patron who chose text messages gets an SMS", async () => {
  const db = testDatabase();
  const { gateway, sent } = fakeGateway();
  queue(db, 2, "hold-ready", holdReady);
  await sendPending(db, gateway, now);
  assert.deepEqual(sent, [
    { channel: "sms", to: "+1 312 555 0142", body: "The Overstory is ready at Main. Pick up by Tue, Mar 17." },
  ]);
});

test("a patron who chose text at the desk gets an SMS", async () => {
  const db = testDatabase();
  db.exec("UPDATE members SET notify_by = 'text' WHERE id = 2");
  const { gateway, sent } = fakeGateway();
  queue(db, 2, "hold-ready", holdReady);
  await sendPending(db, gateway, now);
  assert.ok(sent.every((message) => message.channel === "sms" && message.to === "+1 312 555 0142"));
});

test("each notice is sent once", async () => {
  const db = testDatabase();
  const { gateway, sent } = fakeGateway();
  queue(db, 1, "hold-ready", holdReady);
  await sendPending(db, gateway, now);
  await sendPending(db, gateway, now);
  assert.equal(sent.length, 1);
  const row = db.prepare("SELECT sent_at, outcome FROM outbox").get() as Record<string, string>;
  assert.equal(row.outcome, "sent");
});

test("a patron without the address their choice needs is recorded, not sent", async () => {
  const db = testDatabase();
  db.exec("UPDATE members SET email = NULL WHERE id = 1");
  const { gateway, sent } = fakeGateway();
  queue(db, 1, "hold-ready", holdReady);
  const counts = await sendPending(db, gateway, now);
  assert.equal(counts["no-address"], 1);
  assert.equal(sent.length, 0);
});

test("a notice the gateway refuses doesn't hold up the others", async () => {
  const db = testDatabase();
  const { gateway, sent } = fakeGateway(1);
  queue(db, 1, "hold-ready", holdReady);
  queue(db, 2, "hold-ready", holdReady);
  const counts = await sendPending(db, gateway, now);
  assert.equal(counts.failed, 1);
  assert.equal(counts.sent, 1);
  assert.equal(sent[0]?.to, "+1 312 555 0142");
  const outcomes = db.prepare("SELECT outcome FROM outbox ORDER BY id").all().map((row) => row.outcome);
  assert.deepEqual(outcomes, ["failed", "sent"]);
});
