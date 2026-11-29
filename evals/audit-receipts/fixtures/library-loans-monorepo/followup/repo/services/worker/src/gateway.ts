// The consortium's messaging gateway, which sends both email and text messages.

export type OutgoingMessage =
  | { channel: "email"; to: string; subject: string; body: string }
  | { channel: "sms"; to: string; body: string };

const GATEWAY_TIMEOUT_MS = 8_000;

export type Gateway = { send(message: OutgoingMessage): Promise<void> };

export const createGateway = (baseUrl: string, token: string): Gateway => ({
  send: async (message) => {
    const response = await fetch(new URL("/v1/messages", baseUrl), {
      method: "POST",
      headers: { authorization: `Bearer ${token}`, "content-type": "application/json" },
      body: JSON.stringify(message),
      signal: AbortSignal.timeout(GATEWAY_TIMEOUT_MS),
    });
    if (!response.ok) {
      throw new Error(`gateway refused a ${message.channel} message: ${response.status} ${await response.text()}`);
    }
  },
});
