import { formatMoney } from "@outlay/policy";
import type { Db } from "../db.ts";
import { getClaimById } from "../store/claims.ts";
import { getUser, listUsersByRole, type User } from "../store/users.ts";

// Notifications are rows in the `notifications` table. The mailer job sends them and sets `sent_at`.

const enqueue = (db: Db, user: User, subject: string, body: string, now: Date): void => {
  db.prepare("INSERT INTO notifications (user_id, subject, body, created_at) VALUES (?, ?, ?, ?)").run(
    user.id,
    subject,
    body,
    now.toISOString(),
  );
};

/** Tells the people who can approve a claim that it's waiting for them. */
export const notifyApprovers = (db: Db, claimId: number, now: Date): void => {
  const claim = getClaimById(db, claimId);
  if (!claim) {
    return;
  }
  const employee = getUser(db, claim.employee_id);
  const roles: User["role"][] = claim.approvals_required > 1 ? ["manager", "finance"] : ["manager"];
  const total = formatMoney(claim.total_minor, claim.currency);
  for (const approver of listUsersByRole(db, claim.company_id, roles)) {
    if (approver.id !== claim.employee_id) {
      enqueue(db, approver, `${claim.number} needs your approval`, `${employee?.name} claimed ${total} for "${claim.title}".`, now);
    }
  }
};

/** Tells the employee what happened to their claim. */
export const notifyEmployee = (db: Db, claimId: number, subject: string, body: string, now: Date): void => {
  const claim = getClaimById(db, claimId);
  const employee = claim ? getUser(db, claim.employee_id) : undefined;
  if (employee) {
    enqueue(db, employee, subject, body, now);
  }
};
