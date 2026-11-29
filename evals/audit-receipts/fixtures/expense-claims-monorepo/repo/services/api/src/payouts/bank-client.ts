export interface TransferRequest {
  iban: string;
  name: string;
  amountMinor: number;
  currency: string;
  /** Shown on the employee's bank statement. */
  reference: string;
}

export interface BankClient {
  transfer(request: TransferRequest): Promise<{ reference: string }>;
}

const TRANSFER_TIMEOUT_MS = 30_000;

/** Client for the bank's transfer API (one SEPA credit transfer per call). */
export const createBankClient = ({
  baseUrl,
  apiKey,
  fetch = globalThis.fetch,
}: {
  baseUrl: string;
  apiKey: string;
  fetch?: typeof globalThis.fetch;
}): BankClient => ({
  async transfer(request) {
    const response = await fetch(new URL("/v1/transfers", baseUrl), {
      method: "POST",
      headers: { authorization: `Bearer ${apiKey}`, "content-type": "application/json" },
      body: JSON.stringify({
        creditor_iban: request.iban,
        creditor_name: request.name,
        amount: request.amountMinor,
        currency: request.currency,
        remittance_information: request.reference,
      }),
      signal: AbortSignal.timeout(TRANSFER_TIMEOUT_MS),
    });
    if (!response.ok) {
      throw new Error(`The bank refused the transfer ${request.reference}: HTTP ${response.status} ${await response.text()}`);
    }
    const body = (await response.json()) as { id: string };
    return { reference: body.id };
  },
});
