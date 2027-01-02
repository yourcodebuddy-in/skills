import { parseCliArgs, readBooleanFlag, readStringFlag } from "./args.ts";
import { runBuildDecisionsFile } from "./commands/build-decisions.ts";
import { runCheckConflictsFile } from "./commands/check-conflicts.ts";
import { runExportPacketFile } from "./commands/export-packet.ts";
import { runImportScoresFile } from "./commands/import-scores.ts";

export interface CliRunResult {
  exitCode: number;
  stdout: string;
  stderr: string;
}

const HELP_TEXT = [
  "Usage: grant-review <command> [args] [flags]",
  "  check-conflicts <packet.json> [--strict] [--json]",
  "  import-scores <scores.csv>",
  "  export-packet <packet.json> --format <csv|markdown>",
  "  build-decisions <packet.json> --budget-cents <cents>",
].join("\n") + "\n";

export async function runCli(
  argv: readonly string[],
  nowIso = new Date().toISOString(),
): Promise<CliRunResult> {
  const parsed = parseCliArgs(argv);
  try {
    switch (parsed.command) {
      case "help":
      case "--help":
      case "-h":
        return { exitCode: 0, stdout: HELP_TEXT, stderr: "" };
      case "check-conflicts": {
        const packetPath = parsed.positionals[0];
        if (!packetPath) return { exitCode: 1, stdout: "", stderr: "Missing required argument: <packet.json>\n" };
        const result = runCheckConflictsFile(packetPath, {
          strict: readBooleanFlag(parsed.flags, "strict"),
          json: readBooleanFlag(parsed.flags, "json"),
        });
        return { exitCode: 0, stdout: result.output, stderr: "" };
      }
      case "import-scores": {
        const csvPath = parsed.positionals[0];
        if (!csvPath) return { exitCode: 1, stdout: "", stderr: "Missing required argument: <scores.csv>\n" };
        return { exitCode: 0, stdout: runImportScoresFile(csvPath, nowIso), stderr: "" };
      }
      case "export-packet": {
        const packetPath = parsed.positionals[0];
        if (!packetPath) return { exitCode: 1, stdout: "", stderr: "Missing required argument: <packet.json>\n" };
        const format = readStringFlag(parsed.flags, "format", "csv") ?? "csv";
        return { exitCode: 0, stdout: await runExportPacketFile(packetPath, format, nowIso), stderr: "" };
      }
      case "build-decisions": {
        const packetPath = parsed.positionals[0];
        const budgetRaw = readStringFlag(parsed.flags, "budget-cents");
        if (!packetPath || !budgetRaw) {
          return { exitCode: 1, stdout: "", stderr: "Usage: grant-review build-decisions <packet.json> --budget-cents <cents>\n" };
        }
        return { exitCode: 0, stdout: runBuildDecisionsFile(packetPath, Number(budgetRaw), nowIso), stderr: "" };
      }
      default:
        return { exitCode: 1, stdout: "", stderr: `Unknown command: ${parsed.command}\n${HELP_TEXT}` };
    }
  } catch (err) {
    return { exitCode: 1, stdout: "", stderr: `${err instanceof Error ? err.message : String(err)}\n` };
  }
}
