export type RoundingMode = "nearest" | "up" | "down";

export interface RoundingOptions {
  /** Size of one billing step, in minutes. */
  increment?: number;
  mode?: RoundingMode;
}

/** A time entry as a person submits it, after parsing. */
export interface EntryInput {
  date: string;
  minutes: number;
  projectId: number;
  description: string;
  billable: boolean;
}

/** One approved entry, as the export API returns it. */
export interface ApprovedEntry {
  id: number;
  workspaceId: number;
  userEmail: string;
  projectId: number;
  projectName: string;
  clientName: string;
  clientEmail: string;
  date: string;
  minutes: number;
  billable: boolean;
  hourlyRateCents: number;
}

/** One page of the export API. */
export interface ExportPage {
  entries: ApprovedEntry[];
  nextOffset: number | null;
}

export interface InvoiceLine {
  date: string;
  projectId: number;
  projectName: string;
  minutes: number;
  hourlyRateCents: number;
  amountCents: number;
}

export interface Issue {
  field: string;
  message: string;
}

export type ValidationResult<T> = { ok: true; value: T } | { ok: false; issues: Issue[] };
