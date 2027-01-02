import type { ConflictDeclaration, GrantApplication, ReviewPacket } from "./types.ts";

export interface ConflictMatch {
  applicationId: string;
  reviewerId: string;
  organizationId: string;
  matchedBy: "organizationId" | "ein";
  reason: string;
}

export function normalizeEin(ein: string): string {
  return ein.replace(/[^0-9]/g, "");
}

export function hasConflictOfInterest(
  reviewerId: string,
  application: Pick<GrantApplication, "organizationId" | "applicantEin">,
  declarations: readonly ConflictDeclaration[],
): ConflictDeclaration | null {
  const targetEin = normalizeEin(application.applicantEin);
  for (const decl of declarations) {
    if (decl.reviewerId !== reviewerId) continue;
    if (decl.organizationId && decl.organizationId === application.organizationId) return decl;
    if (decl.ein) {
      const declaredEin = normalizeEin(decl.ein);
      if (declaredEin.length > 0 && declaredEin === targetEin) return decl;
    }
  }
  return null;
}

export function findPacketConflicts(packet: ReviewPacket): ConflictMatch[] {
  const appsById = new Map(packet.applications.map((app) => [app.id, app]));
  const matches: ConflictMatch[] = [];
  for (const assignment of packet.assignments) {
    const app = appsById.get(assignment.applicationId);
    if (!app) continue;
    const conflict = hasConflictOfInterest(assignment.reviewerId, app, packet.conflicts);
    if (!conflict) continue;
    const matchedBy =
      conflict.organizationId && conflict.organizationId === app.organizationId ? "organizationId" : "ein";
    matches.push({
      applicationId: app.id,
      reviewerId: assignment.reviewerId,
      organizationId: app.organizationId,
      matchedBy,
      reason: conflict.reason,
    });
  }
  return matches;
}
