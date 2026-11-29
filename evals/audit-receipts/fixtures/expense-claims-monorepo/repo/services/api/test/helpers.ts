import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import type { Policy } from "@outlay/policy";
import { createApp } from "../src/app.ts";
import { hashToken } from "../src/auth.ts";
import { loadConfig } from "../src/config.ts";
import { migrate, openDatabase } from "../src/db.ts";
import type { Context } from "../src/http.ts";
import type { BankClient, TransferRequest } from "../src/payouts/bank-client.ts";
import { createCompany } from "../src/store/companies.ts";
import { createUser, type User } from "../src/store/users.ts";

export interface FakeBank extends BankClient {
  transfers: TransferRequest[];
}

export const fakeBank = ({ delayMs = 0 } = {}): FakeBank => {
  const transfers: TransferRequest[] = [];
  return {
    transfers,
    async transfer(request) {
      if (delayMs) {
        await new Promise((resolve) => setTimeout(resolve, delayMs));
      }
      transfers.push(request);
      return { reference: `TR-${transfers.length}` };
    },
  };
};

export interface TestPerson {
  id: number;
  token: string;
}

export const makeTestApp = ({ now = "2026-03-20T10:00:00Z", bank = fakeBank() } = {}) => {
  const receiptsDir = mkdtempSync(join(tmpdir(), "outlay-receipts-"));
  const db = openDatabase(":memory:");
  migrate(db);
  const clock = { current: new Date(now) };
  const ctx: Context = {
    config: loadConfig({ RECEIPTS_DIR: receiptsDir }),
    db,
    log: { info() {}, error() {} },
    now: () => new Date(clock.current),
    bank,
  };
  const app = createApp(ctx);
  let people = 0;

  const addCompany = (company: { name?: string; currency?: string; timeZone?: string; policy?: Partial<Policy> } = {}) =>
    createCompany(db, { name: company.name ?? "Acme", ...company });

  const addPerson = (companyId: number, role: User["role"] = "employee", name?: string): TestPerson => {
    people += 1;
    const token = `token-${people}`;
    const id = createUser(db, {
      companyId,
      email: `person${people}@example.test`,
      name: name ?? `Person ${people}`,
      role,
      tokenHash: hashToken(token),
      iban: `DE89370400440532013${String(people).padStart(3, "0")}`,
    });
    return { id, token };
  };

  const call = async (
    method: string,
    url: string,
    { token, body, headers = {} }: { token?: string; body?: unknown; headers?: Record<string, string> } = {},
  ) => {
    const raw = Buffer.isBuffer(body) ? body : Buffer.from(body === undefined ? "" : JSON.stringify(body));
    const response = await app.handle({
      method,
      url,
      headers: { ...(token ? { authorization: `Bearer ${token}` } : {}), ...headers },
      body: raw,
    });
    const isJson = response.headers["content-type"]?.startsWith("application/json");
    return { ...response, json: isJson ? JSON.parse(String(response.body)) : undefined };
  };

  const cleanup = () => rmSync(receiptsDir, { recursive: true, force: true });

  return { ctx, db, app, call, clock, addCompany, addPerson, receiptsDir, cleanup };
};

export type TestApp = ReturnType<typeof makeTestApp>;

export const line = (overrides: Record<string, unknown> = {}) => ({
  date: "2026-03-10",
  category: "travel",
  description: "Train to the client",
  amountMinor: 1800,
  currency: "EUR",
  ...overrides,
});

/** Creates and submits a claim, returning its id. */
export const submittedClaim = async (t: TestApp, employee: TestPerson, lines = [line()]) => {
  const created = await t.call("POST", "/claims", { token: employee.token, body: { title: "Client visit", lines } });
  if (created.status !== 201) {
    throw new Error(`create failed: ${created.body}`);
  }
  const id = created.json.claim.id as number;
  const submitted = await t.call("POST", `/claims/${id}/submit`, { token: employee.token });
  if (submitted.status !== 200) {
    throw new Error(`submit failed: ${submitted.body}`);
  }
  return id;
};
