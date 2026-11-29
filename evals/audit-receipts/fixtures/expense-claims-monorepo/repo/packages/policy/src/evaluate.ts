import { convertMinor, type RateTable } from "./currency.ts";
import { daysBetween, isIsoDate, todayIso } from "./dates.ts";
import { formatMoney } from "./money.ts";
import type { Category, CurrencyCode, ExpenseLine, Policy } from "./types.ts";

export type PolicyFlagCode =
  | "invalid_date"
  | "future_date"
  | "too_old"
  | "no_rate"
  | "receipt_missing"
  | "over_daily_limit";

export interface PolicyFlag {
  code: PolicyFlagCode;
  /** 1-based line number. */
  line: number;
  message: string;
}

export interface LineEvaluation {
  line: number;
  /** The line's amount in the policy currency. */
  amountMinor: number;
  /** Policy currency units per unit of the line's currency. */
  rate: number;
}

export interface ClaimEvaluation {
  currency: CurrencyCode;
  totalMinor: number;
  lines: LineEvaluation[];
  flags: PolicyFlag[];
  approvalsRequired: 1 | 2;
  ok: boolean;
}

export interface EvaluateOptions {
  now: Date;
  /** The rate table for a day, for lines in another currency. */
  ratesFor?: (date: string) => RateTable | undefined;
}

const dayKey = (date: string, category: Category): string => `${date}|${category}`;

const checkDate = (line: ExpenseLine, number: number, today: string, policy: Policy): PolicyFlag | undefined => {
  if (!isIsoDate(line.date)) {
    return { code: "invalid_date", line: number, message: `"${line.date}" is not a date (YYYY-MM-DD)` };
  }
  if (line.date > today) {
    return { code: "future_date", line: number, message: `${line.date} is in the future` };
  }
  if (daysBetween(line.date, today) > policy.maxAgeDays) {
    return {
      code: "too_old",
      line: number,
      message: `${line.date} is more than ${policy.maxAgeDays} days ago`,
    };
  }
  return undefined;
};

/**
 * Checks a claim's lines against a policy. Never throws for bad line data: every problem becomes a flag,
 * and the claim may be submitted only when `ok` is true.
 */
export const evaluateClaim = (
  lines: readonly ExpenseLine[],
  policy: Policy,
  { now, ratesFor }: EvaluateOptions,
): ClaimEvaluation => {
  const today = todayIso(now);
  const flags: PolicyFlag[] = [];
  const evaluated: LineEvaluation[] = [];
  const perDay = new Map<string, { total: number; lines: number[] }>();

  for (const [index, line] of lines.entries()) {
    const number = index + 1;
    const dateFlag = checkDate(line, number, today, policy);
    if (dateFlag) {
      flags.push(dateFlag);
    }
    const converted = isIsoDate(line.date)
      ? convertMinor(line.amountMinor, line.currency, policy.currency, ratesFor?.(line.date))
      : undefined;
    if (!converted) {
      if (!dateFlag) {
        flags.push({ code: "no_rate", line: number, message: `No ${line.currency} rate for ${line.date}` });
      }
      evaluated.push({ line: number, amountMinor: 0, rate: 0 });
      continue;
    }
    evaluated.push({ line: number, amountMinor: converted.amountMinor, rate: converted.rate });

    if (converted.amountMinor > policy.receiptRequiredOverMinor && !line.receiptId) {
      flags.push({
        code: "receipt_missing",
        line: number,
        message: `Lines over ${formatMoney(policy.receiptRequiredOverMinor, policy.currency)} need a receipt`,
      });
    }
    const key = dayKey(line.date, line.category);
    const day = perDay.get(key) ?? { total: 0, lines: [] };
    day.total += converted.amountMinor;
    day.lines.push(number);
    perDay.set(key, day);
  }

  for (const [key, day] of perDay) {
    const [date, category] = key.split("|") as [string, Category];
    const limit = policy.dailyLimitsMinor[category];
    if (limit !== undefined && day.total > limit) {
      for (const number of day.lines) {
        flags.push({
          code: "over_daily_limit",
          line: number,
          message: `${category} on ${date} come to ${formatMoney(day.total, policy.currency)}, over the daily limit of ${formatMoney(limit, policy.currency)}`,
        });
      }
    }
  }

  const totalMinor = evaluated.reduce((sum, line) => sum + line.amountMinor, 0);
  return {
    currency: policy.currency,
    totalMinor,
    lines: evaluated,
    flags: flags.sort((a, b) => a.line - b.line),
    approvalsRequired: totalMinor >= policy.secondApprovalFromMinor ? 2 : 1,
    ok: flags.length === 0,
  };
};
