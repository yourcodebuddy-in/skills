import { formatUsdCents } from "../money.ts";
import { evaluateQuorum } from "../quorum.ts";
import { summarizeApplicationScores } from "../scoring.ts";
import type { PacketFormatter, ReviewPacket } from "../types.ts";

function escapeMdCell(value: string): string {
  return value.replaceAll("|", "\\|").replaceAll("\n", " ");
}

export function renderPacketMarkdown(packet: ReviewPacket): string {
  const lines: string[] = [
    `# Review Packet: ${packet.cycleName}`,
    "",
    `- Foundation: \`${packet.foundationId}\``,
    `- Cycle: \`${packet.cycleId}\``,
    `- Deadline: ${packet.deadlineDate}`,
    `- Applications: ${packet.applications.length}`,
    "",
    "| Application | Organization | Requested | Reviews | Avg Score | Quorum |",
    "| --- | --- | ---: | ---: | ---: | --- |",
  ];

  for (const app of packet.applications) {
    const summary = summarizeApplicationScores(app.id, packet.scores);
    const quorum = evaluateQuorum(app.id, packet.scores);
    lines.push(
      `| ${escapeMdCell(app.id)} | ${escapeMdCell(app.organizationName)} | ${formatUsdCents(app.requestedAmountCents)} | ${summary.count} | ${summary.average.toFixed(1)} | ${quorum.ready ? "Ready" : "Pending"} |`,
    );
  }

  return lines.join("\n") + "\n";
}

export const formatter: PacketFormatter = {
  format: "markdown",
  render: renderPacketMarkdown,
};
