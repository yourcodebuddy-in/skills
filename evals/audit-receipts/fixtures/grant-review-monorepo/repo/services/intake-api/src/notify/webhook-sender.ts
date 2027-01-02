import got from "got";

export interface DisbursementWebhookEvent {
  eventType: "disbursement.prepared";
  awardId: string;
  cycleId: string;
  trancheIndex: number;
  amountCents: number;
}

export async function sendDisbursementWebhook(
  webhookUrl: string,
  event: DisbursementWebhookEvent,
): Promise<void> {
  await got.post(webhookUrl, {
    json: event,
    timeout: { request: 5000 },
  });
}
