// Fixed: the desk's catalogue lookup gives up after its timeout.
import { proveHang } from "../../proofs/_timeout.mjs";

proveHang({
  file: "apps/desk/src/catalog.ts",
  expect: "rejected",
  call: `const { lookupIsbn } = await import("./apps/desk/src/catalog.ts");
         await lookupIsbn(server.url, "9780374104092");`,
});
