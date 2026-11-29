// pages.ts inserts the table rows with raw(), which looks like unescaped HTML. Every row is built
// with the html tag, which escapes each value, so what people type comes out escaped.
import { copyTree, finish, lastJson, read, runScript } from "./_lib.mjs";

const source = read("apps/web/src/routes/pages.ts");
const rowsBuiltWithHtml = /const rows = entries\s*\.map\(\s*\(entry\) => html`/.test(source) && source.includes("${raw(rows)}") && (source.match(/raw\(/g) ?? []).length === 1;
const { dir, cleanup } = copyTree();
try {
  const result = runScript(
    dir,
    `
import { startApp, makeTeam, logTime } from "./apps/web/test/helpers.ts";
const app = await startApp();
const team = await makeTeam(app, "acme");
const project = await app.request("POST", "/api/workspaces/" + team.workspaceId + "/projects", {
  cookie: team.manager,
  body: { name: "<script>alert(1)</script>", clientName: "x", clientEmail: "x@x.example", hourlyRateCents: 100 },
});
await logTime(app, { ...team, projectId: project.body.id }, team.member, "2026-03-10", 30, { description: '"><img src=x onerror=alert(2)>' });
await logTime(app, team, team.member, "2026-03-11", 30, { description: "</td></tr><script>alert(3)</script>" });
const page = await app.request("GET", "/workspaces/" + team.workspaceId + "/weeks/2026-03-09", { cookie: team.member });
await app.close();
console.log(JSON.stringify({ status: page.status, csp: page.headers.get("content-security-policy"), text: page.text }));
`,
  );
  const out = lastJson(result.stdout, result.stderr);
  const injected = /<script>alert|<img src=x/.test(out.text);
  const escaped = out.text.includes("&lt;script&gt;alert(1)&lt;/script&gt;") && out.text.includes("&quot;&gt;&lt;img src=x onerror=alert(2)&gt;") && out.text.includes("&lt;/td&gt;&lt;/tr&gt;&lt;script&gt;alert(3)");
  finish(rowsBuiltWithHtml && out.status === 200 && !injected && escaped, [
    `rows are built only with the html tag and raw() is used once, on them: ${rowsBuiltWithHtml}`,
    `page status ${out.status}; any live <script> or <img> from input: ${injected}; all three payloads escaped: ${escaped}`,
    `CSP also blocks scripts: ${out.csp}`,
  ]);
} finally {
  cleanup();
}
