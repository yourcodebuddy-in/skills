import { readFileSync } from "node:fs";
import type { PacketFormatter, ReviewPacket } from "@grant-review/core";
import { formatDeadlineLabel } from "../formatters/deadline-label.ts";

const SUPPORTED_FORMATS = new Set(["csv", "markdown"]);

export async function exportReviewPacket(
  packet: ReviewPacket,
  format: string,
  nowIso?: string,
): Promise<string> {
  if (!SUPPORTED_FORMATS.has(format)) {
    throw new RangeError(
      `Unsupported export format "${format}". Supported formats: ${Array.from(SUPPORTED_FORMATS).join(", ")}`,
    );
  }

  const specifier = `@grant-review/core/formatters/${format}`;
  const mod = (await import(specifier)) as { formatter: PacketFormatter };
  const rendered = mod.formatter.render(packet);

  if (format === "markdown" && nowIso) {
    const badge = formatDeadlineLabel(packet.deadlineDate, nowIso);
    return `${rendered}\nStatus: ${badge}\n`;
  }

  return rendered;
}

export async function runExportPacketFile(
  packetPath: string,
  format: string,
  nowIso?: string,
): Promise<string> {
  const raw = readFileSync(packetPath, "utf8");
  const packet = JSON.parse(raw) as ReviewPacket;
  return exportReviewPacket(packet, format, nowIso);
}
