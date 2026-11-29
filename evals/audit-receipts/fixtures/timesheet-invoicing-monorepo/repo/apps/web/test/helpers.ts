import { mkdtempSync, rmSync } from "node:fs";
import { createServer, type Server } from "node:http";
import type { AddressInfo } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import type { DatabaseSync } from "node:sqlite";
import { createApp } from "../src/app.ts";
import type { Config } from "../src/config.ts";
import { openDatabase } from "../src/db.ts";
import { silentLogger } from "../src/log.ts";

export const EXPORT_TOKEN = "test-export-token";

export interface Response {
  status: number;
  body: any;
  text: string;
  headers: Headers;
}

export interface TestApp {
  db: DatabaseSync;
  config: Config;
  request: (method: string, path: string, options?: { body?: unknown; cookie?: string; headers?: Record<string, string> }) => Promise<Response>;
  close: () => Promise<void>;
}

export const startApp = async (overrides: Partial<Config> = {}): Promise<TestApp> => {
  const dir = mkdtempSync(join(tmpdir(), "quarterhour-web-"));
  const config: Config = {
    port: 0,
    databasePath: join(dir, "test.db"),
    exportToken: EXPORT_TOKEN,
    sessionDays: 14,
    secureCookies: false,
    notifyWebhookUrl: null,
    ...overrides,
  };
  const db = openDatabase(config.databasePath);
  const app = createApp(config, db, silentLogger);
  const server: Server = createServer((req, res) => {
    void app(req, res);
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  const base = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;

  const request: TestApp["request"] = async (method, path, options = {}) => {
    const headers: Record<string, string> = { ...options.headers };
    if (options.cookie) {
      headers.cookie = options.cookie;
    }
    if (method !== "GET") {
      headers["content-type"] ??= "application/json";
    }
    const response = await fetch(`${base}${path}`, {
      method,
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
    });
    const text = await response.text();
    let body: unknown = null;
    if (response.headers.get("content-type")?.startsWith("application/json")) {
      body = JSON.parse(text);
    }
    return { status: response.status, body, text, headers: response.headers };
  };

  const close = async (): Promise<void> => {
    await new Promise<void>((resolve) => server.close(() => resolve()));
    db.close();
    rmSync(dir, { recursive: true, force: true });
  };

  return { db, config, request, close };
};

/** Signs up a new account and returns its session cookie. */
export const signUp = async (app: TestApp, email: string): Promise<string> => {
  const response = await app.request("POST", "/api/signup", { body: { email, password: "correct horse battery" } });
  if (response.status !== 201) {
    throw new Error(`sign-up failed: ${response.status} ${response.text}`);
  }
  return (response.headers.get("set-cookie") ?? "").split(";")[0] ?? "";
};

export interface Team {
  workspaceId: number;
  projectId: number;
  manager: string;
  member: string;
}

/** A workspace with a manager, a member and one project at $120.00 an hour. */
export const makeTeam = async (app: TestApp, name: string): Promise<Team> => {
  const manager = await signUp(app, `manager@${name}.example`);
  const member = await signUp(app, `member@${name}.example`);
  const workspace = await app.request("POST", "/api/workspaces", { cookie: manager, body: { name } });
  const workspaceId = workspace.body.id as number;
  await app.request("POST", `/api/workspaces/${workspaceId}/members`, {
    cookie: manager,
    body: { email: `member@${name}.example`, role: "member" },
  });
  const project = await app.request("POST", `/api/workspaces/${workspaceId}/projects`, {
    cookie: manager,
    body: { name: "Website", clientName: "Northwind", clientEmail: "accounts@northwind.example", hourlyRateCents: 12_000 },
  });
  return { workspaceId, projectId: project.body.id as number, manager, member };
};

export const logTime = async (app: TestApp, team: Team, cookie: string, date: string, minutes: number, extra: Record<string, unknown> = {}) => {
  const response = await app.request("POST", `/api/workspaces/${team.workspaceId}/entries`, {
    cookie,
    body: { date, minutes, projectId: team.projectId, ...extra },
  });
  if (response.status !== 201) {
    throw new Error(`logging time failed: ${response.status} ${response.text}`);
  }
  return response.body as { id: number };
};
