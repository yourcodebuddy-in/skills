import { formatCents, nextInQueue, overdueFine, readyHold } from "@shelfwise/circulation";

import type { Ctx } from "../context.ts";
import { readForm, sendHtml } from "../http.ts";
import { returnsView } from "../views/desk.ts";

export const returnsPage = ({ res, staff }: Ctx): void => {
  sendHtml(res, 200, returnsView(staff, null));
};

export const checkIn = async ({ req, res, staff, store, now, today }: Ctx): Promise<void> => {
  const form = await readForm(req);
  const barcode = form.get("barcode")?.trim() ?? "";
  const item = store.items.byBarcode(staff.libraryId, barcode);
  if (!item) {
    sendHtml(res, 404, returnsView(staff, { message: `No item has barcode ${barcode}.`, tone: "error" }));
    return;
  }

  const loan = store.loans.openForItem(item.id);
  if (!loan) {
    const shelf = item.status === "on-hold-shelf" ? "It's waiting on the hold shelf." : "Put it back on the shelf.";
    sendHtml(res, 200, returnsView(staff, { message: `${item.title} wasn't checked out. ${shelf}`, tone: "ok" }));
    return;
  }
  const loanBranch = store.branches.get(staff.libraryId, loan.branchId);
  const fine = loanBranch ? overdueFine(loan.dueOn, today, item.material, loanBranch.calendar) : 0;
  const next = nextInQueue(store.holds.waitingForTitle(item.titleId), item.titleId);
  const pickupBranch = next ? store.branches.get(staff.libraryId, next.pickupBranchId) : undefined;

  store.transaction(() => {
    store.loans.close(loan.id, today);
    if (fine > 0 && loan.memberId !== null) {
      store.fines.charge({
        libraryId: staff.libraryId,
        memberId: loan.memberId,
        loanId: loan.id,
        reason: "overdue",
        amountCents: fine,
        on: today,
      });
    }
    if (next) {
      const ready = readyHold(next, today);
      store.holds.markReady(ready, item.id);
      store.items.setStatus(item.id, "on-hold-shelf");
      store.outbox.enqueue(
        staff.libraryId,
        next.memberId,
        "hold-ready",
        { holdId: next.id, title: item.title, branch: pickupBranch?.name ?? "", pickupBy: ready.pickupBy ?? today },
        now,
      );
    } else {
      store.items.setStatus(item.id, "available");
    }
  });

  const parts = [`${item.title} is checked in.`];
  if (fine > 0) {
    parts.push(`Fine charged: ${formatCents(fine)}.`);
  }
  if (next) {
    parts.push(`Put it on the hold shelf for ${pickupBranch?.name ?? "pickup"}.`);
  }
  sendHtml(res, 200, returnsView(staff, { message: parts.join(" "), tone: "ok" }));
};
