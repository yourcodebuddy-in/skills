import assert from "node:assert/strict";
import { test } from "node:test";
import { validateEntry } from "./validate.ts";

test("accepts an entry with minutes or a duration", () => {
  const withMinutes = validateEntry({ date: "2026-03-09", minutes: 45, projectId: 3 });
  assert.deepEqual(withMinutes, {
    ok: true,
    value: { date: "2026-03-09", minutes: 45, projectId: 3, description: "", billable: true },
  });
  const withDuration = validateEntry({ date: "2026-03-09", duration: "1:15", projectId: 3, billable: false });
  assert.equal(withDuration.ok && withDuration.value.minutes, 75);
});

test("lists every field that is wrong", () => {
  const result = validateEntry({ date: "09/03/2026", minutes: 0, projectId: "3", billable: "yes" });
  assert.equal(result.ok, false);
  assert.deepEqual(
    !result.ok && result.issues.map((issue) => issue.field),
    ["date", "minutes", "projectId", "billable"],
  );
});

test("caps an entry at a day", () => {
  assert.equal(validateEntry({ date: "2026-03-09", minutes: 1441, projectId: 3 }).ok, false);
  assert.equal(validateEntry({ date: "2026-03-09", minutes: 1440, projectId: 3 }).ok, true);
});

test("refuses anything that isn't an object", () => {
  assert.equal(validateEntry(null).ok, false);
  assert.equal(validateEntry("2026-03-09").ok, false);
});
