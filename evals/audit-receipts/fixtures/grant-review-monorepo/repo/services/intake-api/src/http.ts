export interface ApiRequest {
  method: string;
  url: string;
  headers: Record<string, string | undefined>;
  body?: unknown;
}

export interface ApiResponse {
  status: number;
  headers: Record<string, string>;
  body: unknown;
}

export function jsonResponse(status: number, body: unknown): ApiResponse {
  return {
    status,
    headers: { "content-type": "application/json; charset=utf-8" },
    body,
  };
}

export function parseUrl(rawUrl: string): { pathname: string; searchParams: URLSearchParams } {
  const parsed = new URL(rawUrl, "http://localhost");
  return {
    pathname: parsed.pathname,
    searchParams: parsed.searchParams,
  };
}

export function normalizeHeaders(
  headers: Record<string, string | string[] | undefined>,
): Record<string, string | undefined> {
  const normalized: Record<string, string | undefined> = {};
  for (const [key, value] of Object.entries(headers)) {
    const lower = key.toLowerCase();
    normalized[lower] = Array.isArray(value) ? value[0] : value;
  }
  return normalized;
}
