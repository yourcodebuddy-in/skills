import { mkdtempSync, rmSync } from "node:fs";
import type { AddressInfo } from "node:net";
import type { DatabaseSync } from "node:sqlite";
import { tmpdir } from "node:os";
import { join } from "node:path";

import { hashPassword } from "../src/auth.ts";
import type { DeskConfig } from "../src/config.ts";
import { openDatabase } from "../src/db.ts";
import { createDesk } from "../src/server.ts";

export const PASSWORD = "correct horse";

export const CARDS = { ada: "21000000000017", ben: "21000000000025", cleo: "23000000000011" } as const;

export const BARCODES = {
  overstory1: "31000000000011",
  overstory2: "31000000000029",
  spirited: "31000000000037",
  middlemarch: "33000000000015",
} as const;

/** Two libraries: Riverside (Main and Eastside branches) and Oak Park (one branch). */
export const seedConsortium = (db: DatabaseSync): void => {
  const hash = hashPassword(PASSWORD);
  db.exec(`
    INSERT INTO libraries (id, code, name) VALUES (1, 'RVL', 'Riverside Libraries'), (2, 'OKP', 'Oak Park Library');
    INSERT INTO branches (id, library_id, name, closed_weekdays) VALUES
      (1, 1, 'Main', '[0]'), (2, 1, 'Eastside', '[0,1]'), (3, 2, 'Oak Park Central', '[0]');
    INSERT INTO members (id, library_id, card_number, given_name, family_name, email, phone, notify_by, card_expires_on, joined_on) VALUES
      (1, 1, '${CARDS.ada}', 'Ada', 'Okafor', 'ada@example.org', NULL, 'email', '2028-05-01', '2019-04-02'),
      (2, 1, '${CARDS.ben}', 'Ben', 'Ito', NULL, '+1 312 555 0142', 'sms', '2027-01-15', '2023-09-12'),
      (3, 2, '${CARDS.cleo}', 'Cleo', 'Marsh', 'cleo@example.org', NULL, 'email', '2029-11-30', '2021-06-20');
    INSERT INTO titles (id, library_id, isbn, name, material) VALUES
      (1, 1, '9780393635522', 'The Overstory', 'book'),
      (2, 1, NULL, 'Spirited Away', 'dvd'),
      (3, 2, '9780141439549', 'Middlemarch', 'book');
    INSERT INTO items (id, library_id, branch_id, title_id, barcode, replacement_cents) VALUES
      (1, 1, 1, 1, '${BARCODES.overstory1}', 1899),
      (2, 1, 1, 1, '${BARCODES.overstory2}', 1899),
      (3, 1, 1, 2, '${BARCODES.spirited}', 2499),
      (4, 2, 3, 3, '${BARCODES.middlemarch}', 1299);
  `);
  const staff = db.prepare(
    "INSERT INTO staff (library_id, branch_id, staff_number, name, password_hash) VALUES (?, ?, ?, ?, ?)",
  );
  staff.run(1, 1, "S100", "Priya Shah", hash);
  staff.run(1, 2, "S110", "Luis Romero", hash);
  staff.run(2, 3, "S200", "Tom Becker", hash);
};

export type Desk = Awaited<ReturnType<typeof startDesk>>;

export const startDesk = async (options: { now?: string; config?: Partial<DeskConfig> } = {}) => {
  const dir = mkdtempSync(join(tmpdir(), "desk-test-"));
  const config: DeskConfig = {
    port: 0,
    databasePath: join(dir, "desk.db"),
    timeZone: "America/Chicago",
    catalogUrl: "http://127.0.0.1:9",
    sessionHours: 10,
    ...options.config,
  };
  const db = openDatabase(config.databasePath);
  seedConsortium(db);
  let now = new Date(options.now ?? "2026-03-10T15:00:00Z");
  const server = createDesk({ db, config, clock: () => now });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  const base = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;

  const request = async (path: string, init: { form?: Record<string, string>; cookie?: string } = {}) => {
    const response = await fetch(`${base}${path}`, {
      method: init.form ? "POST" : "GET",
      redirect: "manual",
      headers: {
        ...(init.cookie ? { cookie: init.cookie } : {}),
        ...(init.form ? { "content-type": "application/x-www-form-urlencoded" } : {}),
      },
      body: init.form ? new URLSearchParams(init.form).toString() : undefined,
    });
    return { status: response.status, headers: response.headers, text: await response.text() };
  };

  const signIn = async (staffNumber: string): Promise<string> => {
    const response = await request("/sign-in", { form: { staffNumber, password: PASSWORD } });
    const cookie = response.headers.get("set-cookie")?.split(";")[0];
    if (!cookie) {
      throw new Error(`sign-in as ${staffNumber} failed with ${response.status}`);
    }
    return cookie;
  };

  return {
    db,
    base,
    request,
    signIn,
    setNow: (iso: string) => {
      now = new Date(iso);
    },
    close: async () => {
      await new Promise((resolve) => server.close(resolve));
      db.close();
      rmSync(dir, { recursive: true, force: true });
    },
  };
};
