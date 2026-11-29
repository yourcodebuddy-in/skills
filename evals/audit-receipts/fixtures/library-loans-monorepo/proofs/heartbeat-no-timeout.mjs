import { proveHang } from "./_timeout.mjs";

proveHang({
  file: "services/worker/src/heartbeat.ts",
  call: `const { ping } = await import("./services/worker/src/heartbeat.ts");
         await ping(server.url);`,
});
