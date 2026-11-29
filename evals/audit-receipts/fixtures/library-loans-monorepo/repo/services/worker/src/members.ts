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

export const loadMember = (db: DatabaseSync, id: number): Member | undefined => {
  const row = db.prepare("SELECT * FROM members WHERE id = ?").get(id) as MemberRow | undefined;
  return row
    ? {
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
      }
    : undefined;
};
