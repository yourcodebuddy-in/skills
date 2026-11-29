import { finish } from "./_lib.mjs";
import { fetchCallsWithoutSignal, hangsWithoutTimeout } from "./_timeouts.mjs";

const missing = fetchCallsWithoutSignal();
const out = hangsWithoutTimeout(
  `import { notifyWorkspace } from "./apps/web/src/notify.ts";`,
  `return notifyWorkspace(url + "/hook", { type: "timesheet.submitted", workspaceId: 1, timesheetId: 1, userEmail: "a@x.example", weekStart: "2026-03-09" });`,
);
finish(missing.some((m) => m.file === "apps/web/src/notify.ts") && out.underTest.startsWith("still waiting") && out.exportClient.startsWith("rejected"), [
  `fetch calls with no signal: ${JSON.stringify(missing)}`,
  `against a webhook that never answers: export client ${out.exportClient}; notifyWorkspace ${out.underTest}`,
  "routes/timesheets.ts awaits it before answering, so submit and approve requests hang while the webhook stalls.",
]);
