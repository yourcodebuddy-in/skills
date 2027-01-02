import assert from "node:assert/strict";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const { importScoresFromCsv } = await import(
  pathToFileURL(resolve(process.cwd(), "apps/reviewer-cli/src/commands/import-scores.ts")).href
);

const malformedCsv = [
  "application_id,reviewer_id,impact,feasibility,stewardship,equity,comment",
  "app_1,rev_1,85,80,90,85,Solid proposal",
  "app_2,rev_1,78,not_a_number,82,80,Row with invalid feasibility score",
].join("\n");

let caught = null;
try {
  importScoresFromCsv(malformedCsv, "2026-04-05T12:00:00Z");
} catch (err) {
  caught = err;
}

assert.ok(caught instanceof Error, "Expected malformed CSV to throw");
assert.equal(caught.message, "Import failed", "Expected generic unhelpful error message");
assert.equal(caught.cause, undefined, "Expected original cause to be dropped");
assert.doesNotMatch(caught.message, /row|feasibility|not_a_number|3/i);
