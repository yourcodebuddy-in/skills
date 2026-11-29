import { createServer } from "node:http";
import { createApp } from "./app.ts";
import { loadConfig } from "./config.ts";
import { migrate, openDatabase } from "./db.ts";
import { createBankClient } from "./payouts/bank-client.ts";

const config = loadConfig();
const db = openDatabase(config.databasePath);
migrate(db);

const log = {
  info: (message: string, fields: Record<string, unknown> = {}) => console.log(JSON.stringify({ level: "info", message, ...fields })),
  error: (message: string, fields: Record<string, unknown> = {}) => console.error(JSON.stringify({ level: "error", message, ...fields })),
};

const app = createApp({
  config,
  db,
  log,
  now: () => new Date(),
  bank: createBankClient({ baseUrl: config.bankApiUrl, apiKey: config.bankApiKey }),
});

const MAX_BODY_BYTES = config.maxReceiptBytes + 64 * 1024;

const server = createServer(async (request, response) => {
  const chunks: Buffer[] = [];
  let size = 0;
  for await (const chunk of request) {
    size += chunk.length;
    if (size > MAX_BODY_BYTES) {
      response.writeHead(413, { "content-type": "application/json" }).end('{"error":"too_large","message":"The request body is too large"}');
      request.destroy();
      return;
    }
    chunks.push(chunk);
  }
  const headers = Object.fromEntries(
    Object.entries(request.headers).map(([name, value]) => [name, Array.isArray(value) ? value.join(", ") : value]),
  );
  const result = await app.handle({
    method: request.method ?? "GET",
    url: request.url ?? "/",
    headers,
    body: Buffer.concat(chunks),
  });
  response.writeHead(result.status, result.headers).end(result.body);
});

server.requestTimeout = 30_000;
server.listen(config.port, () => log.info("listening", { port: config.port }));
