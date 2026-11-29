import { mkdirSync } from "node:fs";
import { dirname } from "node:path";
import { DatabaseSync } from "node:sqlite";

export type State = {
  cursor: () => string;
  setCursor: (cursor: string) => void;
  wasSent: (key: string) => boolean;
  markSent: (key: string, at: Date) => void;
  lastRun: (job: string) => string | null;
  setLastRun: (job: string, date: string) => void;
};

export const openState = (path: string): State => {
  if (path !== ":memory:") {
    mkdirSync(dirname(path), { recursive: true });
  }
  const db = new DatabaseSync(path);
  db.exec(`
    CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY, value TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS sent (key TEXT PRIMARY KEY, sent_at TEXT NOT NULL);
  `);
  const get = (name: string): string | null =>
    (db.prepare("SELECT value FROM settings WHERE name = ?").get(name) as { value: string } | undefined)?.value ?? null;
  const put = (name: string, value: string): void => {
    db.prepare("INSERT INTO settings (name, value) VALUES (?, ?) ON CONFLICT (name) DO UPDATE SET value = excluded.value").run(name, value);
  };
  return {
    cursor: () => get("cursor") ?? "",
    setCursor: (cursor) => put("cursor", cursor),
    wasSent: (key) => db.prepare("SELECT 1 FROM sent WHERE key = ?").get(key) !== undefined,
    markSent: (key, at) => {
      db.prepare("INSERT OR IGNORE INTO sent (key, sent_at) VALUES (?, ?)").run(key, at.toISOString());
    },
    lastRun: (job) => get(`last-run:${job}`),
    setLastRun: (job, date) => put(`last-run:${job}`, date),
  };
};
