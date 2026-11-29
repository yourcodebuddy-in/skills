import type { NotifierConfig } from "./config.ts";

export type Message = {
  /** Identifies the message, so a run that is repeated doesn't send it twice. */
  key: string;
  to: string;
  subject: string;
  text: string;
};

export const sendMail = async (config: NotifierConfig, message: Message): Promise<void> => {
  const response = await fetch(config.mailApiUrl, {
    method: "POST",
    headers: { authorization: `Bearer ${config.mailApiKey}`, "content-type": "application/json" },
    body: JSON.stringify({ from: config.mailFrom, to: message.to, subject: message.subject, text: message.text }),
    signal: AbortSignal.timeout(config.requestTimeoutMs),
  });
  if (!response.ok) {
    throw new Error(`the mail API refused a message to ${message.to}: ${response.status} ${await response.text()}`);
  }
};
