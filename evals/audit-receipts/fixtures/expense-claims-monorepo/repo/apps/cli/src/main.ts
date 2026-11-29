#!/usr/bin/env -S node --conditions=@outlay/source
import { parseArgs } from "node:util";
import { ApiError, createClient } from "./api-client.ts";
import { check } from "./commands/check.ts";
import { exportClaims } from "./commands/export.ts";
import { list } from "./commands/list.ts";
import { submit } from "./commands/submit.ts";
import { type Io, processIo } from "./io.ts";

const USAGE = `Usage: outlay <command> [options]

Commands:
  check <file.csv>     Check a claim file against your company's policy
  submit <file.csv>    Create a claim from a file, attach its receipts and submit it
  list                 List claims (--status, --sort)
  export               Download approved claims (--month YYYY-MM, or --from and --to; --format; --out)

Options:
  --api <url>          The Outlay API (default: $OUTLAY_API_URL)
  --token <token>      Your API token (default: $OUTLAY_TOKEN)
  -h, --help           Show this help`;

export const main = async (argv: readonly string[], io: Io = processIo()): Promise<number> => {
  const { values, positionals } = parseArgs({
    args: [...argv],
    allowPositionals: true,
    strict: false,
    options: {
      api: { type: "string" },
      token: { type: "string" },
      status: { type: "string" },
      sort: { type: "string" },
      month: { type: "string" },
      from: { type: "string" },
      to: { type: "string" },
      format: { type: "string" },
      out: { type: "string" },
      help: { type: "boolean", short: "h" },
    },
  });
  const option = (name: string): string | undefined => (typeof values[name] === "string" ? (values[name] as string) : undefined);
  const [command, file] = positionals;

  if (values.help || !command) {
    io.out(USAGE);
    return command || values.help ? 0 : 2;
  }

  const baseUrl = option("api") ?? io.env.OUTLAY_API_URL;
  const token = option("token") ?? io.env.OUTLAY_TOKEN;
  if (!(baseUrl && token)) {
    io.err("Set OUTLAY_API_URL and OUTLAY_TOKEN, or pass --api and --token.");
    return 2;
  }
  const client = createClient({ baseUrl, token, fetch: io.fetch });

  try {
    if ((command === "check" || command === "submit") && !file) {
      io.err(`Usage: outlay ${command} <file.csv>`);
      return 2;
    }
    switch (command) {
      case "check":
        return await check(client, io, file as string);
      case "submit":
        return await submit(client, io, file as string);
      case "list":
        return await list(client, io, { status: option("status"), sort: option("sort") });
      case "export":
        return await exportClaims(client, io, {
          month: option("month"),
          from: option("from"),
          to: option("to"),
          format: option("format"),
          out: option("out"),
        });
      default:
        io.err(`Unknown command "${command}".\n\n${USAGE}`);
        return 2;
    }
  } catch (error) {
    if (error instanceof ApiError) {
      io.err(`The API said: ${error.message} (${error.code}, HTTP ${error.status})`);
      return 1;
    }
    throw error;
  }
};

if (import.meta.main) {
  process.exitCode = await main(process.argv.slice(2));
}
