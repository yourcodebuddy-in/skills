import { createHash } from "node:crypto";
import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import type { Db } from "../db.ts";

export interface Receipt {
  id: number;
  companyId: number;
  claimId: number;
  sha256: string;
  filename: string;
  contentType: string;
  size: number;
}

interface ReceiptRow {
  id: number;
  company_id: number;
  claim_id: number;
  sha256: string;
  filename: string;
  content_type: string;
  size: number;
}

const toReceipt = (row: ReceiptRow): Receipt => ({
  id: row.id,
  companyId: row.company_id,
  claimId: row.claim_id,
  sha256: row.sha256,
  filename: row.filename,
  contentType: row.content_type,
  size: row.size,
});

/** Where a receipt's bytes live: <dir>/ab/abcdef… by content hash. */
export const receiptPath = (dir: string, sha256: string): string => join(dir, sha256.slice(0, 2), sha256);

export const saveReceipt = (
  db: Db,
  dir: string,
  receipt: { companyId: number; claimId: number; filename: string; contentType: string; bytes: Buffer },
  now: Date,
): Receipt => {
  const sha256 = createHash("sha256").update(receipt.bytes).digest("hex");
  const path = receiptPath(dir, sha256);
  if (!existsSync(path)) {
    mkdirSync(join(dir, sha256.slice(0, 2)), { recursive: true });
    writeFileSync(path, receipt.bytes);
  }
  const row = db
    .prepare(
      `INSERT INTO receipts (company_id, claim_id, sha256, filename, content_type, size, created_at)
       VALUES (?, ?, ?, ?, ?, ?, ?) RETURNING *`,
    )
    .get(
      receipt.companyId,
      receipt.claimId,
      sha256,
      receipt.filename,
      receipt.contentType,
      receipt.bytes.length,
      now.toISOString(),
    ) as unknown as ReceiptRow;
  return toReceipt(row);
};

export const getReceipt = (db: Db, id: number): Receipt | undefined => {
  const row = db.prepare("SELECT * FROM receipts WHERE id = ?").get(id) as ReceiptRow | undefined;
  return row ? toReceipt(row) : undefined;
};

export const listClaimReceipts = (db: Db, claimId: number): Receipt[] =>
  (db.prepare("SELECT * FROM receipts WHERE claim_id = ? ORDER BY id").all(claimId) as unknown as ReceiptRow[]).map(
    toReceipt,
  );
