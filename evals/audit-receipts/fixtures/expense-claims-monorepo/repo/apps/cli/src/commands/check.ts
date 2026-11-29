import { evaluateClaim, formatMoney } from "@outlay/policy";
import type { ApiClient } from "../api-client.ts";
import { readClaimFile } from "../claim-file.ts";
import type { Io } from "../io.ts";

/** Checks a claim file against the company's policy without sending it. Uses the latest rates. */
export const check = async (client: ApiClient, io: Io, path: string): Promise<number> => {
  const file = readClaimFile(path, await io.readText(path));
  for (const error of file.errors) {
    io.err(error);
  }
  if (file.errors.length > 0) {
    return 1;
  }
  const { policy, rates } = await client.getPolicy();
  // Receipts aren't uploaded yet; any id marks a line as having one.
  const lines = file.payload.lines.map((line, index) => ({ ...line, receiptId: file.receipts.has(index + 1) ? index + 1 : null }));
  const result = evaluateClaim(lines, policy, { now: io.now(), ratesFor: () => rates?.table });
  for (const flag of result.flags) {
    io.err(`Line ${flag.line}: ${flag.message}`);
  }
  const total = formatMoney(result.totalMinor, result.currency);
  io.out(
    result.ok
      ? `OK: ${file.payload.lines.length} lines, ${total}, needs ${result.approvalsRequired} approval(s)`
      : `${result.flags.length} problem(s); fix them before submitting`,
  );
  return result.ok ? 0 : 1;
};
