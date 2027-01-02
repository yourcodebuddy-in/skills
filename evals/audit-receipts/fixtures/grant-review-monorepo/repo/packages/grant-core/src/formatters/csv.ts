import { formatUsdCents } from "../money.ts";
import { summarizeApplicationScores } from "../scoring.ts";
import type { PacketFormatter, ReviewPacket } from "../types.ts";

function escapeCsvCell(value: string): string {
  const safe = /^[=+\-@\t\r]/.test(value) ? `'${value}` : value;
  if (/[",\n\r]/.test(safe)) {
    return `"${safe.replaceAll('"', '""')}"`;
  }
  return safe;
}

export function renderPacketCsv(packet: ReviewPacket): string {
  const header = [
    "application_id",
    "organization",
    "title",
    "program_area",
    "requested_usd",
    "review_count",
    "average_score",
  ].join(",");

  const rows = packet.applications.map((app) => {
    const summary = summarizeApplicationScores(app.id, packet.scores);
    return [
      escapeCsvCell(app.id),
      escapeCsvCell(app.organizationName),
      escapeCsvCell(app.title),
      escapeCsvCell(app.programArea),
      escapeCsvCell(formatUsdCents(app.requestedAmountCents)),
      String(summary.count),
      summary.average.toFixed(2),
    ].join(",");
  });

  return [header, ...rows].join("\n") + "\n";
}

export const formatter: PacketFormatter = {
  format: "csv",
  render: renderPacketCsv,
};
