import type { ClaimSummary } from "@outlay/policy";
import type { Io } from "../src/io.ts";

export interface Recorded {
  method: string;
  path: string;
  body: unknown;
}

const summary = (overrides: Partial<ClaimSummary> = {}): ClaimSummary => ({
  id: 7,
  number: "EXP-00007",
  employeeId: 3,
  employeeName: "Ana",
  title: "Hamburg trip",
  status: "draft",
  totalMinor: 0,
  currency: "EUR",
  submittedAt: null,
  approvals: 0,
  approvalsRequired: 1,
  ...overrides,
});

/** A stand-in for the API that answers the CLI's requests and records them. */
export const fakeApi = (claims: ClaimSummary[] = []) => {
  const requests: Recorded[] = [];
  const reply = (status: number, body: unknown) =>
    new Response(typeof body === "string" ? body : JSON.stringify(body), {
      status,
      headers: { "content-type": typeof body === "string" ? "text/csv" : "application/json" },
    });

  const fetch = (async (input: string | URL | Request, init: RequestInit = {}) => {
    const url = new URL(String(input));
    const method = init.method ?? "GET";
    const body = typeof init.body === "string" ? JSON.parse(init.body) : init.body;
    requests.push({ method, path: `${url.pathname}${url.search}`, body });
    if (method === "GET" && url.pathname === "/policy") {
      return reply(200, {
        policy: {
          currency: "EUR",
          timeZone: "Europe/Berlin",
          dailyLimitsMinor: { meals: 6000 },
          receiptRequiredOverMinor: 2500,
          secondApprovalFromMinor: 50_000,
          maxAgeDays: 90,
        },
        rates: { day: "2026-03-19", table: { base: "EUR", rates: { USD: 1.25 } } },
      });
    }
    if (method === "POST" && url.pathname === "/claims") {
      return reply(201, { claim: summary({ title: body.title }) });
    }
    if (method === "POST" && url.pathname.endsWith("/receipts")) {
      return reply(201, { receipt: { id: requests.length } });
    }
    if (method === "POST" && url.pathname.endsWith("/submit")) {
      return reply(200, { claim: summary({ status: "submitted", totalMinor: 13_190, submittedAt: Date.now() }) });
    }
    if (method === "GET" && url.pathname === "/claims") {
      return reply(200, { claims });
    }
    if (method === "GET" && url.pathname === "/exports/claims") {
      return reply(200, "claim,amount\nEXP-00001,18.00\n");
    }
    return reply(404, { error: "not_found", message: "Not found" });
  }) as typeof globalThis.fetch;

  return { fetch, requests, summary };
};

export const testIo = (fetch: typeof globalThis.fetch, files: Record<string, string> = {}) => {
  const out: string[] = [];
  const err: string[] = [];
  const written: Record<string, string> = {};
  const io: Io = {
    env: { OUTLAY_API_URL: "http://api.test", OUTLAY_TOKEN: "t0ken" },
    out: (text) => out.push(text),
    err: (text) => err.push(text),
    readText: async (path) => {
      const text = files[path];
      if (text === undefined) {
        throw new Error(`ENOENT: ${path}`);
      }
      return text;
    },
    readBytes: async (path) => new TextEncoder().encode(`bytes of ${path}`),
    writeText: async (path, text) => {
      written[path] = text;
    },
    fetch,
    now: () => new Date("2026-03-20T10:00:00Z"),
  };
  return { io, out, err, written };
};
