import { checkEligibility, dueDate, FINE_BLOCK_CENTS, formatCents, formatDate } from "@shelfwise/circulation";
import type { Refusal } from "@shelfwise/circulation";

import type { Ctx } from "../context.ts";
import { readForm, sendHtml } from "../http.ts";
import { checkoutView } from "../views/desk.ts";

const UNAVAILABLE: Record<string, string> = {
  out: "is already checked out",
  lost: "is marked lost",
};

const REFUSALS: Record<Refusal, (owedCents: number) => string> = {
  "card-expired": () => "their card has expired",
  "fines-owed": (owedCents) => `they owe ${formatCents(owedCents)} (the limit is ${formatCents(FINE_BLOCK_CENTS)})`,
  "loan-limit": () => "they have as many items out as their card allows",
};

export const checkoutPage = ({ res, staff }: Ctx): void => {
  sendHtml(res, 200, checkoutView(staff, null));
};

export const checkout = async ({ req, res, staff, store, today }: Ctx): Promise<void> => {
  const form = await readForm(req);
  const card = form.get("card")?.trim() ?? "";
  const barcode = form.get("barcode")?.trim() ?? "";
  const refuse = (status: number, message: string) =>
    sendHtml(res, status, checkoutView(staff, { message, tone: "error" }));

  const member = store.members.byCard(staff.libraryId, card);
  if (!member) {
    refuse(404, `No patron has card ${card}.`);
    return;
  }
  const item = store.items.byBarcode(staff.libraryId, barcode);
  if (!item) {
    refuse(404, `No item has barcode ${barcode}.`);
    return;
  }
  const unavailable = UNAVAILABLE[item.status];
  if (unavailable) {
    refuse(409, `${item.title} ${unavailable}.`);
    return;
  }
  const hold = item.status === "on-hold-shelf" ? store.holds.readyForItem(item.id) : undefined;
  if (hold && hold.memberId !== member.id) {
    refuse(409, `${item.title} is on the hold shelf for another patron.`);
    return;
  }

  const owedCents = store.fines.owed(member.id);
  const eligibility = checkEligibility({ member, owedCents, openLoans: store.loans.countOpen(member.id), today });
  if (!eligibility.allowed) {
    const reasons = eligibility.reasons.map((reason) => REFUSALS[reason](owedCents));
    refuse(403, `${member.givenName} ${member.familyName} can't borrow: ${reasons.join("; ")}.`);
    return;
  }

  const branch = store.branches.get(staff.libraryId, staff.branchId);
  if (!branch) {
    refuse(500, "This desk's branch is missing from the database.");
    return;
  }
  const dueOn = dueDate(today, item.material, branch.calendar);
  store.transaction(() => {
    store.loans.create({
      libraryId: staff.libraryId,
      branchId: branch.id,
      itemId: item.id,
      memberId: member.id,
      checkedOutOn: today,
      dueOn,
    });
    store.items.setStatus(item.id, "out");
    if (hold) {
      store.holds.markCollected(hold.id);
    }
  });
  sendHtml(res, 200, checkoutView(staff, { message: `${item.title} is due back ${formatDate(dueOn)}.`, tone: "ok" }));
};
