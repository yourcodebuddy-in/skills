import type { DatabaseSync } from "node:sqlite";

import type { Member } from "@shelfwise/circulation";

type MemberRow = {
  id: number;
  library_id: number;
  card_number: string;
  given_name: string;
  family_name: string;
  email: string | null;
  phone: string | null;
  notify_by: string;
  category: Member["category"];
  card_expires_on: string;
};

export type MemberSort = "name" | "card" | "joined";

const SORT_COLUMNS: ReadonlyMap<string, string> = new Map([
  ["name", "family_name, given_name"],
  ["card", "card_number"],
  ["joined", "joined_on DESC"],
]);

const SEARCH_LIMIT = 50;

const toMember = (row: MemberRow): Member => ({
  id: row.id,
  libraryId: row.library_id,
  cardNumber: row.card_number,
  givenName: row.given_name,
  familyName: row.family_name,
  email: row.email,
  phone: row.phone,
  notifyBy: row.notify_by,
  category: row.category,
  cardExpiresOn: row.card_expires_on,
});

export const memberStore = (db: DatabaseSync) => ({
  get: (libraryId: number, id: number): Member | undefined => {
    const row = db.prepare("SELECT * FROM members WHERE library_id = ? AND id = ?").get(libraryId, id);
    return row ? toMember(row as MemberRow) : undefined;
  },

  byCard: (libraryId: number, cardNumber: string): Member | undefined => {
    const row = db.prepare("SELECT * FROM members WHERE library_id = ? AND card_number = ?").get(libraryId, cardNumber);
    return row ? toMember(row as MemberRow) : undefined;
  },

  search: (libraryId: number, query: string, sort: string): Member[] => {
    const orderBy = SORT_COLUMNS.get(sort) ?? SORT_COLUMNS.get("name");
    const pattern = `%${query.replace(/[\\%_]/g, (char) => `\\${char}`)}%`;
    const rows = db
      .prepare(
        `SELECT * FROM members
         WHERE library_id = :library
           AND (family_name LIKE :pattern ESCAPE '\\' OR given_name LIKE :pattern ESCAPE '\\'
             OR card_number LIKE :pattern ESCAPE '\\')
         ORDER BY ${orderBy}
         LIMIT ${SEARCH_LIMIT}`,
      )
      .all({ library: libraryId, pattern }) as MemberRow[];
    return rows.map(toMember);
  },

  updateContact: (
    libraryId: number,
    id: number,
    contact: { email: string | null; phone: string | null; notifyBy: string },
  ): boolean => {
    const result = db
      .prepare("UPDATE members SET email = ?, phone = ?, notify_by = ? WHERE library_id = ? AND id = ?")
      .run(contact.email, contact.phone, contact.notifyBy, libraryId, id);
    return result.changes === 1;
  },
});
