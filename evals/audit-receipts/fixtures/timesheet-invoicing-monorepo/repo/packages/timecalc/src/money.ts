const MINUTES_PER_HOUR = 60;

/** The amount for a number of minutes at an hourly rate, rounded to the nearest cent. */
export const amountCents = (minutes: number, hourlyRateCents: number): number =>
  Math.round((minutes * hourlyRateCents) / MINUTES_PER_HOUR);

export const formatCents = (cents: number, currency = "USD", locale = "en-US"): string =>
  new Intl.NumberFormat(locale, { style: "currency", currency }).format(cents / 100);
