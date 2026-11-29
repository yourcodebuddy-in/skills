import { MAX_DESCRIPTION_LENGTH, MAX_ENTRY_MINUTES } from "./defaults.ts";
import { parseDuration } from "./duration.ts";
import type { EntryInput, Issue, ValidationResult } from "./types.ts";
import { isValidDay } from "./week.ts";

const readMinutes = (fields: Record<string, unknown>): number | null => {
  if (typeof fields.minutes === "number") {
    return fields.minutes;
  }
  if (typeof fields.duration === "string") {
    return parseDuration(fields.duration);
  }
  return null;
};

/** Checks a new entry. `duration` text ("1:30") may be sent instead of `minutes`. */
export const validateEntry = (input: unknown): ValidationResult<EntryInput> => {
  if (typeof input !== "object" || input === null) {
    return { ok: false, issues: [{ field: "", message: "expected a JSON object" }] };
  }
  const fields = input as Record<string, unknown>;
  const issues: Issue[] = [];

  const date = fields.date;
  if (typeof date !== "string" || !isValidDay(date)) {
    issues.push({ field: "date", message: "must be a day in YYYY-MM-DD form" });
  }
  const minutes = readMinutes(fields);
  if (minutes === null || !Number.isInteger(minutes) || minutes < 1 || minutes > MAX_ENTRY_MINUTES) {
    issues.push({ field: "minutes", message: `must be a whole number of minutes from 1 to ${MAX_ENTRY_MINUTES}` });
  }
  const projectId = fields.projectId;
  if (typeof projectId !== "number" || !Number.isInteger(projectId) || projectId < 1) {
    issues.push({ field: "projectId", message: "must be the id of a project" });
  }
  const description = fields.description ?? "";
  if (typeof description !== "string" || description.length > MAX_DESCRIPTION_LENGTH) {
    issues.push({ field: "description", message: `must be text of at most ${MAX_DESCRIPTION_LENGTH} characters` });
  }
  const billable = fields.billable ?? true;
  if (typeof billable !== "boolean") {
    issues.push({ field: "billable", message: "must be true or false" });
  }
  if (issues.length > 0) {
    return { ok: false, issues };
  }
  return {
    ok: true,
    value: {
      date: date as string,
      minutes: minutes as number,
      projectId: projectId as number,
      description: (description as string).trim(),
      billable: billable as boolean,
    },
  };
};
