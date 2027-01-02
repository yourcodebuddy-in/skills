import { readFileSync } from "node:fs";
import { findPacketConflicts } from "@grant-review/core";
import type { ConflictMatch, ReviewPacket } from "@grant-review/core";

export interface CheckConflictsOptions {
  strict?: boolean;
  json?: boolean;
}

export interface CheckConflictsResult {
  exitCode: number;
  conflicts: ConflictMatch[];
  output: string;
}

export function checkPacketConflicts(
  packet: ReviewPacket,
  options: CheckConflictsOptions = {},
): CheckConflictsResult {
  const conflicts = findPacketConflicts(packet);
  const exitCode = options.strict && conflicts.length > 0 ? 2 : 0;

  if (options.json) {
    return {
      exitCode,
      conflicts,
      output: JSON.stringify({ cycleId: packet.cycleId, conflictCount: conflicts.length, conflicts }, null, 2) + "\n",
    };
  }
  if (conflicts.length === 0) {
    return { exitCode, conflicts, output: `No reviewer conflicts found for cycle ${packet.cycleId}.\n` };
  }
  const lines = [
    `Conflicts found for cycle ${packet.cycleId}: ${conflicts.length}`,
    ...conflicts.map((c) => `- reviewer=${c.reviewerId} application=${c.applicationId} matched=${c.matchedBy} (${c.reason})`),
  ];
  return { exitCode, conflicts, output: lines.join("\n") + "\n" };
}

export function runCheckConflictsFile(packetPath: string, options: CheckConflictsOptions = {}): CheckConflictsResult {
  return checkPacketConflicts(JSON.parse(readFileSync(packetPath, "utf8")) as ReviewPacket, options);
}
