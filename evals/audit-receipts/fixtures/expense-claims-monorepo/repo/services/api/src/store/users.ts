import type { Db } from "../db.ts";

export interface User {
  id: number;
  companyId: number;
  email: string;
  name: string;
  role: "employee" | "manager" | "finance";
  iban: string | null;
}

interface UserRow {
  id: number;
  company_id: number;
  email: string;
  name: string;
  role: User["role"];
  iban: string | null;
}

const toUser = (row: UserRow): User => ({
  id: row.id,
  companyId: row.company_id,
  email: row.email,
  name: row.name,
  role: row.role,
  iban: row.iban,
});

export const getUserByTokenHash = (db: Db, tokenHash: string): User | undefined => {
  const row = db.prepare("SELECT * FROM users WHERE token_hash = ?").get(tokenHash) as UserRow | undefined;
  return row ? toUser(row) : undefined;
};

export const getUser = (db: Db, id: number): User | undefined => {
  const row = db.prepare("SELECT * FROM users WHERE id = ?").get(id) as UserRow | undefined;
  return row ? toUser(row) : undefined;
};

export const listUsersByRole = (db: Db, companyId: number, roles: readonly User["role"][]): User[] => {
  const rows = db
    .prepare(`SELECT * FROM users WHERE company_id = ? AND role IN (${roles.map(() => "?").join(", ")}) ORDER BY id`)
    .all(companyId, ...roles) as unknown as UserRow[];
  return rows.map(toUser);
};

export const listCompanyUsers = (db: Db, companyId: number): User[] =>
  (db.prepare("SELECT * FROM users WHERE company_id = ? ORDER BY id").all(companyId) as unknown as UserRow[]).map(toUser);

export interface NewUser {
  companyId: number;
  email: string;
  name: string;
  role: User["role"];
  tokenHash: string;
  iban?: string | null;
}

export const createUser = (db: Db, user: NewUser): number =>
  Number(
    db
      .prepare("INSERT INTO users (company_id, email, name, role, token_hash, iban) VALUES (?, ?, ?, ?, ?, ?)")
      .run(user.companyId, user.email, user.name, user.role, user.tokenHash, user.iban ?? null).lastInsertRowid,
  );
