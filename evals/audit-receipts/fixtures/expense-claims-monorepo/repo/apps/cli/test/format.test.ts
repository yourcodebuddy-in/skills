import assert from "node:assert/strict";
import { test } from "node:test";
import { claimsTable, formatDate, table } from "../src/format.ts";
import { fakeApi } from "./fake-api.ts";

test("formats dates as day, month and year", () => {
  assert.equal(formatDate(Date.parse("2026-03-04T09:30:00Z")), "4 Mar 2026");
});

test("lines up columns", () => {
  assert.equal(table([["a", "bbb"], ["cccc", "d"]]), "a     bbb\ncccc  d");
});

test("shows claims with their submission day and approvals", () => {
  const { summary } = fakeApi();
  const text = claimsTable([
    summary({ status: "submitted", totalMinor: 60_000, submittedAt: Date.parse("2026-03-04T09:30:00Z"), approvals: 1, approvalsRequired: 2 }),
    summary({ number: "EXP-00008", title: "Draft", status: "draft" }),
  ]);
  const [header, first, second] = text.split("\n");
  assert.match(header ?? "", /^Claim\s+Submitted\s+Title\s+Total\s+Status$/);
  assert.match(first ?? "", /EXP-00007\s+4 Mar 2026\s+Hamburg trip\s+€600\.00\s+submitted \(1\/2\)/);
  assert.match(second ?? "", /EXP-00008\s+-\s+Draft\s+€0\.00\s+draft/);
});
