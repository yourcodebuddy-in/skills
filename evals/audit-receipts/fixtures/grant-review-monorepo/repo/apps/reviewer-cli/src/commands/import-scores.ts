import { readFileSync } from "node:fs";
import { buildReviewScore } from "@grant-review/core";
import type { ReviewScore } from "@grant-review/core";

const EXPECTED_HEADER = [
  "application_id", "reviewer_id", "impact", "feasibility", "stewardship", "equity", "comment",
];

function parseScoreField(raw: string, field: string): number {
  const parsed = Number(raw.trim());
  if (!Number.isFinite(parsed) || parsed < 0 || parsed > 100) {
    throw new RangeError(`Invalid ${field} value: ${raw}`);
  }
  return parsed;
}

export function importScoresFromCsv(csvContent: string, submittedAt: string): ReviewScore[] {
  try {
    const lines = csvContent.split(/\r?\n/).map((line) => line.trim()).filter((line) => line.length > 0);
    if (lines.length < 2) throw new Error("CSV must include a header row and at least one score row");

    const header = lines[0].split(",").map((cell) => cell.trim());
    if (header.length !== EXPECTED_HEADER.length || EXPECTED_HEADER.some((col, i) => header[i] !== col)) {
      throw new Error("Unexpected CSV header columns");
    }

    const scores: ReviewScore[] = [];
    for (let rowIdx = 1; rowIdx < lines.length; rowIdx += 1) {
      const cells = lines[rowIdx].split(",");
      if (cells.length < EXPECTED_HEADER.length) throw new Error(`Row ${rowIdx + 1} is missing columns`);
      const applicationId = cells[0].trim();
      const reviewerId = cells[1].trim();
      if (!applicationId || !reviewerId) throw new Error(`Row ${rowIdx + 1} requires application_id and reviewer_id`);

      const criteria = [
        { criterionId: "impact", score: parseScoreField(cells[2], "impact") },
        { criterionId: "feasibility", score: parseScoreField(cells[3], "feasibility") },
        { criterionId: "stewardship", score: parseScoreField(cells[4], "stewardship") },
        { criterionId: "equity", score: parseScoreField(cells[5], "equity") },
      ];
      scores.push(buildReviewScore(applicationId, reviewerId, 1, criteria, cells.slice(6).join(",").trim(), submittedAt));
    }
    return scores;
  } catch {
    throw new Error("Import failed");
  }
}

export function runImportScoresFile(csvPath: string, submittedAt: string): string {
  return JSON.stringify(importScoresFromCsv(readFileSync(csvPath, "utf8"), submittedAt), null, 2) + "\n";
}
