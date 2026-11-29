import type { IncomingMessage, ServerResponse } from "node:http";
import type { Deps, Handler } from "./context.ts";
import { HttpError, send } from "./http.ts";
import { log } from "./log.ts";
import { createRouter } from "./router.ts";
import { addAssignment, latePreview, listAssignments } from "./routes/assignments.ts";
import { addClass, atRisk, classStatistics, listClasses, myGrades } from "./routes/classes.ts";
import { feed, schoolExport } from "./routes/internal.ts";
import { getRoster, uploadRoster } from "./routes/roster.ts";
import { signIn, signOut } from "./routes/sessions.ts";
import { downloadAttachment, getOne, grade, submit } from "./routes/submissions.ts";

export const createApp = (deps: Deps) => {
  const router = createRouter<Handler>();
  router.add("POST", "/api/sessions", signIn);
  router.add("DELETE", "/api/sessions", signOut);
  router.add("GET", "/api/classes", listClasses);
  router.add("POST", "/api/classes", addClass);
  router.add("GET", "/api/classes/:classId/roster", getRoster);
  router.add("POST", "/api/classes/:classId/roster", uploadRoster);
  router.add("GET", "/api/classes/:classId/assignments", listAssignments);
  router.add("POST", "/api/classes/:classId/assignments", addAssignment);
  router.add("GET", "/api/classes/:classId/stats", classStatistics);
  router.add("GET", "/api/classes/:classId/at-risk", atRisk);
  router.add("GET", "/api/classes/:classId/grades/me", myGrades);
  router.add("GET", "/api/assignments/:assignmentId/late-preview", latePreview);
  router.add("POST", "/api/assignments/:assignmentId/submissions", submit);
  router.add("GET", "/api/submissions/:submissionId", getOne);
  router.add("GET", "/api/submissions/:submissionId/attachment", downloadAttachment);
  router.add("PUT", "/api/submissions/:submissionId/grade", grade);
  router.add("GET", "/internal/feed", feed);
  router.add("GET", "/internal/export", schoolExport);

  return async (req: IncomingMessage, res: ServerResponse): Promise<void> => {
    const url = new URL(req.url ?? "/", "http://portal.local");
    const match = router.match(req.method ?? "GET", url.pathname);
    try {
      if (!match) {
        throw new HttpError(404, `Nothing at ${url.pathname}`);
      }
      if ("allowed" in match) {
        res.setHeader("allow", match.allowed.join(", "));
        throw new HttpError(405, `${req.method} isn't allowed here`);
      }
      await match.handler({ ...deps, req, res, url, params: match.params });
    } catch (error) {
      if (error instanceof HttpError) {
        send(res, error.status, { error: error.message });
        return;
      }
      log.error("request failed", { method: req.method, path: url.pathname, error: error instanceof Error ? error.stack : String(error) });
      send(res, 500, { error: "Something went wrong on our side" });
    }
  };
};
