import { type Policy, type RateTable, resolvePolicy } from "@outlay/policy";
import type { Db } from "../db.ts";

export interface Company {
  id: number;
  name: string;
  currency: string;
  timeZone: string;
  policy: Policy;
}

interface CompanyRow {
  id: number;
  name: string;
  currency: string;
  time_zone: string;
  policy_json: string;
}

export const getCompany = (db: Db, id: number): Company => {
  const row = db.prepare("SELECT * FROM companies WHERE id = ?").get(id) as CompanyRow | undefined;
  if (!row) {
    throw new Error(`company ${id} not found`);
  }
  const overrides = JSON.parse(row.policy_json) as Partial<Policy>;
  return {
    id: row.id,
    name: row.name,
    currency: row.currency,
    timeZone: row.time_zone,
    policy: resolvePolicy({ ...overrides, currency: row.currency, timeZone: row.time_zone }),
  };
};

export const createCompany = (
  db: Db,
  company: { name: string; currency?: string; timeZone?: string; policy?: Partial<Policy> },
): number =>
  Number(
    db
      .prepare("INSERT INTO companies (name, currency, time_zone, policy_json) VALUES (?, ?, ?, ?)")
      .run(company.name, company.currency ?? "EUR", company.timeZone ?? "UTC", JSON.stringify(company.policy ?? {}))
      .lastInsertRowid,
  );

export const saveRates = (db: Db, companyId: number, day: string, table: RateTable): void => {
  db.prepare(
    "INSERT INTO rates (company_id, day, table_json) VALUES (?, ?, ?) ON CONFLICT (company_id, day) DO UPDATE SET table_json = excluded.table_json",
  ).run(companyId, day, JSON.stringify(table));
};

export const getRates = (db: Db, companyId: number, day: string): RateTable | undefined => {
  const row = db.prepare("SELECT table_json FROM rates WHERE company_id = ? AND day = ?").get(companyId, day) as
    | { table_json: string }
    | undefined;
  return row ? (JSON.parse(row.table_json) as RateTable) : undefined;
};

export const latestRates = (db: Db, companyId: number): { day: string; table: RateTable } | undefined => {
  const row = db
    .prepare("SELECT day, table_json FROM rates WHERE company_id = ? ORDER BY day DESC LIMIT 1")
    .get(companyId) as { day: string; table_json: string } | undefined;
  return row ? { day: row.day, table: JSON.parse(row.table_json) as RateTable } : undefined;
};
