import type { IntakeDb } from "./db/schema.ts";

export interface AuthContext {
  token: string;
  foundationId: string;
  reviewerId: string;
  role: "program_officer" | "reviewer" | "admin";
  label: string;
}

interface ApiKeyRow {
  token: string;
  foundation_id: string;
  reviewer_id: string;
  role: AuthContext["role"];
  label: string;
}

export function authenticateRequest(
  db: IntakeDb,
  headers: Record<string, string | undefined>,
): AuthContext | null {
  const authHeader = headers.authorization ?? headers.Authorization;
  if (!authHeader || !authHeader.startsWith("Bearer ")) return null;
  const token = authHeader.slice("Bearer ".length).trim();
  if (!token) return null;

  const row = db
    .prepare(`SELECT token, foundation_id, reviewer_id, role, label FROM api_keys WHERE token = ?`)
    .get(token) as ApiKeyRow | undefined;
  if (!row) return null;

  return {
    token: row.token,
    foundationId: row.foundation_id,
    reviewerId: row.reviewer_id,
    role: row.role,
    label: row.label,
  };
}
