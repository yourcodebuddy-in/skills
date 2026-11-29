import { CATEGORIES, type Category, type ClaimPayload, type ExpenseLine, isIsoDate, isSupportedCurrency } from "@outlay/policy";

export class ValidationError extends Error {
  readonly field: string;

  constructor(field: string, message: string) {
    super(`${field}: ${message}`);
    this.field = field;
  }
}

const MAX_LINES = 200;
const MAX_TEXT = 500;

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null && !Array.isArray(value);

const text = (value: unknown, field: string): string => {
  if (typeof value !== "string" || value.trim() === "") {
    throw new ValidationError(field, "must be a non-empty string");
  }
  if (value.length > MAX_TEXT) {
    throw new ValidationError(field, `must be at most ${MAX_TEXT} characters`);
  }
  return value.trim();
};

const parseLine = (value: unknown, field: string): ExpenseLine => {
  if (!isRecord(value)) {
    throw new ValidationError(field, "must be an object");
  }
  if (!isIsoDate(value.date)) {
    throw new ValidationError(`${field}.date`, "must be a date in YYYY-MM-DD form");
  }
  if (!CATEGORIES.includes(value.category as Category)) {
    throw new ValidationError(`${field}.category`, `must be one of ${CATEGORIES.join(", ")}`);
  }
  if (!Number.isSafeInteger(value.amountMinor) || (value.amountMinor as number) <= 0) {
    throw new ValidationError(`${field}.amountMinor`, "must be a positive whole number of minor units");
  }
  if (typeof value.currency !== "string" || !isSupportedCurrency(value.currency)) {
    throw new ValidationError(`${field}.currency`, "must be a supported currency code");
  }
  return {
    date: value.date,
    category: value.category as Category,
    description: text(value.description, `${field}.description`),
    amountMinor: value.amountMinor as number,
    currency: value.currency,
  };
};

/** Checks a request body against ClaimPayload. Throws a ValidationError naming the first bad field. */
export const parseClaimPayload = (body: unknown): ClaimPayload => {
  if (!isRecord(body)) {
    throw new ValidationError("body", "must be an object");
  }
  if (!Array.isArray(body.lines) || body.lines.length === 0 || body.lines.length > MAX_LINES) {
    throw new ValidationError("lines", `must be a list of 1 to ${MAX_LINES} lines`);
  }
  return {
    title: text(body.title, "title"),
    lines: body.lines.map((line, index) => parseLine(line, `lines[${index}]`)),
  };
};
