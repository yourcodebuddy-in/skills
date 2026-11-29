const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

/** "Student Number " -> "student_number". */
export const normalizeHeader = (header: string): string =>
  header
    .trim()
    .toLowerCase()
    .replace(/[\s-]+/g, "_");

export const isEmail = (value: string): boolean => EMAIL_PATTERN.test(value);

export const clamp = (value: number, low: number, high: number): number => Math.min(high, Math.max(low, value));
