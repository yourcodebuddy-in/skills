import type { Ctx } from "../context.ts";
import { readForm } from "../http.ts";
import { renderMember } from "./members.ts";

export const payFine = async (ctx: Ctx): Promise<void> => {
  const form = await readForm(ctx.req);
  const fineId = Number(form.get("fineId"));
  const cents = Math.floor(Number(form.get("amount")) * 100);
  if (!Number.isFinite(cents) || cents <= 0) {
    renderMember(ctx, 400, "Enter the amount paid, such as 4.10.", "error");
    return;
  }
  const member = ctx.store.members.get(ctx.staff.libraryId, Number(ctx.params.id));
  if (!(member && ctx.store.fines.pay(ctx.staff.libraryId, member.id, fineId, cents))) {
    renderMember(ctx, 404, "That fine isn't on this patron's account.", "error");
    return;
  }
  renderMember(ctx, 200, "Payment recorded.");
};
