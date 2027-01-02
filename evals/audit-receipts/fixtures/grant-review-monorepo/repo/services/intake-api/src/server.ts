import { createServer } from "node:http";
import type { IncomingMessage } from "node:http";
import { createIntakeApp } from "./app.ts";
import { openIntakeDatabase } from "./db/schema.ts";
import { sendDisbursementWebhook } from "./notify/webhook-sender.ts";

async function readJson(req: IncomingMessage): Promise<unknown> {
  const chunks: Buffer[] = [];
  for await (const chunk of req) {
    chunks.push(typeof chunk === "string" ? Buffer.from(chunk) : chunk);
  }
  if (chunks.length === 0) {
    return undefined;
  }
  return JSON.parse(Buffer.concat(chunks).toString("utf8"));
}

const port = Number(process.env.PORT ?? "4040");
const dbPath = process.env.GRANT_DB_PATH ?? "./intake.db";
const webhookUrl = process.env.ACCOUNTING_WEBHOOK_URL;

const db = openIntakeDatabase(dbPath);
const app = createIntakeApp(db, {
  onDisbursementPrepared: webhookUrl
    ? async (ctx) => {
        await sendDisbursementWebhook(webhookUrl, {
          eventType: "disbursement.prepared",
          awardId: ctx.awardId,
          cycleId: ctx.cycleId,
          trancheIndex: ctx.trancheIndex,
          amountCents: ctx.amountCents,
        });
      }
    : undefined,
});

const server = createServer(async (req, res) => {
  try {
    const body = req.method === "POST" || req.method === "PUT" ? await readJson(req) : undefined;
    const apiRes = await app.handle({
      method: req.method ?? "GET",
      url: req.url ?? "/",
      headers: req.headers as Record<string, string | undefined>,
      body,
    });
    res.writeHead(apiRes.status, apiRes.headers);
    res.end(JSON.stringify(apiRes.body));
  } catch (err) {
    res.writeHead(500, { "content-type": "application/json; charset=utf-8" });
    res.end(JSON.stringify({ error: err instanceof Error ? err.message : "Internal server error" }));
  }
});

server.listen(port);
