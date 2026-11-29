import { createServer } from "node:http";
import type { IncomingMessage, Server } from "node:http";
import type { AddressInfo } from "node:net";
import { DatabaseSync } from "node:sqlite";

import { migrate } from "@shelfwise/circulation/schema";

import type { JobContext } from "../src/context.ts";
import type { Gateway, OutgoingMessage } from "../src/gateway.ts";

export const TODAY = "2026-03-10";

/** One library, one branch, two patrons and two titles. */
export const testDatabase = (): DatabaseSync => {
  const db = new DatabaseSync(":memory:");
  migrate(db);
  db.exec(`
    INSERT INTO libraries (id, code, name) VALUES (1, 'RVL', 'Riverside Libraries');
    INSERT INTO branches (id, library_id, name, closed_weekdays) VALUES (1, 1, 'Main', '[0]');
    INSERT INTO members (id, library_id, card_number, given_name, family_name, email, phone, notify_by, card_expires_on, joined_on) VALUES
      (1, 1, '21000000000017', 'Ada', 'Okafor', 'ada@example.org', NULL, 'email', '2028-05-01', '2019-04-02'),
      (2, 1, '21000000000025', 'Ben', 'Ito', NULL, '+1 312 555 0142', 'sms', '2027-01-15', '2023-09-12');
    INSERT INTO titles (id, library_id, name, material) VALUES (1, 1, 'The Overstory', 'book'), (2, 1, 'Spirited Away', 'dvd');
    INSERT INTO items (id, library_id, branch_id, title_id, barcode, replacement_cents) VALUES
      (1, 1, 1, 1, '31000000000011', 1899), (2, 1, 1, 2, '31000000000037', 2499);
  `);
  return db;
};

export const fakeGateway = (failures = 0) => {
  const sent: OutgoingMessage[] = [];
  let failuresLeft = failures;
  const gateway: Gateway = {
    send: async (message) => {
      if (failuresLeft > 0) {
        failuresLeft -= 1;
        throw new Error("gateway unavailable");
      }
      sent.push(message);
    },
  };
  return { gateway, sent };
};

export const context = (db: DatabaseSync, overrides: Partial<JobContext> = {}): JobContext => ({
  db,
  now: new Date(`${TODAY}T04:30:00Z`),
  today: TODAY,
  gateway: fakeGateway().gateway,
  catalogUrl: "http://127.0.0.1:9",
  log: () => {},
  ...overrides,
});

/** A stand-in for the catalogue that answers with `status` and records each request path. */
export const fakeCatalog = async (status = 204) => {
  const paths: string[] = [];
  const server: Server = createServer((req: IncomingMessage, res) => {
    paths.push(req.url ?? "");
    res.writeHead(status).end();
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  return {
    url: `http://127.0.0.1:${(server.address() as AddressInfo).port}`,
    paths,
    close: () => new Promise((resolve) => server.close(resolve)),
  };
};

export const queue = (db: DatabaseSync, memberId: number, kind: string, payload: unknown): void => {
  db.prepare("INSERT INTO outbox (library_id, member_id, kind, payload, created_at) VALUES (1, ?, ?, ?, ?)").run(
    memberId,
    kind,
    JSON.stringify(payload),
    `${TODAY}T01:00:00.000Z`,
  );
};
