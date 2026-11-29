import { readFileSync } from "node:fs";
import { basename } from "node:path";
import { type Handler, HttpError, idParam, json, type Route } from "../http.ts";
import { setLineReceipt } from "../store/claims.ts";
import { getReceipt, receiptPath, saveReceipt } from "../store/receipts.ts";
import { getOwnClaim, getVisibleClaim } from "./claims.ts";

const CONTENT_TYPES = new Set(["application/pdf", "image/jpeg", "image/png", "image/heic"]);
const UNSAFE_FILENAME = /[^\w.\- ]+/g;

const upload: Handler = (ctx, req) => {
  const claim = getOwnClaim(ctx, req, ["draft", "rejected"]);
  const lineNo = Number(req.query.get("line"));
  if (!Number.isSafeInteger(lineNo) || lineNo < 1) {
    throw new HttpError(400, "line_required", "Say which line the receipt is for with ?line=<number>");
  }
  const contentType = (req.headers["content-type"] ?? "").split(";")[0]?.trim() ?? "";
  if (!CONTENT_TYPES.has(contentType)) {
    throw new HttpError(415, "unsupported_type", `Receipts must be one of: ${[...CONTENT_TYPES].join(", ")}`);
  }
  if (req.body.length === 0 || req.body.length > ctx.config.maxReceiptBytes) {
    throw new HttpError(413, "bad_size", `Receipts must be between 1 byte and ${ctx.config.maxReceiptBytes} bytes`);
  }
  const filename = basename(req.headers["x-filename"] ?? "receipt").replace(UNSAFE_FILENAME, "_").slice(0, 120);
  const receipt = saveReceipt(
    ctx.db,
    ctx.config.receiptsDir,
    { companyId: claim.company_id, claimId: claim.id, filename, contentType, bytes: req.body },
    ctx.now(),
  );
  if (!setLineReceipt(ctx.db, claim.id, lineNo, receipt.id)) {
    throw new HttpError(404, "not_found", `The claim has no line ${lineNo}`);
  }
  return json(201, { receipt: { id: receipt.id, filename: receipt.filename, size: receipt.size, line: lineNo } });
};

const download: Handler = (ctx, req) => {
  getVisibleClaim(ctx, req);
  const receipt = getReceipt(ctx.db, idParam(req, "receiptId"));
  if (!receipt) {
    throw new HttpError(404, "not_found", "No such receipt");
  }
  return {
    status: 200,
    headers: {
      "content-type": receipt.contentType,
      "content-disposition": `attachment; filename="${receipt.filename}"`,
      "cache-control": "private, no-store",
    },
    body: readFileSync(receiptPath(ctx.config.receiptsDir, receipt.sha256)),
  };
};

export const receiptRoutes: Route[] = [
  { method: "POST", path: "/claims/:id/receipts", handler: upload },
  { method: "GET", path: "/claims/:id/receipts/:receiptId", handler: download },
];
