import type { Ctx } from "../context.ts";
import { readForm, RequestError, sendHtml, sendJson } from "../http.ts";
import { memberView, membersView, NOTIFY_CHOICES } from "../views/members.ts";

const PHONE = /^\+?[0-9 ()-]{7,20}$/;

const memberId = (ctx: Ctx): number => {
  const id = Number(ctx.params.id);
  if (!Number.isInteger(id) || id <= 0) {
    throw new RequestError(404, "There's no patron at this address.");
  }
  return id;
};

const loadMember = (ctx: Ctx) => {
  const member = ctx.store.members.get(ctx.staff.libraryId, memberId(ctx));
  if (!member) {
    throw new RequestError(404, "There's no patron at this address.");
  }
  return member;
};

export const renderMember = (ctx: Ctx, status: number, message: string | null, tone: "ok" | "error" = "ok"): void => {
  const member = loadMember(ctx);
  sendHtml(
    ctx.res,
    status,
    memberView(ctx.staff, {
      member,
      loans: ctx.store.loans.listOpenForMember(ctx.staff.libraryId, member.id),
      holds: ctx.store.holds.listForMember(member.id),
      fines: ctx.store.fines.unpaid(ctx.staff.libraryId, member.id),
      message,
      tone,
    }),
  );
};

export const membersPage = ({ res, url, staff, store }: Ctx): void => {
  const query = url.searchParams.get("q")?.trim() ?? "";
  const sort = url.searchParams.get("sort") ?? "name";
  const members = query ? store.members.search(staff.libraryId, query, sort) : [];
  sendHtml(res, 200, membersView(staff, query, sort, members));
};

export const memberPage = (ctx: Ctx): void => {
  renderMember(ctx, 200, null);
};

export const updateContact = async (ctx: Ctx): Promise<void> => {
  const member = loadMember(ctx);
  const form = await readForm(ctx.req);
  const email = form.get("email")?.trim() || null;
  const phone = form.get("phone")?.trim() || null;
  const notifyBy = form.get("notifyBy") ?? "email";

  if (!NOTIFY_CHOICES.some(([value]) => value === notifyBy)) {
    renderMember(ctx, 400, `"${notifyBy}" isn't a way we can send notices.`, "error");
    return;
  }
  if (phone && !PHONE.test(phone)) {
    renderMember(ctx, 400, `"${phone}" doesn't look like a phone number.`, "error");
    return;
  }
  if (notifyBy === "text" && !phone) {
    renderMember(ctx, 400, "Add a mobile number to send notices by text message.", "error");
    return;
  }
  if (notifyBy === "email" && !email) {
    renderMember(ctx, 400, "Add an email address to send notices by email.", "error");
    return;
  }
  ctx.store.members.updateContact(ctx.staff.libraryId, member.id, { email, phone, notifyBy });
  renderMember(ctx, 200, "Contact details saved.");
};

// Used by the self-service kiosks, which sign in with a staff account for their branch.
export const memberLoansJson = (ctx: Ctx): void => {
  sendJson(ctx.res, 200, { loans: ctx.store.loans.listOpenForMember(ctx.staff.libraryId, memberId(ctx)) });
};

export const memberHoldsJson = (ctx: Ctx): void => {
  sendJson(ctx.res, 200, { holds: ctx.store.holds.listForMember(memberId(ctx)) });
};
