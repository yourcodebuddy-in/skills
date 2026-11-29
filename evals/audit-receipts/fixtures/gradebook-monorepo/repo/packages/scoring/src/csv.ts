import { isEmail, normalizeHeader } from "./internal.ts";
import type { RosterRow } from "./types.ts";

const REQUIRED_COLUMNS = ["email", "name", "student_number"] as const;

/** A problem in a roster file. `row` counts the header as row 1, as spreadsheets do. */
export class RosterError extends Error {
  readonly row: number;
  readonly column: string;

  constructor(message: string, row: number, column: string) {
    super(message);
    this.name = "RosterError";
    this.row = row;
    this.column = column;
  }
}

/** Splits CSV text into rows of fields. Handles quoted fields, doubled quotes and CRLF. */
export const parseCsv = (text: string): string[][] => {
  const rows: string[][] = [];
  let row: string[] = [];
  let field = "";
  let quoted = false;
  for (let index = 0; index < text.length; index += 1) {
    const char = text[index];
    if (quoted) {
      if (char === '"' && text[index + 1] === '"') {
        field += '"';
        index += 1;
      } else if (char === '"') {
        quoted = false;
      } else {
        field += char;
      }
    } else if (char === '"') {
      quoted = true;
    } else if (char === ",") {
      row.push(field);
      field = "";
    } else if (char === "\n" || char === "\r") {
      if (char === "\r" && text[index + 1] === "\n") {
        index += 1;
      }
      row.push(field);
      rows.push(row);
      row = [];
      field = "";
    } else {
      field += char;
    }
  }
  if (field !== "" || row.length > 0) {
    row.push(field);
    rows.push(row);
  }
  return rows.filter((fields) => fields.some((value) => value.trim() !== ""));
};

/** Reads a roster file with the columns email, name and student_number, and optionally guardian_email. */
export const parseRoster = (text: string): RosterRow[] => {
  const [header, ...body] = parseCsv(text);
  if (!header) {
    throw new RosterError("the roster file is empty", 1, "");
  }
  const columns = header.map(normalizeHeader);
  for (const required of REQUIRED_COLUMNS) {
    if (!columns.includes(required)) {
      throw new RosterError(`the header row has no "${required}" column`, 1, required);
    }
  }
  const at = (fields: string[], column: string): string => (fields[columns.indexOf(column)] ?? "").trim();
  return body.map((fields, index) => {
    const row = index + 2;
    const email = at(fields, "email").toLowerCase();
    if (!isEmail(email)) {
      throw new RosterError(`row ${row}: "${email}" is not an email address`, row, "email");
    }
    const name = at(fields, "name");
    if (name === "") {
      throw new RosterError(`row ${row}: the name is empty`, row, "name");
    }
    const studentNumber = at(fields, "student_number");
    if (studentNumber === "") {
      throw new RosterError(`row ${row}: the student number is empty`, row, "student_number");
    }
    const guardian = columns.includes("guardian_email") ? at(fields, "guardian_email").toLowerCase() : "";
    if (guardian !== "" && !isEmail(guardian)) {
      throw new RosterError(`row ${row}: "${guardian}" is not an email address`, row, "guardian_email");
    }
    return { email, name, studentNumber, guardianEmail: guardian === "" ? null : guardian };
  });
};
