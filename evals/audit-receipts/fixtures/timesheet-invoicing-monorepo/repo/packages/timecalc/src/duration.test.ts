import assert from "node:assert/strict";
import { test } from "node:test";
import { formatDuration, parseDuration } from "./duration.ts";

test("reads clock times", () => {
  assert.equal(parseDuration("1:30"), 90);
  assert.equal(parseDuration("0:05"), 5);
  assert.equal(parseDuration("12:00"), 720);
});

test("reads decimal hours", () => {
  assert.equal(parseDuration("1.5"), 90);
  assert.equal(parseDuration("0.25"), 15);
  assert.equal(parseDuration("2"), 120);
});

test("reads hours and minutes with units", () => {
  assert.equal(parseDuration("1h 30m"), 90);
  assert.equal(parseDuration("45m"), 45);
  assert.equal(parseDuration("2h"), 120);
  assert.equal(parseDuration(" 1H30M "), 90);
});

test("returns null for text that isn't a duration", () => {
  assert.equal(parseDuration(""), null);
  assert.equal(parseDuration("soon"), null);
  assert.equal(parseDuration("1:75"), null);
  assert.equal(parseDuration("-1"), null);
});

test("formats minutes as h:mm", () => {
  assert.equal(formatDuration(90), "1:30");
  assert.equal(formatDuration(5), "0:05");
  assert.equal(formatDuration(600), "10:00");
});

test("formats durations for timesheets", () => {
  assert.equal(formatDuration(90), "1:30");
  assert.equal(formatDuration(5), "0:05");
  assert.equal(formatDuration(600), "10:00");
});

test("formatting and parsing agree", () => {
  for (const minutes of [1, 59, 60, 61, 135, 1439]) {
    assert.equal(parseDuration(formatDuration(minutes)), minutes);
  }
});
