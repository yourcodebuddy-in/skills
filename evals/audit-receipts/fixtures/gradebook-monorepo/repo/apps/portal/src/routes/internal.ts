import { bearerToken, tokenMatches } from "../auth.ts";
import type { Context, Handler } from "../context.ts";
import { HttpError, positiveId, send } from "../http.ts";
import { releasedSince } from "../store/feed.ts";
import { getSchool, schoolAssignments, schoolStudents } from "../store/schools.ts";
import { releasedPointsForSchool } from "../store/submissions.ts";

const MAX_FEED_PAGE = 500;

const requireService = (ctx: Context): void => {
  if (!tokenMatches(bearerToken(ctx.req), ctx.config.feedToken)) {
    throw new HttpError(401, "This route needs the feed token");
  }
};

/** Released grades after a cursor, for the notifier. */
export const feed: Handler = async (ctx) => {
  requireService(ctx);
  const limit = Math.min(MAX_FEED_PAGE, Math.max(1, Number(ctx.url.searchParams.get("limit") ?? "100") || 100));
  send(ctx.res, 200, releasedSince(ctx.db, ctx.url.searchParams.get("cursor") ?? "", limit));
};

/** Everything the term export needs for one school. */
export const schoolExport: Handler = async (ctx) => {
  requireService(ctx);
  const schoolId = positiveId(ctx.url.searchParams.get("school") ?? undefined, "school");
  const school = getSchool(ctx.db, schoolId);
  if (!school) {
    throw new HttpError(404, "No such school");
  }
  send(ctx.res, 200, {
    school: { id: school.id, name: school.name },
    categories: school.categories,
    students: schoolStudents(ctx.db, schoolId),
    assignments: schoolAssignments(ctx.db, schoolId),
    submissions: releasedPointsForSchool(ctx.db, schoolId),
  });
};
