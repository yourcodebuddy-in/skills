import type { Context } from "../http.ts";
import { listPayable, markPaid } from "../store/claims.ts";
import { getUser } from "../store/users.ts";

export interface PayoutRun {
  paid: number;
  skipped: number;
  failed: number;
}

/** Pays every approved claim to the employee's bank account. */
export const runPayouts = async (ctx: Pick<Context, "db" | "bank" | "log" | "now">): Promise<PayoutRun> => {
  const run: PayoutRun = { paid: 0, skipped: 0, failed: 0 };
  for (const claim of listPayable(ctx.db)) {
    const employee = getUser(ctx.db, claim.employee_id);
    if (!employee?.iban) {
      ctx.log.error("no bank account for payout", { claim: claim.number, employee: claim.employee_id });
      run.skipped += 1;
      continue;
    }
    try {
      const { reference } = await ctx.bank.transfer({
        iban: employee.iban,
        name: employee.name,
        amountMinor: claim.total_minor,
        currency: claim.currency,
        reference: claim.number,
      });
      markPaid(ctx.db, claim, reference, ctx.now());
      run.paid += 1;
    } catch (error) {
      ctx.log.error("payout failed", { claim: claim.number, error: String(error) });
      run.failed += 1;
    }
  }
  return run;
};
