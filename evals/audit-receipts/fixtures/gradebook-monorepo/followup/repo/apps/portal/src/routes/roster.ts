import { parseRoster, RosterError, type RosterRow } from "@markbook/scoring";
import { classTaughtBy } from "../access.ts";
import { requireUser } from "../auth.ts";
import type { Handler } from "../context.ts";
import { type Db, inTransaction } from "../db.ts";
import { HttpError, positiveId, readText, send } from "../http.ts";
import { log } from "../log.ts";
import { enroll, rosterPage } from "../store/classes.ts";
import { addGuardian, createUser, findUserByEmail } from "../store/users.ts";

const PAGE_SIZE = 50;

export const getRoster: Handler = async ({ db, req, res, now, params, url }) => {
  const user = requireUser(db, req, now());
  const found = classTaughtBy(db, user, positiveId(params.classId, "classId"));
  const page = Number(url.searchParams.get("page") ?? "1");
  if (!Number.isInteger(page) || page < 1) {
    throw new HttpError(400, "page must be a whole number from 1");
  }
  const result = rosterPage(db, found.id, {
    sort: url.searchParams.get("sort"),
    descending: url.searchParams.get("order") === "desc",
    page,
    pageSize: PAGE_SIZE,
  });
  send(res, 200, { ...result, page, pageSize: PAGE_SIZE });
};

const importRows = (db: Db, schoolId: number, classId: number, rows: RosterRow[]): number =>
  inTransaction(db, () => {
    let added = 0;
    for (const row of rows) {
      const existing = findUserByEmail(db, row.email);
      if (existing && (existing.role !== "student" || existing.schoolId !== schoolId)) {
        throw new Error(`${row.email} belongs to an account that can't be enrolled here`);
      }
      const studentId = existing?.id ?? createUser(db, { schoolId, email: row.email, name: row.name, role: "student", studentNumber: row.studentNumber });
      if (!existing) {
        added += 1;
      }
      enroll(db, classId, studentId);
      if (row.guardianEmail) {
        addGuardian(db, studentId, row.guardianEmail);
      }
    }
    return added;
  });

/** Enrols every student in a roster CSV, creating accounts for new ones. All or nothing. */
export const uploadRoster: Handler = async ({ db, req, res, now, params }) => {
  const user = requireUser(db, req, now());
  const found = classTaughtBy(db, user, positiveId(params.classId, "classId"));
  const text = await readText(req);
  let rows: RosterRow[];
  try {
    rows = parseRoster(text);
  } catch (error) {
    if (error instanceof RosterError) {
      throw new HttpError(400, `The roster file can't be read: ${error.message}`);
    }
    throw error;
  }
  let added: number;
  try {
    added = importRows(db, found.schoolId, found.id, rows);
  } catch (error) {
    log.error("roster import failed", { classId: found.id, error: String(error) });
    throw new HttpError(409, "Roster import failed");
  }
  send(res, 200, { enrolled: rows.length, newAccounts: added });
};
