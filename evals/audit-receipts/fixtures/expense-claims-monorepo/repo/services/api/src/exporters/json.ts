import type { ExportRow } from "../services/exports.ts";

export const contentType = "application/json; charset=utf-8";

export const render = (rows: readonly ExportRow[]): string => JSON.stringify({ rows }, null, 2);
