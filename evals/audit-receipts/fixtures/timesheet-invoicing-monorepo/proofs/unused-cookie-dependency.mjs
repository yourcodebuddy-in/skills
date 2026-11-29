// apps/web declares the "cookie" package as a runtime dependency, and nothing imports it.
import { finish, listFiles, read } from "./_lib.mjs";

const manifest = JSON.parse(read("apps/web/package.json"));
const declared = manifest.dependencies?.cookie;
const lock = JSON.parse(read("package-lock.json"));
const locked = lock.packages["node_modules/cookie"]?.version;
const users = listFiles()
  .filter((file) => /\.(ts|mjs|js|cjs)$/.test(file))
  .filter((file) => /from\s+["']cookie["']|require\(\s*["']cookie["']\s*\)|import\(\s*["']cookie["']\s*\)/.test(read(file)));
finish(Boolean(declared) && Boolean(locked) && users.length === 0, [
  `apps/web/package.json dependencies.cookie = ${declared}; locked at ${locked}`,
  `files importing "cookie": ${users.length === 0 ? "none" : users.join(", ")}`,
  "Cookies are parsed by parseCookies in apps/web/src/http.ts.",
]);
