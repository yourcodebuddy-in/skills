import type { ClaimPayload, ClaimSummary, Policy, RateTable, SubmitResult } from "@outlay/policy";

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: unknown;

  constructor(status: number, code: string, message: string, details?: unknown) {
    super(message);
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export interface ClientOptions {
  baseUrl: string;
  token: string;
  fetch?: typeof globalThis.fetch;
}

export type ApiClient = ReturnType<typeof createClient>;

export const createClient = ({ baseUrl, token, fetch = globalThis.fetch }: ClientOptions) => {
  const request = async (method: string, path: string, body?: RequestInit["body"], headers: Record<string, string> = {}) => {
    const response = await fetch(new URL(path, baseUrl), {
      method,
      headers: { authorization: `Bearer ${token}`, ...headers },
      body,
    });
    const text = await response.text();
    const data = response.headers.get("content-type")?.includes("json") && text ? JSON.parse(text) : text;
    if (!response.ok) {
      const error = typeof data === "object" && data ? data : {};
      throw new ApiError(response.status, error.error ?? "http_error", error.message ?? `HTTP ${response.status}`, error);
    }
    return data;
  };
  const sendJson = (method: string, path: string, value: unknown) =>
    request(method, path, JSON.stringify(value), { "content-type": "application/json" });

  return {
    getPolicy: async (): Promise<{ policy: Policy; rates: { day: string; table: RateTable } | null }> =>
      request("GET", "/policy"),
    createClaim: async (payload: ClaimPayload): Promise<ClaimSummary> => (await sendJson("POST", "/claims", payload)).claim,
    uploadReceipt: async (claimId: number, line: number, file: { name: string; type: string; bytes: Uint8Array }) =>
      request("POST", `/claims/${claimId}/receipts?line=${line}`, file.bytes, {
        "content-type": file.type,
        "x-filename": file.name,
      }),
    submitClaim: async (claimId: number): Promise<SubmitResult> => sendJson("POST", `/claims/${claimId}/submit`, {}),
    listClaims: async (query: { status?: string; sort?: string } = {}): Promise<ClaimSummary[]> => {
      const params = new URLSearchParams(Object.entries(query).filter(([, value]) => value) as [string, string][]);
      return (await request("GET", `/claims?${params}`)).claims;
    },
    exportClaims: async (from: string, to: string, format: "csv" | "json"): Promise<string> => {
      const result = await request("GET", `/exports/claims?from=${from}&to=${to}&format=${format}`);
      return typeof result === "string" ? result : JSON.stringify(result, null, 2);
    },
  };
};
