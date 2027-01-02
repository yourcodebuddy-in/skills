import { summarizeApplicationScores } from "@grant-review/core";
import type { AuthContext } from "../auth.ts";
import type { IntakeDb } from "../db/schema.ts";
import { jsonResponse } from "../http.ts";
import type { ApiResponse } from "../http.ts";
import { listApplications } from "../store/application-store.ts";
import { getCycleForFoundation } from "../store/cycle-store.ts";
import { getLatestScoresForApplication } from "../store/score-store.ts";

export interface CommitteeAgendaEntry {
  applicationId: string;
  organizationName: string;
  title: string;
  requestedAmountCents: number;
  reviewCount: number;
  averageScore: number;
  spread: number;
  ready: boolean;
}

export function handleGetCommitteeAgenda(db: IntakeDb, auth: AuthContext, cycleId: string): ApiResponse {
  const cycle = getCycleForFoundation(db, cycleId, auth.foundationId);
  if (!cycle) return jsonResponse(404, { error: `Cycle not found: ${cycleId}` });

  const applications = listApplications(db, {
    foundationId: auth.foundationId,
    cycleId,
    limit: 200,
    offset: 0,
  });

  const agenda: CommitteeAgendaEntry[] = [];
  for (const app of applications) {
    const scores = getLatestScoresForApplication(db, app.id);
    const summary = summarizeApplicationScores(app.id, scores);
    if (summary.count >= 2) {
      agenda.push({
        applicationId: app.id,
        organizationName: app.organizationName,
        title: app.title,
        requestedAmountCents: app.requestedAmountCents,
        reviewCount: summary.count,
        averageScore: summary.average,
        spread: summary.spread,
        ready: true,
      });
    }
  }

  agenda.sort((a, b) => b.averageScore - a.averageScore);
  return jsonResponse(200, { cycleId: cycle.id, cycleName: cycle.name, agenda });
}
