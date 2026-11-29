import { dirname, extname, join } from "node:path";
import { formatMoney } from "@outlay/policy";
import { type ApiClient, ApiError } from "../api-client.ts";
import { readClaimFile } from "../claim-file.ts";
import type { Io } from "../io.ts";

const TYPES: Readonly<Record<string, string>> = {
  ".heic": "image/heic",
  ".jpeg": "image/jpeg",
  ".jpg": "image/jpeg",
  ".pdf": "application/pdf",
  ".png": "image/png",
};

/** Creates a claim from a CSV file, attaches its receipts and submits it. */
export const submit = async (client: ApiClient, io: Io, path: string): Promise<number> => {
  const file = readClaimFile(path, await io.readText(path));
  for (const error of file.errors) {
    io.err(error);
  }
  if (file.errors.length > 0) {
    return 1;
  }

  const claim = await client.createClaim(file.payload);
  for (const [line, receipt] of file.receipts) {
    const type = TYPES[extname(receipt).toLowerCase()];
    if (!type) {
      io.err(`Line ${line}: receipts must be PDF, JPEG, PNG or HEIC files (${receipt})`);
      return 1;
    }
    const bytes = await io.readBytes(join(dirname(path), receipt));
    await client.uploadReceipt(claim.id, line, { name: receipt, type, bytes });
  }

  try {
    const result = await client.submitClaim(claim.id);
    io.out(`Submitted ${result.claim.number} for ${formatMoney(result.claim.totalMinor, result.claim.currency)}`);
    return 0;
  } catch (error) {
    if (error instanceof ApiError && error.status === 422) {
      const { flags = [] } = error.details as { flags?: { line: number; message: string }[] };
      for (const flag of flags) {
        io.err(`Line ${flag.line}: ${flag.message}`);
      }
      io.err(`${claim.number} was saved as a draft. Fix the file and run "outlay submit" again.`);
      return 1;
    }
    throw error;
  }
};
