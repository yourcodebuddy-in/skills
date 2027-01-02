import assert from "node:assert/strict";
import test from "node:test";
import {
  computeBpsShareCents, findPacketConflicts, formatUsdCents,
  hasConflictOfInterest, normalizeEin, parseUsdToCents, remainingCycleBudgetCents,
} from "../src/index.ts";
import type { ReviewPacket } from "../src/index.ts";

test("parses and formats integer USD cents", () => {
  assert.equal(parseUsdToCents("$12,500.50"), 1_250_050);
  assert.equal(parseUsdToCents("400"), 40_000);
  assert.equal(formatUsdCents(1_250_050), "$12,500.50");
  assert.equal(computeBpsShareCents(100_000, 1500), 15_000);
  assert.equal(remainingCycleBudgetCents(500_000, 125_000), 375_000);
});

test("detects conflicts by organization ID and normalized EIN", () => {
  assert.equal(normalizeEin("12-3456789"), "123456789");
  const declarations = [
    { reviewerId: "rev_1", ein: "12-3456789", reason: "Former board treasurer" },
    { reviewerId: "rev_2", organizationId: "org_river_health", reason: "Advisory panel" },
  ];
  const einMatch = hasConflictOfInterest("rev_1", { organizationId: "org_other", applicantEin: "123456789" }, declarations);
  assert.ok(einMatch);
  assert.equal(einMatch.reason, "Former board treasurer");
  assert.equal(hasConflictOfInterest("rev_1", { organizationId: "org_river_health", applicantEin: "98-7654321" }, declarations), null);
});

test("findPacketConflicts flags conflicted reviewer assignments", () => {
  const packet: ReviewPacket = {
    foundationId: "fnd_northstar", cycleId: "cyc_2026_spring", cycleName: "Spring 2026", deadlineDate: "2026-06-30",
    applications: [{
      id: "app_1", foundationId: "fnd_northstar", cycleId: "cyc_2026_spring", organizationId: "org_harbor",
      organizationName: "Harbor Arts", applicantEin: "123456789", title: "Studio Grants", programArea: "arts",
      requestedAmountCents: 2_500_000, submittedAt: "2026-03-10T14:00:00Z", status: "under_review",
    }],
    assignments: [{ applicationId: "app_1", reviewerId: "rev_1" }],
    conflicts: [{ reviewerId: "rev_1", ein: "12-3456789", reason: "Spouse employed" }],
    scores: [],
  };
  const matches = findPacketConflicts(packet);
  assert.equal(matches.length, 1);
  assert.equal(matches[0].matchedBy, "ein");
});
