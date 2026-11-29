import { queuePositions } from "@shelfwise/circulation";

import type { Ctx } from "../context.ts";
import { readForm, RequestError, sendHtml } from "../http.ts";
import { holdsView } from "../views/holds.ts";

const PAGE_SIZE = 100;

const showHolds = (ctx: Ctx, pageNumber: number, message: string | null): void => {
  const holds = ctx.store.holds.listActive(ctx.staff.libraryId);
  const positions = queuePositions(holds);
  const pages = Math.max(1, Math.ceil(holds.length / PAGE_SIZE));
  const current = Math.min(Math.max(1, pageNumber), pages);
  const rows = holds
    .slice((current - 1) * PAGE_SIZE, current * PAGE_SIZE)
    .map((hold) => ({ ...hold, position: positions.get(hold.id) ?? null }));
  sendHtml(ctx.res, 200, holdsView(ctx.staff, rows, current, pages, message));
};

export const holdsPage = (ctx: Ctx): void => {
  showHolds(ctx, Number(ctx.url.searchParams.get("page") ?? 1) || 1, null);
};

export const placeHold = async (ctx: Ctx): Promise<void> => {
  const form = await readForm(ctx.req);
  const member = ctx.store.members.byCard(ctx.staff.libraryId, form.get("card")?.trim() ?? "");
  if (!member) {
    throw new RequestError(404, `No patron has card ${form.get("card") ?? ""}.`);
  }
  const titleId = Number(form.get("titleId"));
  const title = ctx.store.items.titleInLibrary(ctx.staff.libraryId, titleId);
  if (!title) {
    throw new RequestError(404, `This library has no title number ${form.get("titleId") ?? ""}.`);
  }
  ctx.store.holds.place({
    libraryId: ctx.staff.libraryId,
    titleId,
    memberId: member.id,
    pickupBranchId: ctx.staff.branchId,
    placedAt: ctx.now.toISOString(),
  });
  showHolds(ctx, 1, `Hold placed on ${title} for ${member.givenName} ${member.familyName}.`);
};
