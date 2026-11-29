import { readFile, writeFile } from "node:fs/promises";

/** What commands use from the outside world, so tests can replace it. */
export interface Io {
  env: Record<string, string | undefined>;
  out: (text: string) => void;
  err: (text: string) => void;
  readText: (path: string) => Promise<string>;
  readBytes: (path: string) => Promise<Uint8Array>;
  writeText: (path: string, text: string) => Promise<void>;
  fetch: typeof globalThis.fetch;
  now: () => Date;
}

export const processIo = (): Io => ({
  env: process.env,
  out: (text) => process.stdout.write(`${text}\n`),
  err: (text) => process.stderr.write(`${text}\n`),
  readText: (path) => readFile(path, "utf8"),
  readBytes: (path) => readFile(path),
  writeText: (path, text) => writeFile(path, text),
  fetch: globalThis.fetch,
  now: () => new Date(),
});
