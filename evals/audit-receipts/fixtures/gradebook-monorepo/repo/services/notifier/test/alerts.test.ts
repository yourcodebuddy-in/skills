import assert from "node:assert/strict";
import { test } from "node:test";
import { alertsFor } from "../src/alerts.ts";
import { feedItem } from "./fakes.ts";

test("alerts every guardian when a score is under the pass mark", () => {
  const item = feedItem({ score: 52, guardianEmails: ["a@home.example", "b@home.example"] });
  const alerts = alertsFor([item], 60);
  assert.deepEqual(
    alerts.map((alert) => alert.to),
    ["a@home.example", "b@home.example"],
  );
  assert.match(alerts[0]!.text, /scored 52% \(F\)/);
});

test("no alert at or over the pass mark", () => {
  assert.deepEqual(alertsFor([feedItem({ score: 60 }), feedItem({ score: 91 })], 60), []);
});

test("alert keys differ when a grade is changed", () => {
  const first = feedItem({ score: 40 });
  const regraded = { ...first, score: 45, gradedAt: "2026-03-12T09:00:00.000Z" };
  assert.notEqual(alertsFor([first], 60)[0]!.key, alertsFor([regraded], 60)[0]!.key);
});
