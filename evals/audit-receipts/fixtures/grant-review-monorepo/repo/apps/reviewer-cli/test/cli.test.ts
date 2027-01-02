import assert from "node:assert/strict";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import type { ReviewPacket } from "@grant-review/core";
import { runCli } from "../src/cli.ts";
import { buildDecisionBatch } from "../src/commands/build-decisions.ts";
import { importScoresFromCsv } from "../src/commands/import-scores.ts";

function makeSamplePacket(): ReviewPacket {
  return {
    foundationId: "fnd_northstar",
    cycleId: "cyc_2026_spring",
    cycleName: "Spring 2026 Community Grants",
    deadlineDate: "2026-06-30",
    applications: [
      {
        id: "app_101", foundationId: "fnd_northstar", cycleId: "cyc_2026_spring",
        organizationId: "org_harbor", organizationName: "Harbor Arts", applicantEin: "12-3456789",
        title: "Youth Printmaking", programArea: "arts", requestedAmountCents: 2_500_000,
        submittedAt: "2026-03-10T14:00:00Z", status: "under_review",
      },
      {
        id: "app_102", foundationId: "fnd_northstar", cycleId: "cyc_2026_spring",
        organizationId: "org_valley", organizationName: "Valley Clinic", applicantEin: "98-7654321",
        title: "Mobile Dental Care", programArea: "health", requestedAmountCents: 4_000_000,
        submittedAt: "2026-03-11T16:00:00Z", status: "under_review",
      },
    ],
    assignments: [
      { applicationId: "app_101", reviewerId: "rev_1" },
      { applicationId: "app_102", reviewerId: "rev_2" },
    ],
    conflicts: [{ reviewerId: "rev_1", ein: "123456789", reason: "Board member" }],
    scores: [
      { applicationId: "app_101", reviewerId: "rev_2", revision: 1, overallScore: 88, criteria: [], comment: "", submittedAt: "2026-04-01T12:00:00Z" },
      { applicationId: "app_101", reviewerId: "rev_3", revision: 1, overallScore: 84, criteria: [], comment: "", submittedAt: "2026-04-02T12:00:00Z" },
      { applicationId: "app_101", reviewerId: "rev_4", revision: 1, overallScore: 86, criteria: [], comment: "", submittedAt: "2026-04-03T12:00:00Z" },
      { applicationId: "app_102", reviewerId: "rev_2", revision: 1, overallScore: 68, criteria: [], comment: "", submittedAt: "2026-04-01T12:00:00Z" },
      { applicationId: "app_102", reviewerId: "rev_3", revision: 1, overallScore: 70, criteria: [], comment: "", submittedAt: "2026-04-02T12:00:00Z" },
      { applicationId: "app_102", reviewerId: "rev_4", revision: 1, overallScore: 69, criteria: [], comment: "", submittedAt: "2026-04-03T12:00:00Z" },
    ],
  };
}

test("check-conflicts reports EIN conflicts in json output", async () => {
  const dir = mkdtempSync(join(tmpdir(), "grant-cli-test-"));
  try {
    const packetPath = join(dir, "packet.json");
    writeFileSync(packetPath, JSON.stringify(makeSamplePacket()));
    const res = await runCli(["check-conflicts", packetPath, "--json"]);
    assert.equal(res.exitCode, 0);
    const parsed = JSON.parse(res.stdout);
    assert.equal(parsed.conflictCount, 1);
    assert.equal(parsed.conflicts[0].matchedBy, "ein");
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("export-packet renders markdown and csv packets", async () => {
  const dir = mkdtempSync(join(tmpdir(), "grant-cli-export-"));
  try {
    const packetPath = join(dir, "packet.json");
    writeFileSync(packetPath, JSON.stringify(makeSamplePacket()));
    const md = await runCli(["export-packet", packetPath, "--format", "markdown"], "2026-06-20T12:00:00Z");
    assert.equal(md.exitCode, 0);
    assert.match(md.stdout, /# Review Packet: Spring 2026 Community Grants/);
    const csv = await runCli(["export-packet", packetPath, "--format", "csv"]);
    assert.equal(csv.exitCode, 0);
    assert.match(csv.stdout, /application_id,organization,title/);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("import-scores parses CSV score sheets and build-decisions allocates budget", () => {
  const csv = "application_id,reviewer_id,impact,feasibility,stewardship,equity,comment\napp_101,rev_2,90,85,80,90,Strong partner";
  const scores = importScoresFromCsv(csv, "2026-04-04T12:00:00Z");
  assert.equal(scores[0].overallScore, 87);
  const batch = buildDecisionBatch(makeSamplePacket(), 3_000_000, "2026-04-10T12:00:00Z");
  assert.equal(batch.decisions[0].recommendation, "fund");
  assert.equal(batch.decisions[0].awardCents, 2_500_000);
  assert.equal(batch.decisions[1].recommendation, "decline");
});
