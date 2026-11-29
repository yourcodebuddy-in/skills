import { proveHang } from "./_timeout.mjs";

proveHang({
  file: "services/worker/src/gateway.ts",
  call: `const { createGateway } = await import("./services/worker/src/gateway.ts");
         await createGateway(server.url, "t").send({ channel: "email", to: "a@example.org", subject: "s", body: "b" });`,
});
