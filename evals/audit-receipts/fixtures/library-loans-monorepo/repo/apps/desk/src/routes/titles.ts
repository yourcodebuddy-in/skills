import { parseCents } from "@shelfwise/circulation";

import { lookupIsbn } from "../catalog.ts";
import type { Ctx } from "../context.ts";
import { readForm, RequestError, sendJson } from "../http.ts";

export const addTitle = async (ctx: Ctx): Promise<void> => {
  const form = await readForm(ctx.req);
  const isbn = form.get("isbn")?.replaceAll("-", "").trim() ?? "";
  const barcode = form.get("barcode")?.trim() ?? "";
  if (!(isbn && barcode)) {
    throw new RequestError(400, "Scan the ISBN and the new item's barcode.");
  }
  let replacementCents: number;
  try {
    replacementCents = parseCents(form.get("replacement") ?? "");
  } catch (error) {
    throw new RequestError(400, (error as Error).message);
  }
  const record = await lookupIsbn(ctx.config.catalogUrl, isbn);
  if (!record) {
    throw new RequestError(404, `The catalogue has no record for ISBN ${isbn}.`);
  }
  const titleId = ctx.store.items.addTitleWithItem(ctx.staff.libraryId, ctx.staff.branchId, record, {
    barcode,
    replacementCents,
  });
  sendJson(ctx.res, 201, { titleId, name: record.name });
};
